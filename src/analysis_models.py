"""Serializable models returned by the visibility-analysis milestone."""

from __future__ import annotations

from pydantic import BaseModel, Field

from .platforms import AnalysisScope


class VisibilitySummary(BaseModel):
    """Top-level counts and rates for a validated observation snapshot."""

    total_observations: int = Field(ge=0)
    typewise_mention_count: int = Field(ge=0)
    typewise_mention_rate: float = Field(ge=0.0, le=1.0)
    typewise_citation_count: int = Field(ge=0)
    typewise_citation_rate: float = Field(ge=0.0, le=1.0)
    insufficient_data: bool


class VendorVisibility(BaseModel):
    """Visibility measures for one canonical vendor."""

    vendor: str
    mention_count: int = Field(ge=0)
    share_of_voice: float = Field(ge=0.0, le=1.0)
    average_position: float | None = Field(default=None, ge=1.0)


class SegmentVisibility(BaseModel):
    """Typewise visibility within one platform or query-category segment."""

    segment: str
    observation_count: int = Field(ge=0)
    typewise_mention_count: int = Field(ge=0)
    typewise_mention_rate: float = Field(ge=0.0, le=1.0)
    typewise_citation_count: int = Field(ge=0)
    typewise_citation_rate: float = Field(ge=0.0, le=1.0)


class DomainFrequency(BaseModel):
    """The number of observations citing one canonical domain."""

    domain: str
    citation_count: int = Field(ge=0)


class EvidenceMatch(BaseModel):
    """Auditable deterministic relevance match between one query and evidence item."""

    evidence_id: str
    evidence_title: str
    evidence_source_url: str
    match_score: int = Field(ge=1, le=9)
    matched_categories: list[str]
    matched_keywords: list[str]
    match_reason: str


class QueryGapRecord(BaseModel):
    """Coverage and observed visibility for one buyer query; not an opportunity score."""

    query_id: str
    query_text: str
    category: str
    buyer_intent_score: int
    typewise_relevance_score: int
    observations_collected: int = Field(ge=0)
    platforms_collected: list[str]
    typewise_mention_count: int = Field(ge=0)
    typewise_citation_count: int = Field(ge=0)
    competitors_mentioned: list[str]
    frequently_cited_domains: list[str]
    missing_platforms: list[str]
    analysis_readiness: str


class AnalysisResult(BaseModel):
    """Complete deterministic result used by the CLI, report, and Streamlit preview."""

    scope: AnalysisScope
    included_platforms: list[str]
    summary: VisibilitySummary
    vendor_visibility: list[VendorVisibility]
    most_visible_competitor: str | None
    visibility_by_platform: list[SegmentVisibility]
    visibility_by_category: list[SegmentVisibility]
    cited_domain_frequency: list[DomainFrequency]
    query_gaps: list[QueryGapRecord]
