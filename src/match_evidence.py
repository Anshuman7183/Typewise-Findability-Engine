"""Deterministic proof-to-query matching; it does not claim a visibility gap."""

from __future__ import annotations

import re

from .analysis_models import EvidenceMatch
from .schemas import EvidenceRecord, QueryRecord

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
_STOP_WORDS = {"ai", "and", "best", "customer", "for", "how", "platform", "service", "software", "support", "the", "to", "with"}
_TYPE_RELEVANCE = {
    "general_discovery": {"product_capability", "integration", "customer_story"},
    "competitor_alternatives": {"product_capability", "integration", "customer_story"},
    "compliance_enterprise": {"security", "compliance", "product_capability"},
    "business_outcomes": {"customer_story", "business_outcome", "product_capability"},
    "vertical_workflow": {"customer_story", "industry_use_case", "integration"},
}


def _keywords(text: str) -> set[str]:
    """Return meaningful lower-case tokens without generic customer-service terms."""
    return {token for token in _TOKEN_PATTERN.findall(text.casefold()) if len(token) > 2 and token not in _STOP_WORDS}


def match_evidence_to_query(query: QueryRecord, evidence_records: list[EvidenceRecord], *, limit: int = 3) -> list[EvidenceMatch]:
    """Return up to ``limit`` meaningful evidence matches sorted deterministically.

    Scores range from 1 to 9: category overlap contributes 3, industry overlap 2,
    up to 3 keyword overlaps contribute one point each, and relevant evidence type
    contributes 1. A record needs a score of at least 2 to be returned.
    """
    if limit < 1:
        return []
    query_keywords = _keywords(query.query_text)
    matches: list[EvidenceMatch] = []
    for evidence in evidence_records:
        categories = sorted(set([query.category]).intersection(evidence.relevant_categories))
        searchable = " ".join((evidence.title, evidence.industry, evidence.problem_addressed, evidence.outcome_summary))
        keywords = sorted(query_keywords.intersection(_keywords(searchable)))[:3]
        industry_tokens = _keywords(evidence.industry.replace("_", " ")) - {"cross", "industry"}
        industry_overlap = bool(query_keywords.intersection(industry_tokens))
        type_relevant = evidence.evidence_type in _TYPE_RELEVANCE[query.category]
        score = (3 if categories else 0) + len(keywords) + (2 if industry_overlap else 0) + (1 if type_relevant else 0)
        if score < 2:
            continue
        factors = []
        if categories:
            factors.append("category overlap")
        if keywords:
            factors.append("keywords: " + ", ".join(keywords))
        if industry_overlap:
            factors.append("industry overlap")
        if type_relevant:
            factors.append("relevant evidence type")
        matches.append(EvidenceMatch(
            evidence_id=evidence.evidence_id, evidence_title=evidence.title,
            evidence_source_url=str(evidence.source_url), match_score=score,
            matched_categories=categories, matched_keywords=keywords,
            match_reason="; ".join(factors),
        ))
    return sorted(matches, key=lambda item: (-item.match_score, item.evidence_id))[:limit]


def preview_evidence_matches(queries: list[QueryRecord], evidence_records: list[EvidenceRecord], *, limit: int = 3) -> dict[str, list[EvidenceMatch]]:
    """Return a deterministic research-preparation preview for every query."""
    return {query.query_id: match_evidence_to_query(query, evidence_records, limit=limit) for query in sorted(queries, key=lambda item: item.query_id)}
