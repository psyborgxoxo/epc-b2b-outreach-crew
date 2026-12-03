import json
from groq import Groq
from src.config import GROQ_API_KEY, MAX_REWRITE_ATTEMPTS, MODEL
from src.guardrails import evaluate_outreach_guardrails, qualify_lead
from src.schemas import CampaignQueueItem, LeadProfile


def _llm_call(client: Groq, system_prompt: str, user_prompt: str) -> str:
    resp = client.chat.completions.create(
        model=MODEL,
        temperature=0.2,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return (resp.choices[0].message.content or "").strip()


def researcher_worker(client: Groq, lead: LeadProfile) -> str:
    return _llm_call(
        client,
        "You are an EPC Market Researcher in Al Jubail. Return 2 concise bullet points on the prospect's operational pain points.",
        f"Company: {lead.company} | Role: {lead.contact_role} | Region: {lead.region} | Signal: {lead.project_signal}",
    )


def copywriter_worker(client: Groq, lead: LeadProfile, research_brief: str, feedback: str = "") -> tuple[str, str]:
    prompt = (
        f"Write a B2B cold email to {lead.contact_name} ({lead.contact_role}) at {lead.company}.\n"
        f"Research:\n{research_brief}\n"
        "Constraints: Under 120 words, no bracket placeholders, no unverified claims (no 'guaranteed approval' or 'Aramco endorsed'), "
        "and end with a direct question for a 15-minute call.\n"
        'Return strict JSON: {"subject": "...", "body": "..."}'
    )
    if feedback:
        prompt += f"\nFix these guardrail violations from the previous draft: {feedback}"

    raw = _llm_call(
        client,
        "You are a Senior EPC Commercial Copywriter. Output ONLY valid JSON with keys 'subject' and 'body'.",
        prompt,
    )
    start, end = raw.find("{"), raw.rfind("}")
    data = json.loads(raw[start : end + 1])
    return data["subject"].strip(), data["body"].strip()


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
                    qualification_score=qual.score,
                    status="DISQUALIFIED",
                    guardrail_notes="; ".join(qual.reasons),
                )
            )
            continue

        print(f"  -> QUALIFIED (Score: {qual.score}). Running Researcher + Copywriter...")
        brief = researcher_worker(client, lead)

        feedback = ""
        subject, body = "", ""
        report = None
        for attempt in range(1, MAX_REWRITE_ATTEMPTS + 1):
            subject, body = copywriter_worker(client, lead, brief, feedback=feedback)
            report = evaluate_outreach_guardrails(subject, body)
            if report.passed:
                print(f"  -> GUARDRAIL PASSED (Attempt {attempt}, {report.word_count} words)")
                break
            feedback = "; ".join(report.violations)
            print(f"  -> GUARDRAIL REJECTED (Attempt {attempt}): {feedback}")

        status = "READY_FOR_CRM" if (report and report.passed) else "BLOCKED_BY_GUARDRAIL"
        queue.append(
            CampaignQueueItem(
                lead_id=lead.lead_id,
                company=lead.company,
                contact_name=lead.contact_name,
                contact_role=lead.contact_role,
                qualification_score=qual.score,
                status=status,
                subject=subject,
                body=body,
                guardrail_notes="Passed all checks" if status == "READY_FOR_CRM" else feedback,
            )
        )

    return queue