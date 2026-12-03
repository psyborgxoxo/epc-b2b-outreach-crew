from src.crew import run_outreach_campaign
from src.guardrails import export_crm_queue
from src.schemas import LeadProfile

SAMPLE_LEADS = [
    LeadProfile(
        lead_id="LD-001",
        company="Al-Sharq Industrial Contracting",
        contact_name="Khalid Al-Dosari",
        contact_role="Procurement Manager",
        sector="EPC",
        region="Al Jubail",
        project_signal="Awarded Q1 mechanical turnaround package requiring certified rigging crews and 100T cranes.",
        estimated_budget_sar=1_200_000,
    ),
    LeadProfile(
        lead_id="LD-002",
        company="Gulf Petrochem Maintenance Co.",
        contact_name="Saeed Al-Ghamdi",
        contact_role="Operations Director",
        sector="Petrochemical",
        region="Yanbu",
        project_signal="Expanding shutdown manpower roster with Aramco-compliant scaffolding technicians.",
        estimated_budget_sar=650_000,
    ),
    LeadProfile(
        lead_id="LD-003",
        company="Riyadh Boutique Cafe",
        contact_name="Omar Al-Harbi",
        contact_role="Owner",
        sector="Hospitality",
        region="Riyadh",
        project_signal="Opening a second coffee branch.",
        estimated_budget_sar=80_000,
    ),
]


if __name__ == "__main__":
    results = run_outreach_campaign(SAMPLE_LEADS)
    paths = export_crm_queue(results)
    ready = sum(1 for r in results if r.status == "READY_FOR_CRM")
    print(f"\n[Done] Exported {len(results)} leads ({ready} READY_FOR_CRM) -> {paths['json']} & {paths['csv']}")