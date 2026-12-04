from typing import Literal
from pydantic import BaseModel, Field


class LeadProfile(BaseModel):
    lead_id: str
    company: str
    contact_name: str
    contact_role: str
    email: str = ""
    sector: str
    region: str
    project_signal: str
    estimated_budget_sar: float = Field(ge=0)


class QualificationResult(BaseModel):
    lead_id: str
    score: int = Field(ge=0, le=100)
    qualified: bool
    reasons: list[str]


class GuardrailReport(BaseModel):
    passed: bool
    word_count: int
    violations: list[str]


class CampaignQueueItem(BaseModel):
    lead_id: str
    company: str
    contact_name: str
    contact_role: str
    email: str = ""
    qualification_score: int
    status: Literal["READY_FOR_CRM", "DISQUALIFIED", "BLOCKED_BY_GUARDRAIL"]
    subject: str = ""
    body: str = ""
    guardrail_notes: str = ""