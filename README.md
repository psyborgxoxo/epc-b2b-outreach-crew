# EPC B2B Outreach Crew

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Pytest](https://img.shields.io/badge/Tests-8%20Passing-brightgreen.svg)
![Architecture](https://img.shields.io/badge/Pattern-Deterministic%20HITL-orange.svg)

A **deterministic-first, human-in-the-loop (HITL) B2B outreach pipeline** built for **Lusail Vertex Company** (Al Jubail, KSA — Saudi Aramco Registered Vendor `10121275`, ISO 9001/14001/45001) to qualify Tier-1 EPC decision-makers across Saudi Arabia, enrich company context with live web intelligence, and generate compliant, factual outreach drafts.

Nothing auto-sends. Every draft is validated by Python guardrails and exported locally for human review.

---

## Business Purpose

In Saudi Arabia's EPC and industrial sector, Tier-1 contractors (e.g., Nesma & Partners, Samsung E&A, Al Bawani) win multi-billion-dollar contracts from Aramco, SABIC, and NEOM, then immediately subcontract local industrial support.

This pipeline automates the top of the commercial funnel:
1. **Ingests** Construction, Project, and Procurement Manager lists exported from Apollo.io.
2. **Filters** out non-target regions and industries in Python before spending a single API token.
3. **Enriches** qualified companies with live 2026 KSA project/tender news via Tavily.
4. **Drafts** concise (<110 word), grounded outreach emails strictly aligned with Lusail Vertex's real service scope (industrial manpower, heavy lifting & rigging, equipment rental, scaffolding, portable cabins, logistics, civil/MEP, and plant maintenance).
5. **Exports** a review-ready queue (`outreach_queue.csv` / `outreach_queue.json`) to book 15-minute calls, share the Company Profile, and enter Approved Vendor Lists (AVLs) for incoming RFQs.

---

## Architecture (4-Stage Hybrid Pipeline)

```text
Apollo.io CSV Export
        │
        ▼
[1. Loader & Schema Validation]  (src/loader.py, src/schemas.py)
  Auto-maps native Apollo headers & validates rows with Pydantic
        │
        ▼
[2. Deterministic Gatekeeper]    (src/guardrails.py) — $0 LLM Cost
  Scores leads against KSA regions + EPC/industrial sectors
  Drops non-target leads immediately
        │
        ▼
[3. Live Web Enrichment]         (src/enrichment.py)
  Queries Tavily for 2026 KSA projects/tenders
  Keeps clean Summary + Sources | Truncates to 4,000 chars
  Persistent per-company JSON cache (enrichment_cache.json)
        │
        ▼
[4. Guarded Copywriter & Export] (src/crew.py, src/guardrails.py)
  Groq Researcher → Copywriter with automatic 429 rate-limit retries
  Hard Python guardrails block forbidden claims, hallucinations & placeholders
  Exports local-only outreach_queue.csv & outreach_queue.json (HITL)