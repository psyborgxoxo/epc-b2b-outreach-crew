# EPC B2B Outreach Crew (Guarded Multi-Agent Pipeline)

A **guarded multi-agent B2B outreach pipeline** for EPC and industrial contracting in Saudi Arabia. An orchestrator coordinates **Qualifier**, **Researcher**, **Copywriter**, and **Guardrail** workers—automatically blocking unqualified leads, rejecting prohibited compliance claims, and exporting CRM-ready JSON and CSV queues.

## Architecture
- **Deterministic Qualifier (`src/guardrails.py`):** Scores leads (0–100) by sector, KSA industrial corridor, and budget/project signal before spending LLM tokens.
- **Multi-Agent Crew (`src/crew.py`):** Runs Researcher and Copywriter workers via Groq (`openai/gpt-oss-120b`) with an automated Guardrail rewrite loop.
- **CRM Export (`src/guardrails.py`):** Outputs `outreach_queue.json` and `outreach_queue.csv` ready for HubSpot/Zoho/Apollo ingestion.

## Quick Start
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # Add your GROQ_API_KEY

# Run deterministic unit tests (zero LLM calls)
python -m pytest -v

# Run live multi-agent campaign & export CRM queues
python -m src.agent