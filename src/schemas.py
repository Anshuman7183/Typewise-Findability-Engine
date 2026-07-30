"""Pydantic models and controlled values for the project CSV datasets."""

from __future__ import annotations

import json
import re
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, Field, HttpUrl, model_validator

from .platforms import Platform

Category = Literal["general_discovery", "competitor_alternatives", "compliance_enterprise", "business_outcomes", "vertical_workflow"]
OpportunityStatus = Literal["proposed", "selected", "in_progress", "launched", "measured"]
EvidenceType = Literal[
    "customer_story", "product_capability", "integration", "security",
    "compliance", "industry_use_case", "business_outcome", "company_information",
]


def _parse_json_list(value: Any) -> list[str]:
    """Parse the JSON-array convention for list-valued CSV cells."""
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return value
    if not isinstance(value, str):
        raise ValueError("must be a JSON array string")
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError("must be a valid JSON array string") from exc
    if not isinstance(parsed, list) or not all(isinstance(item, str) for item in parsed):
        raise ValueError("must be a JSON array of strings")
    return parsed


JsonStringList = Annotated[list[str], BeforeValidator(_parse_json_list)]


class QueryRecord(BaseModel):
    """A candidate-created buyer-query prioritisation input."""

    query_id: Annotated[str, Field(pattern=r"^Q\d{3}$")]
    query_text: Annotated[str, Field(min_length=1)]
    category: Category
    buyer_intent_score: Annotated[int, Field(ge=1, le=5)]
    typewise_relevance_score: Annotated[int, Field(ge=1, le=5)]
    collected_date: date

    @model_validator(mode="after")
    def check_text(self) -> "QueryRecord":
        if not self.query_text.strip():
            raise ValueError("query_text cannot be blank")
        return self


class ObservationRecord(BaseModel):
    """One manually collected discovery result."""

    observation_id: Annotated[str, Field(pattern=r"^OBS\d+$")]
    query_id: Annotated[str, Field(pattern=r"^Q\d{3}$")]
    platform: Platform
    raw_result: Annotated[str, Field(min_length=1)]
    vendors_mentioned: JsonStringList = Field(default_factory=list)
    vendor_order: JsonStringList = Field(default_factory=list)
    typewise_mentioned: bool
    typewise_position: int | None = None
    typewise_cited: bool
    cited_domains: JsonStringList = Field(default_factory=list)
    collected_date: date
    notes: str = ""

    @model_validator(mode="before")
    @classmethod
    def normalize_empty_position(cls, values: Any) -> Any:
        if isinstance(values, dict) and values.get("typewise_position") == "":
            values = dict(values)
            values["typewise_position"] = None
        return values

    @model_validator(mode="after")
    def check_consistency(self) -> "ObservationRecord":
        if not self.raw_result.strip():
            raise ValueError("raw_result cannot be blank")
        if self.typewise_position is not None and self.typewise_position < 1:
            raise ValueError("typewise_position must be a positive integer or empty")
        if not self.typewise_mentioned and self.typewise_position is not None:
            raise ValueError("typewise_position must be empty when typewise_mentioned is false")
        return self


class EvidenceRecord(BaseModel):
    """A future public Typewise evidence item."""

    evidence_id: Annotated[str, Field(pattern=r"^E\d{3}$")]
    title: Annotated[str, Field(min_length=1)]
    evidence_type: EvidenceType
    industry: str = ""
    problem_addressed: Annotated[str, Field(min_length=1)]
    outcome_summary: Annotated[str, Field(min_length=1)]
    source_url: HttpUrl
    relevant_categories: JsonStringList = Field(default_factory=list)
    accessed_date: date

    @model_validator(mode="after")
    def check_categories(self) -> "EvidenceRecord":
        if not self.title.strip():
            raise ValueError("title cannot be blank")
        allowed = {"general_discovery", "competitor_alternatives", "compliance_enterprise", "business_outcomes", "vertical_workflow"}
        invalid = set(self.relevant_categories) - allowed
        if invalid:
            raise ValueError(f"relevant_categories contains unsupported values: {sorted(invalid)}")
        return self


class OpportunityRecord(BaseModel):
    """Auditable opportunity structure; generation belongs to a later milestone."""

    opportunity_id: Annotated[str, Field(pattern=r"^OPP\d{3}$")]
    query_id: Annotated[str, Field(pattern=r"^Q\d{3}$")]
    visibility_gap: Annotated[str, Field(min_length=1)]
    dominant_competitors: JsonStringList = Field(default_factory=list)
    influential_sources: JsonStringList = Field(default_factory=list)
    matched_evidence_ids: JsonStringList = Field(default_factory=list)
    recommended_experiment: Annotated[str, Field(min_length=1)]
    distribution_channel: Annotated[str, Field(min_length=1)]
    expected_signal: Annotated[str, Field(min_length=1)]
    buyer_intent: Annotated[int, Field(ge=1, le=5)]
    typewise_relevance: Annotated[int, Field(ge=1, le=5)]
    evidence_strength: Annotated[int, Field(ge=1, le=5)]
    competitor_dominance: Annotated[int, Field(ge=1, le=5)]
    execution_ease: Annotated[int, Field(ge=1, le=5)]
    effort_score: Annotated[int, Field(ge=1, le=5)]
    total_opportunity_score: Annotated[int, Field(ge=5, le=25)]
    status: OpportunityStatus

    @model_validator(mode="after")
    def check_total(self) -> "OpportunityRecord":
        total = sum((self.buyer_intent, self.typewise_relevance, self.evidence_strength, self.competitor_dominance, self.execution_ease))
        if self.total_opportunity_score != total:
            raise ValueError("total_opportunity_score must equal the five scoring components")
        if any(re.fullmatch(r"E\d{3}", evidence_id) is None for evidence_id in self.matched_evidence_ids):
            raise ValueError("matched_evidence_ids must be JSON-array evidence IDs such as E001")
        return self
