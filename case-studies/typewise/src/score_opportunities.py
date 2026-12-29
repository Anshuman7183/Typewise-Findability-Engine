"""Deterministic, data-backed opportunity scoring and backlog exports."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .analysis_models import AnalysisResult, EvidenceMatch
from .calculate_visibility import calculate_visibility
from .match_evidence import match_evidence_to_query, preview_evidence_matches
from .platforms import ANALYSIS_SCOPES, AnalysisScope, platforms_for_scope
from .schemas import EvidenceRecord, ObservationRecord, OpportunityRecord, QueryRecord
from .validate_data import ROOT, validate_all_datasets

OUTPUT_DIR = ROOT / "outputs"
OPPORTUNITY_COLUMNS = ["opportunity_id", "query_id", "visibility_gap", "dominant_competitors", "influential_sources", "matched_evidence_ids", "recommended_experiment", "distribution_channel", "expected_signal", "effort_score", "total_opportunity_score", "status"]
MATCH_COLUMNS = ["query_id", "evidence_id", "evidence_title", "evidence_source_url", "match_score", "matched_categories", "matched_keywords", "match_reason"]


def calculate_opportunity_score(buyer_intent: int, typewise_relevance: int, evidence_strength: int, competitor_dominance: int, execution_ease: int) -> int:
    """Return the 5--25 PRD sum after validating each integer component."""
    components = (buyer_intent, typewise_relevance, evidence_strength, competitor_dominance, execution_ease)
    if any(not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 5 for value in components):
        raise ValueError("each opportunity score component must be an integer from 1 to 5")
    return sum(components)


def calculate_evidence_strength(matches: list[EvidenceMatch], evidence_records: list[EvidenceRecord]) -> int:
    """Score available proof from 1--5 using match count, quality, and source type."""
    if not matches:
        return 1
    evidence_by_id = {item.evidence_id: item for item in evidence_records}
    if any(match.evidence_id not in evidence_by_id for match in matches):
        raise ValueError("all evidence match IDs must exist in the evidence library")
    score = 2
    if len(matches) >= 2:
        score += 1
    if max(match.match_score for match in matches) >= 5:
        score += 1
    if any(evidence_by_id[match.evidence_id].evidence_type in {"customer_story", "business_outcome"} and evidence_by_id[match.evidence_id].source_url for match in matches):
        score += 1
    return min(score, 5)


def _competitor_dominance(query_id: str, observations: list[ObservationRecord]) -> tuple[int, list[str]]:
    """Score real competitor presence for one query; never infer it without observations."""
    records = [item for item in observations if item.query_id == query_id]
    if not records:
        raise ValueError("competitor dominance requires real observations")
    frequency: dict[str, int] = {}
    positions: dict[str, list[int]] = {}
    for record in records:
        for vendor in set(record.vendors_mentioned) - {"Typewise"}:
            frequency[vendor] = frequency.get(vendor, 0) + 1
        for position, vendor in enumerate(record.vendor_order, start=1):
            if vendor != "Typewise" and vendor not in record.vendor_order[:position - 1]:
                positions.setdefault(vendor, []).append(position)
    dominant = [vendor for vendor, _ in sorted(frequency.items(), key=lambda item: (-item[1], item[0]))]
    if not dominant:
        return 1, []
    top_frequency = frequency[dominant[0]] / len(records)
    absence_rate = sum(not item.typewise_mentioned for item in records) / len(records)
    average_position = sum(positions.get(dominant[0], [])) / len(positions.get(dominant[0], [1]))
    score = 1 + int(top_frequency >= 0.25) + int(top_frequency >= 0.5) + int(absence_rate >= 0.5) + int(average_position <= 2)
    return min(score, 5), dominant


def _recommendation(query: QueryRecord) -> tuple[str, str, str, int]:
    """Select a category-specific short experiment template and execution-ease score."""
    templates = {
        "general_discovery": (f"Buyer guide: evaluating {query.query_text}", "Customer-service practitioner newsletters and LinkedIn", "Qualified guide views and buyer conversations", 3),
        "competitor_alternatives": (f"Comparison page: {query.query_text}", "CX comparison-resource communities and search distribution", "Qualified comparison-page visits", 3),
        "compliance_enterprise": (f"Compliance guide: {query.query_text}", "European CX and compliance communities", "Qualified compliance-guide visits", 4),
        "business_outcomes": (f"Operational-outcome guide: {query.query_text}", "Customer-service operations communities", "Qualified resource views and conversations", 4),
        "vertical_workflow": (f"Industry-specific resource: {query.query_text}", "Relevant industry and CX communities", "Qualified industry-resource visits", 3),
    }
    return templates[query.category]


def generate_opportunity_backlog(
    queries: list[QueryRecord],
    observations: list[ObservationRecord],
    evidence_records: list[EvidenceRecord],
    analysis: AnalysisResult,
    *,
    scope: AnalysisScope = "primary",
) -> list[OpportunityRecord]:
    """Generate only eligible, observation-backed opportunities in deterministic order."""
    if analysis.scope != scope:
        raise ValueError(
            f"analysis scope {analysis.scope!r} does not match opportunity scope {scope!r}"
        )
    included = platforms_for_scope(scope)
    scoped_observations = [item for item in observations if item.platform in included]
    if not scoped_observations:
        return []
    gaps = {item.query_id: item for item in analysis.query_gaps}
    candidates: list[OpportunityRecord] = []
    for query in sorted(queries, key=lambda item: item.query_id):
        gap = gaps.get(query.query_id)
        if gap is None or gap.observations_collected == 0 or gap.typewise_mention_count == gap.observations_collected:
            continue
        if not (gap.competitors_mentioned or gap.frequently_cited_domains) or query.typewise_relevance_score < 3:
            continue
        matches = match_evidence_to_query(query, evidence_records)
        if not matches:
            continue
        dominance, competitors = _competitor_dominance(query.query_id, scoped_observations)
        experiment, channel, signal, execution_ease = _recommendation(query)
        evidence_strength = calculate_evidence_strength(matches, evidence_records)
        total = calculate_opportunity_score(query.buyer_intent_score, query.typewise_relevance_score, evidence_strength, dominance, execution_ease)
        candidates.append(OpportunityRecord(
            opportunity_id="OPP000", query_id=query.query_id,
            visibility_gap=f"Typewise was absent from {gap.observations_collected - gap.typewise_mention_count} of {gap.observations_collected} collected observations.",
            dominant_competitors=competitors, influential_sources=gap.frequently_cited_domains,
            matched_evidence_ids=[match.evidence_id for match in matches], recommended_experiment=experiment,
            distribution_channel=channel, expected_signal=signal, buyer_intent=query.buyer_intent_score,
            typewise_relevance=query.typewise_relevance_score, evidence_strength=evidence_strength,
            competitor_dominance=dominance, execution_ease=execution_ease, effort_score=execution_ease,
            total_opportunity_score=total, status="proposed",
        ))
    ordered = sorted(candidates, key=lambda item: (-item.total_opportunity_score, item.query_id))
    return [item.model_copy(update={"opportunity_id": f"OPP{index:03d}"}) for index, item in enumerate(ordered, start=1)]


def export_opportunity_outputs(
    preview: dict[str, list[EvidenceMatch]],
    backlog: list[OpportunityRecord],
    *,
    observation_count: int,
    scope: AnalysisScope = "primary",
    output_dir: Path = OUTPUT_DIR,
) -> None:
    """Write preview, backlog, and an honest opportunity report with stable ordering."""
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / f"evidence_match_preview_{scope}.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=MATCH_COLUMNS); writer.writeheader()
        for query_id in sorted(preview):
            for match in preview[query_id]:
                row = {"query_id": query_id, **match.model_dump()}
                row["matched_categories"] = json.dumps(row["matched_categories"])
                row["matched_keywords"] = json.dumps(row["matched_keywords"])
                writer.writerow(row)
    with (output_dir / f"opportunity_backlog_{scope}.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OPPORTUNITY_COLUMNS); writer.writeheader()
        for item in backlog:
            row = item.model_dump()
            for field in ("dominant_competitors", "influential_sources", "matched_evidence_ids"):
                row[field] = json.dumps(row[field])
            writer.writerow({field: row[field] for field in OPPORTUNITY_COLUMNS})
    lines = ["# Typewise Opportunity Report", "", f"- Analysis scope: `{scope}`", f"- Valid scoped discovery observations: {observation_count}", f"- Evidence-match preview rows: {sum(len(matches) for matches in preview.values())}", f"- Data-backed opportunities: {len(backlog)}", ""]
    if not observation_count:
        lines.extend(["## Data requirement", "", "Evidence matching is available as research preparation, but data-backed opportunities require real discovery observations. No opportunity has been generated.", ""])
    elif not backlog:
        lines.extend(["## Eligibility result", "", "No query met all data-backed opportunity eligibility rules in this observation snapshot.", ""])
    else:
        lines.extend(["## Backlog", "", "| ID | Query | Score | Status |", "| --- | --- | --- | --- |", *[f"| {item.opportunity_id} | {item.query_id} | {item.total_opportunity_score} | {item.status} |" for item in backlog], ""])
    lines.extend(["## Limitations", "", "Scores are a candidate-created prioritisation model, not an established marketing standard. This export does not select or launch an experiment.", ""])
    (output_dir / f"opportunity_report_{scope}.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    """Export deterministic match previews and eligible opportunities from production data."""
    parser = argparse.ArgumentParser(description="Score opportunities for a labelled platform scope.")
    parser.add_argument("--scope", choices=ANALYSIS_SCOPES, default="primary")
    args = parser.parse_args()
    results = validate_all_datasets()
    if not all(item.is_valid for item in results.values()):
        print("Cannot generate opportunity exports from invalid datasets.")
        return 1
    queries, observations, evidence = results["queries"].records, results["observations"].records, results["evidence"].records
    included = platforms_for_scope(args.scope)
    scoped_observations = [item for item in observations if item.platform in included]
    analysis = calculate_visibility(queries, observations, scope=args.scope)
    preview = preview_evidence_matches(queries, evidence)
    backlog = generate_opportunity_backlog(queries, observations, evidence, analysis, scope=args.scope)
    export_opportunity_outputs(preview, backlog, observation_count=len(scoped_observations), scope=args.scope)
    print(f"Analysis scope: {args.scope}")
    print(f"Evidence-match preview rows: {sum(len(matches) for matches in preview.values())}")
    print(f"Data-backed opportunities: {len(backlog)}")
    if not scoped_observations:
        print("Platform observations are required before a data-backed opportunity can be generated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
