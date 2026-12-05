import json
import time
from groq import Groq, RateLimitError
from src.config import GROQ_API_KEY, MAX_REWRITE_ATTEMPTS, MODEL
from src.guardrails import evaluate_outreach_guardrails, qualify_lead
from src.schemas import CampaignQueueItem, LeadProfile
from src.enrichment import enrich_company_signal

SENDER_NAME = "Business Development Team"  # Replace with your name or LVC BD Manager's name


def _chat_with_retry(client: Groq, max_retries: int = 5, **kwargs):
    for attempt in range(1, max_retries + 1):
        try:
            return client.chat.completions.create(**kwargs)
        except RateLimitError:
            wait_sec = 5 * attempt
            print(f"  -> Rate limit hit (429). Pausing {wait_sec}s before retry {attempt}/{max_retries}...")
            time.sleep(wait_sec)
    raise RuntimeError("Exceeded max retries due to Groq rate limits.")


def researcher_worker(lead: LeadProfile, client: Groq) -> str:
    prompt = (
        f"You are an EPC B2B Researcher in Saudi Arabia for Lusail Vertex Company.\n"
        f"Target: {lead.contact_name} ({lead.contact_role}) at {lead.company} ({lead.region}).\n"
        "Lusail Vertex ONLY provides: industrial manpower (riggers, welders, QA/QC, safety), "
        "heavy lifting & rigging, equipment rental (cranes, excavators, manlifts), logistics/haulage, "
        "portable cabins, scaffolding, civil/MEP works, and plant maintenance.\n"
        "List 2 practical operational ways Lusail Vertex can support a Construction Manager on KSA sites "
        "(e.g., rapid mobilization, certified lifting/manpower, site facilities). "
        "DO NOT mention software, AI, digital twins, carbon tracking, or unverified project awards."
    )
    resp = _chat_with_retry(
        client,
        model=MODEL,
        temperature=0.1,
        messages=[{"role": "user", "content": prompt}],
    )
    return (resp.choices[0].message.content or "").strip()


def copywriter_worker(
    lead: LeadProfile,
    research_brief: str,
    client: Groq,
    feedback: str = "",
) -> dict[str, str]:
    retry_note = f"\nFix these guardrail issues from the previous draft:\n{feedback}\n" if feedback else ""
    prompt = (
        f"Write a grounded, practical B2B cold email on behalf of Lusail Vertex Company (Al Jubail, KSA) "
        f"to {lead.contact_name} ({lead.contact_role}) at {lead.company} ({lead.region}).\n"
        "Verified credentials: Saudi Aramco Registered Vendor (Code: 10121275), ISO 9001/14001/45001 certified.\n"
        "Allowed services ONLY: industrial manpower, heavy lifting & rigging, equipment rental, scaffolding, "
        "portable cabins, logistics, civil/MEP works, and plant maintenance across KSA.\n"
        f"Angles:\n{research_brief}\n"
        f"{retry_note}"
        "STRICT RULES:\n"
        "- Under 110 words.\n"
        "- NO invented statistics, percentages, or fake pilot/ROI claims.\n"
        "- NO software, AI, digital twin, carbon-tracking, or green-building SaaS pitches.\n"
        "- NO congratulating them on unverified project awards.\n"
        "- NEVER claim 'Aramco endorsed' or 'guaranteed approval' (only 'Saudi Aramco Registered Vendor 10121275').\n"
        f"- Sign off strictly as: {SENDER_NAME}, Lusail Vertex Company (info@lusailvertex.com).\n"
        "- End with a direct question for a brief 15-minute call or capability profile review.\n"
        'Return strict JSON: {"subject": "...", "body": "..."}'
    )
    resp = _chat_with_retry(
        client,
        model=MODEL,
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}],
    )
    raw = (resp.choices[0].message.content or "{}").strip()
    data = json.loads(raw)
    return {
        "subject": str(data.get("subject", "")).strip(),
        "body": str(data.get("body", "")).strip(),
    }

def researcher_worker(lead: LeadProfile, client: Groq) -> str:
    live_signal = enrich_company_signal(
        company=lead.company,
        region=lead.region,
        fallback_signal=lead.project_signal,
    )
    prompt = (
        f"You are an EPC B2B Researcher in Saudi Arabia for Lusail Vertex Company.\n"
        f"Target: {lead.contact_name} ({lead.contact_role}) at {lead.company} ({lead.region}).\n"
        f"Verified Context:\n{live_signal}\n\n"
        "Lusail Vertex ONLY provides: industrial manpower (riggers, welders, QA/QC, safety), "
        "heavy lifting & rigging, equipment rental (cranes, excavators, manlifts), logistics/haulage, "
        "portable cabins, scaffolding, civil/MEP works, and plant maintenance.\n"
        "List 2 practical operational ways Lusail Vertex can support a Construction Manager on KSA sites "
        "(e.g., rapid mobilization, certified lifting/manpower, site facilities). "
        "DO NOT mention software, AI, digital twins, carbon tracking, or unverified project awards."
    )
    resp = _chat_with_retry(
        client,
        model=MODEL,
        temperature=0.1,
        messages=[{"role": "user", "content": prompt}],
    )
    return (resp.choices[0].message.content or "").strip()


def run_outreach_campaign(leads: list[LeadProfile]) -> list[CampaignQueueItem]:
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing. Add it to .env before running.")

    client = Groq(api_key=GROQ_API_KEY)
    queue: list[CampaignQueueItem] = []

    for lead in leads:
        print(f"[Qualifier] Scoring {lead.lead_id} ({lead.company})...")
        qual = qualify_lead(lead)

        if not qual.qualified:
            print(f"  -> DISQUALIFIED (Score: {qual.score})")
            queue.append(
                CampaignQueueItem(
                    lead_id=lead.lead_id,
                    company=lead.company,
                    contact_name=lead.contact_name,
                    contact_role=lead.contact_role,
                    email=lead.email,
                    qualification_score=qual.score,
                    status="DISQUALIFIED",
                    guardrail_notes="; ".join(qual.reasons),
                )
            )
            continue

        print(f"  -> QUALIFIED (Score: {qual.score}). Running Researcher + Copywriter...")
        brief = researcher_worker(lead, client)

        feedback = ""
        final_subject, final_body, final_notes = "", "", ""
        status = "BLOCKED_BY_GUARDRAIL"

        for attempt in range(1, MAX_REWRITE_ATTEMPTS + 1):
            draft = copywriter_worker(lead, brief, client, feedback=feedback)
            check = evaluate_outreach_guardrails(draft["subject"], draft["body"])
            final_subject, final_body = draft["subject"], draft["body"]

            if check.passed:
                status = "READY_FOR_CRM"
                final_notes = f"Passed on attempt {attempt} ({check.word_count} words)"
                print(f"  -> GUARDRAIL PASSED (Attempt {attempt}, {check.word_count} words)")
                break

            raw_issues = getattr(check, "violations", None) or getattr(check, "reasons", None) or ["Draft failed guardrail check."]
            feedback = "; ".join(raw_issues)
            final_notes = f"Failed attempt {attempt}: {feedback}"
            print(f"  -> GUARDRAIL FAILED (Attempt {attempt}): {feedback}")

        queue.append(
            CampaignQueueItem(
                lead_id=lead.lead_id,
                company=lead.company,
                contact_name=lead.contact_name,
                contact_role=lead.contact_role,
                email=lead.email,
                qualification_score=qual.score,
                status=status,
                subject=final_subject,
                body=final_body,
                guardrail_notes=final_notes,
            )
        )
        time.sleep(1.5)  # Gentle pacing to stay under Groq TPM limits

    return queue