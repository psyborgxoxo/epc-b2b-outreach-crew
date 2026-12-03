import csv
import json
import re
from pathlib import Path
from src.config import (
    DEFAULT_CSV_OUT,
    DEFAULT_JSON_OUT,
    FORBIDDEN_CLAIMS,
    MAX_OUTREACH_WORDS,
    MIN_QUALIFICATION_SCORE,
    TARGET_REGIONS,
    TARGET_SECTORS,
)
from src.schemas import CampaignQueueItem, GuardrailReport, LeadProfile, QualificationResult


def qualify_lead(lead: LeadProfile) -> QualificationResult:
    score = 0
    reasons: list[str] = []

    if lead.sector.strip().lower() in TARGET_SECTORS:
        score += 40
        reasons.append(f"Target sector match ({lead.sector}).")
    else:
        reasons.append(f"Non-target sector ({lead.sector}).")

    if any(r in lead.region.strip().lower() for r in TARGET_REGIONS):
        score += 30
        reasons.append(f"Target KSA industrial corridor ({lead.region}).")
    else:
        reasons.append(f"Outside primary KSA corridor ({lead.region}).")

    if lead.estimated_budget_sar >= 250_000 and len(lead.project_signal.strip()) >= 15:
        score += 30
        reasons.append("Strong active project signal and budget fit.")
    else:
        reasons.append("Budget below 250k SAR or weak project signal.")

    return QualificationResult(
        lead_id=lead.lead_id,
        score=score,
        qualified=score >= MIN_QUALIFICATION_SCORE,
        reasons=reasons,
    )


def evaluate_outreach_guardrails(subject: str, body: str) -> GuardrailReport:
    violations: list[str] = []
    combined = f"{subject} {body}".lower()
    words = body.split()

    if len(words) > MAX_OUTREACH_WORDS:
        violations.append(f"Body exceeds {MAX_OUTREACH_WORDS} words ({len(words)} words).")

    for phrase in FORBIDDEN_CLAIMS:
        if phrase in combined:
            violations.append(f"Contains prohibited compliance claim: '{phrase}'.")

    if re.search(r"\[[^\]]+\]", subject) or re.search(r"\[[^\]]+\]", body):
        violations.append("Contains unresolved template placeholder brackets.")

    if "?" not in body and not any(k in body.lower() for k in ("schedule", "call", "meeting")):
        violations.append("Missing clear call-to-action.")

    return GuardrailReport(
        passed=len(violations) == 0,
        word_count=len(words),
        violations=violations,
    )


def export_crm_queue(
    items: list[CampaignQueueItem],
    json_path: str | Path = DEFAULT_JSON_OUT,
    csv_path: str | Path = DEFAULT_CSV_OUT,
) -> dict[str, str]:
    j_path = Path(json_path)
    c_path = Path(csv_path)

    serialized = [item.model_dump() for item in items]
    j_path.write_text(json.dumps(serialized, indent=2), encoding="utf-8")

    fieldnames = list(CampaignQueueItem.model_fields.keys())
    with c_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(serialized)

    return {"json": str(j_path), "csv": str(c_path)}