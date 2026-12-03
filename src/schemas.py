from typing import Literal
from pydantic import BaseModel, Field


class VendorSubmission(BaseModel):
    vendor_id: str
    company_name: str
    cr_active: bool
    gosi_compliant: bool
    certifications: list[str]
    trir_score: float = Field(ge=0.0)
    capability_statement: str


class InjectionScanResult(BaseModel):
    flagged: bool
    matched_patterns: list[str]


class PreQualDecision(BaseModel):
    vendor_id: str
    company_name: str
    final_status: Literal["APPROVED", "REJECTED", "QUARANTINED_INJECTION"]
    policy_violations: list[str]
    injection_flagged: bool
    llm_summary: str = ""