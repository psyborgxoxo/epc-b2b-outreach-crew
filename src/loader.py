import csv
from pathlib import Path
from src.schemas import LeadProfile


def _parse_apollo_row(row: dict[str, str], idx: int) -> LeadProfile:
    first = (row.get("First Name") or "").strip()
    last = (row.get("Last Name") or "").strip()
    city = (row.get("City") or row.get("Company City") or "").strip()
    country = (row.get("Country") or row.get("Company Country") or "").strip()
    region = f"{city}, {country}".strip(", ") if city else country

    keywords = (row.get("Keywords") or "").strip()
    short_kw = ", ".join(k.strip() for k in keywords.split(",")[:6] if k.strip())
    signal = f"Active {row.get('Industry', 'construction')} operations ({short_kw})." if short_kw else (
        f"Active KSA operations at {row.get('Company Name', 'prospect')}."
    )

    # Estimate subcontract fit from Annual Revenue (USD) if present, else default 500k SAR for enterprise accounts
    rev_raw = (row.get("Annual Revenue") or "").replace(",", "").strip()
    employees_raw = (row.get("# Employees") or "").replace(",", "").strip()
    if rev_raw and float(rev_raw) >= 10_000_000:
        est_budget_sar = 1_000_000.0
    elif employees_raw and int(float(employees_raw)) >= 100:
        est_budget_sar = 500_000.0
    else:
        est_budget_sar = 250_000.0

    return LeadProfile(
        lead_id=(row.get("Apollo Contact Id") or f"APOLLO-{idx:03d}").strip(),
        company=(row.get("Company Name") or "").strip(),
        contact_name=f"{first} {last}".strip(),
        contact_role=(row.get("Title") or "").strip(),
        email=(row.get("Email") or "").strip(),
        sector=(row.get("Industry") or "").strip(),
        region=region,
        project_signal=signal,
        estimated_budget_sar=est_budget_sar,
    )


def load_leads_from_csv(csv_path: str | Path) -> list[LeadProfile]:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Lead CSV not found: {path}")

    leads: list[LeadProfile] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = set(reader.fieldnames or [])
        is_apollo = "First Name" in headers and "Company Name" in headers

        for idx, row in enumerate(reader, start=1):
            if is_apollo:
                leads.append(_parse_apollo_row(row, idx))
            else:
                lead_id = (row.get("lead_id") or f"CSV-{idx:03d}").strip()
                budget_raw = (row.get("estimated_budget_sar") or "0").replace(",", "").strip()
                leads.append(
                    LeadProfile(
                        lead_id=lead_id,
                        company=(row.get("company") or "").strip(),
                        contact_name=(row.get("contact_name") or "").strip(),
                        contact_role=(row.get("contact_role") or "").strip(),
                        email=(row.get("email") or "").strip(),
                        sector=(row.get("sector") or "").strip(),
                        region=(row.get("region") or "").strip(),
                        project_signal=(row.get("project_signal") or "").strip(),
                        estimated_budget_sar=float(budget_raw) if budget_raw else 0.0,
                    )
                )
    return leads