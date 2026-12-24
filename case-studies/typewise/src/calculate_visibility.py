"""Deterministic visibility analysis for validated discovery observations."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from collections.abc import Sequence

from .analysis_models import AnalysisResult, DomainFrequency, QueryGapRecord, SegmentVisibility, VendorVisibility, VisibilitySummary
from .platforms import ANALYSIS_SCOPES, PRIMARY_PLATFORMS, AnalysisScope, platforms_for_scope
from .schemas import ObservationRecord, QueryRecord
from .validate_data import validate_all_datasets

# Compatibility name for callers that mean the original PRD scope.
PLATFORMS = PRIMARY_PLATFORMS


def _rate(count: int, total: int) -> float:
    """Return a zero-safe numeric rate rather than a formatted percentage."""
    return count / total if total else 0.0


def _segment_visibility(segment: str, observations: Sequence[ObservationRecord]) -> SegmentVisibility:
    """Calculate Typewise counts and rates for one supplied observation segment."""
    total = len(observations)
    mentions = sum(record.typewise_mentioned for record in observations)
    citations = sum(record.typewise_cited for record in observations)
    return SegmentVisibility(
        segment=segment, observation_count=total, typewise_mention_count=mentions,
        typewise_mention_rate=_rate(mentions, total), typewise_citation_count=citations,
        typewise_citation_rate=_rate(citations, total),
    )


def calculate_visibility(
    queries: Sequence[QueryRecord],
    observations: Sequence[ObservationRecord],
    *,
    scope: AnalysisScope = "primary",
) -> AnalysisResult:
    """Analyse only the explicitly labelled platform scope."""
    included_platforms = platforms_for_scope(scope)
    scoped_observations = [record for record in observations if record.platform in included_platforms]
    total = len(scoped_observations)
    mention_count = sum(record.typewise_mentioned for record in scoped_observations)
    citation_count = sum(record.typewise_cited for record in scoped_observations)

    vendor_counts: Counter[str] = Counter()
    positions: dict[str, list[int]] = defaultdict(list)
    domains: Counter[str] = Counter()
    by_platform: dict[str, list[ObservationRecord]] = defaultdict(list)
    by_query: dict[str, list[ObservationRecord]] = defaultdict(list)
    for record in scoped_observations:
        by_platform[record.platform].append(record)
        by_query[record.query_id].append(record)
        for vendor in set(record.vendors_mentioned):
            vendor_counts[vendor] += 1
        for position, vendor in enumerate(record.vendor_order, start=1):
            if vendor not in record.vendor_order[:position - 1]:
                positions[vendor].append(position)
        for domain in set(record.cited_domains):
            domains[domain] += 1

    vendors = [VendorVisibility(
        vendor=vendor, mention_count=count, share_of_voice=_rate(count, total),
        average_position=(sum(positions[vendor]) / len(positions[vendor])) if positions[vendor] else None,
    ) for vendor, count in sorted(vendor_counts.items(), key=lambda item: (-item[1], item[0]))]
    competitors = [item for item in vendors if item.vendor != "Typewise"]
    most_visible = competitors[0].vendor if competitors else None

    platform_segments = [_segment_visibility(platform, by_platform[platform]) for platform in included_platforms if by_platform[platform]]
    query_by_id = {query.query_id: query for query in queries}
    category_order = sorted({query_by_id[record.query_id].category for record in observations})
    category_segments = [_segment_visibility(category, [record for record in observations if query_by_id[record.query_id].category == category]) for category in category_order]

    gaps: list[QueryGapRecord] = []
    for query in sorted(queries, key=lambda item: item.query_id):
        records = by_query[query.query_id]
        platforms = [platform for platform in included_platforms if any(item.platform == platform for item in records)]
        missing = [platform for platform in included_platforms if platform not in platforms]
        query_competitors = sorted({vendor for item in records for vendor in item.vendors_mentioned if vendor != "Typewise"})
        query_domains = Counter(domain for item in records for domain in set(item.cited_domains))
        readiness = "complete" if len(platforms) == len(included_platforms) else "partial" if platforms else "not_collected"
        gaps.append(QueryGapRecord(
            query_id=query.query_id, query_text=query.query_text, category=query.category,
            buyer_intent_score=query.buyer_intent_score, typewise_relevance_score=query.typewise_relevance_score,
            observations_collected=len(records), platforms_collected=platforms,
            typewise_mention_count=sum(item.typewise_mentioned for item in records),
            typewise_citation_count=sum(item.typewise_cited for item in records),
            competitors_mentioned=query_competitors,
            frequently_cited_domains=[domain for domain, _ in sorted(query_domains.items(), key=lambda item: (-item[1], item[0]))],
            missing_platforms=missing, analysis_readiness=readiness,
        ))

    return AnalysisResult(
        scope=scope,
        included_platforms=list(included_platforms),
        summary=VisibilitySummary(
            total_observations=total, typewise_mention_count=mention_count, typewise_mention_rate=_rate(mention_count, total),
            typewise_citation_count=citation_count, typewise_citation_rate=_rate(citation_count, total), insufficient_data=total == 0,
        ),
        vendor_visibility=vendors, most_visible_competitor=most_visible,
        visibility_by_platform=platform_segments, visibility_by_category=category_segments,
        cited_domain_frequency=[DomainFrequency(domain=domain, citation_count=count) for domain, count in sorted(domains.items(), key=lambda item: (-item[1], item[0]))],
        query_gaps=gaps,
    )


def load_production_analysis(scope: AnalysisScope = "primary") -> AnalysisResult:
    """Load production datasets and reject invalid data before calculating analysis."""
    results = validate_all_datasets()
    if not all(result.is_valid for result in results.values()):
        messages = "; ".join(str(issue) for result in results.values() for issue in result.errors)
        raise ValueError(f"Cannot analyse invalid datasets: {messages}")
    return calculate_visibility(results["queries"].records, results["observations"].records, scope=scope)


def main() -> int:
    """Print a concise non-mutating analysis summary for production data."""
    parser = argparse.ArgumentParser(description="Calculate visibility for a labelled platform scope.")
    parser.add_argument("--scope", choices=ANALYSIS_SCOPES, default="primary")
    args = parser.parse_args()
    try:
        result = load_production_analysis(args.scope)
    except ValueError as exc:
        print(exc)
        return 1
    summary = result.summary
    print(f"Analysis scope: {result.scope}")
    print(f"Included platforms: {', '.join(result.included_platforms)}")
    print(f"Observations: {summary.total_observations}")
    print(f"Typewise mention rate: {summary.typewise_mention_rate:.1%}")
    print(f"Typewise citation rate: {summary.typewise_citation_rate:.1%}")
    print(f"Most visible competitor: {result.most_visible_competitor or 'none'}")
    if summary.insufficient_data:
        print("Insufficient data: collect real platform observations before drawing visibility conclusions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
