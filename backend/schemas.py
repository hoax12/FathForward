from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class Location(BaseModel):
    zip_code: str | None = Field(default=None, max_length=5)
    city: str | None = Field(default=None, max_length=100)
    county: str | None = Field(default=None, max_length=100)

    @field_validator("county")
    @classmethod
    def normalize_county(cls, value: str | None) -> str | None:
        if value is None:
            return None
        county = value.strip()
        if county.casefold() in {"los angeles", "los angeles county"}:
            return "Los Angeles"
        return county or None


class EligibilityCriterion(BaseModel):
    id: str
    type: Literal["must", "preferred"]
    field: str
    operator: Literal["equals", "in", "contains", "gte", "lte", "exists"]
    value: Any
    description: str


class ClassifiedIntent(BaseModel):
    primary_intent: str
    urgency_level: Literal["immediate", "this_week", "this_month"] | None = None
    extracted_facts: dict[str, Any] = Field(default_factory=dict)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class ActionStep(BaseModel):
    description: str
    program_id: str | None = None
    is_parallel: bool = False
    deadline_note: str | None = None


class Program(BaseModel):
    data_kind: Literal["synthetic"]
    program_id: str
    name: str
    program_type: Literal["grant", "microloan", "fee_free_product", "referral"]
    description: str
    max_amount: int | None = None
    speed_to_fund: Literal["same_day", "1-3_days", "1-2_weeks", "varies"]
    eligibility_criteria: list[EligibilityCriterion] = Field(min_length=1)
    documents_needed: list[str] = Field(default_factory=list)


NEED_ALIASES = {"cash flow": "cashflow", "rent": "housing"}
Need = Literal["equipment", "cashflow", "housing", "food", "utilities", "childcare",
               "healthcare", "legal", "licensing"]


class IntakeProfile(BaseModel):
    location: Location = Field(default_factory=Location)
    income_band: Literal["0-20k", "20-35k", "35-50k", "50-75k", "75k+"] | None = None
    employment_status: Literal["self_employed", "1099_contractor", "employee", "unemployed"] | None = None
    business_type: Literal["food", "retail", "services", "healthcare", "childcare", "other"] | None = None
    urgent_needs: list[Need] | None = Field(default=None, max_length=10)
    monthly_revenue: int | None = Field(default=None, ge=0)

    @field_validator("urgent_needs", mode="before")
    @classmethod
    def normalize_needs(cls, value: Any) -> Any:
        if isinstance(value, list):
            return [NEED_ALIASES.get(item.strip().casefold(), item.strip().casefold())
                    if isinstance(item, str) else item for item in value]
        return value


class IntakeResponse(BaseModel):
    session_id: str
    owner_token: str
    status: Literal["complete"]


class ProgramMatch(BaseModel):
    data_kind: Literal["synthetic"]
    program_id: str
    name: str
    eligibility_score: float = Field(ge=0.0, le=1.0)
    eligibility_criteria_met: list[str] = Field(default_factory=list)
    eligibility_criteria_missing: list[str] = Field(default_factory=list)
    speed_to_fund: Literal["same_day", "1-3_days", "1-2_weeks", "varies"]
    max_amount: int | None = None
    program_type: Literal["grant", "microloan", "fee_free_product", "referral"]
    documents_needed: list[str] = Field(default_factory=list)


class RoutingResult(BaseModel):
    data_kind: Literal["synthetic"] = "synthetic"
    session_id: str
    classified_intent: ClassifiedIntent
    ranked_matches: list[ProgramMatch]
    action_plan: list[ActionStep] = Field(default_factory=list)
    fairness_flags: list[str] = Field(default_factory=list)
    generated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
