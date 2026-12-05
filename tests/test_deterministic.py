import json
from pathlib import Path
from src.guardrails import evaluate_outreach_guardrails, export_crm_queue, qualify_lead
from src.loader import load_leads_from_csv
from src.schemas import CampaignQueueItem, LeadProfile
from src.loader import load_leads_from_csv
from src.enrichment import enrich_company_signal, truncate_text


def test_qualify_epc_lead_passes():
    lead = LeadProfile(
        lead_id="T-1",
        company="Jubail Heavy Lift",
        contact_name="Faisal",
        contact_role="Procurement Lead",
        sector="EPC",
        region="Al Jubail",
        project_signal="Requires 150T crane and rigging crew for 45-day shutdown.",
        estimated_budget_sar=900_000,
    )
    res = qualify_lead(lead)
    assert res.score == 100
    assert res.qualified is True


def test_disqualify_non_target_lead():
    lead = LeadProfile(
        lead_id="T-2",
        company="Local Bakery",
        contact_name="Ali",
        contact_role="Manager",
        sector="Retail",
        region="Riyadh",
        project_signal="Small shop.",
        estimated_budget_sar=50_000,
    )
    res = qualify_lead(lead)
    assert res.qualified is False
    assert res.score < 70

def test_guardrails_block_forbidden_claims_and_placeholders():
    report = evaluate_outreach_guardrails(
        subject="Hello [Company]",
        body="We offer guaranteed approval and Aramco endorsed crews at lowest price guaranteed.",
    )
    assert report.passed is False
    assert any("prohibited compliance claim" in v for v in report.violations)
    assert any("placeholder brackets" in v for v in report.violations)
    assert any("call-to-action" in v for v in report.violations)


def test_guardrails_pass_clean_epc_draft():
    report = evaluate_outreach_guardrails(
        subject="Turnaround Crane & Rigging Support in Al Jubail",
        body="Hi Khalid, saw your Q1 turnaround award. We supply certified rigging crews and 100T cranes in Al Jubail. Open to a 15-minute call next Tuesday?",
    )
    assert report.passed is True
    assert report.violations == []


def test_crm_queue_exports_json_and_csv(tmp_path: Path):
    items = [
        CampaignQueueItem(
            lead_id="LD-1",
            company="Test EPC",
            contact_name="Khalid",
            contact_role="PM",
            qualification_score=100,
            status="READY_FOR_CRM",
            subject="Support",
            body="Can we schedule a call?",
            guardrail_notes="Passed all checks",
        )
    ]
    out = export_crm_queue(items, tmp_path / "queue.json", tmp_path / "queue.csv")
    data = json.loads(Path(out["json"]).read_text(encoding="utf-8"))
    assert len(data) == 1
    assert data[0]["status"] == "READY_FOR_CRM"
    assert "READY_FOR_CRM" in Path(out["csv"]).read_text(encoding="utf-8")

def test_load_leads_from_csv(tmp_path: Path):
    csv_file = tmp_path / "leads.csv"
    csv_file.write_text(
        "lead_id,company,contact_name,contact_role,sector,region,project_signal,estimated_budget_sar\n"
        "LD-99,Jubail Contracting,Nasser,PM,EPC,Al Jubail,Needs 100T crane for turnaround.,750000\n",
        encoding="utf-8",
    )
    leads = load_leads_from_csv(csv_file)
    assert len(leads) == 1
    assert leads[0].company == "Jubail Contracting"
    assert leads[0].estimated_budget_sar == 750000.0

def test_load_leads_from_apollo_csv(tmp_path: Path):
    csv_file = tmp_path / "apollo.csv"
    csv_file.write_text(
        "First Name,Last Name,Title,Company Name,Email,Industry,City,Country,# Employees,Annual Revenue,Keywords,Apollo Contact Id\n"
        "Said,Aboueissa,Construction Manager,Nesma & Partners,said@example.com,construction,Dammam,Saudi Arabia,45000,4538000000,\"mega infrastructure, neom projects\",AP-1\n",
        encoding="utf-8",
    )
    leads = load_leads_from_csv(csv_file)
    assert len(leads) == 1
    assert leads[0].contact_name == "Said Aboueissa"
    assert leads[0].email == "said@example.com"
    assert leads[0].region == "Dammam, Saudi Arabia"
    assert qualify_lead(leads[0]).qualified is True

def test_enrichment_fallback_and_truncation():
    long_text = "EPC turnaround " * 400
    truncated = truncate_text(long_text, max_chars=200)
    assert len(truncated) <= 203
    assert truncated.endswith("...")

    fallback = enrich_company_signal(
        company="Nesma & Partners",
        region="Saudi Arabia",
        fallback_signal="Active KSA construction operations.",
        api_key="",
    )
    assert fallback == "Active KSA construction operations."