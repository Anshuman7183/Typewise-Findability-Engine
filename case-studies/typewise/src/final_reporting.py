"""Canonical final dashboard and executive-report exports for the frozen collection."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .audit_observations import audit_observations
from .calculate_visibility import calculate_visibility
from .capture_quality import assess_capture_quality
from .collection_status import build_collection_status
from .match_evidence import preview_evidence_matches
from .platforms import ANALYSIS_SCOPES, platforms_for_scope
from .reviewed_vendor_orders import load_review_registry
from .score_opportunities import generate_opportunity_backlog
from .validate_data import ROOT, validate_all_datasets

OUTPUT_DIR = ROOT / "outputs"
FINAL_JSON = "final_analysis.json"
FINAL_REPORT = "final_executive_report.md"
QUERY_COLUMNS = [
    "scope", "query_id", "query_text", "category", "response_classification",
    "typewise_mentioned", "typewise_cited", "best_typewise_position",
    "platforms_with_typewise", "leading_competitor", "competitors_mentioned",
    "matched_evidence_ids", "opportunity_id", "analysis_readiness",
]
COMPETITOR_COLUMNS = [
    "scope", "vendor", "mention_count", "share_of_voice", "average_position",
    "first_position_count", "platform_distribution", "query_distribution",
]
GAP_COLUMNS = [
    "scope", "query_id", "query_text", "category", "typewise_mentioned",
    "typewise_cited", "best_typewise_position", "platforms_with_typewise",
    "leading_competitor", "response_classification", "matched_evidence_ids",
    "opportunity_id", "interpretive_limitation",
]
OPPORTUNITY_COLUMNS = [
    "opportunity_id", "query_id", "query_text", "score", "status", "rationale",
    "visibility_gap", "matched_evidence_ids", "recommended_action", "supporting_platforms",
    "distribution_channel", "success_metric", "measurement_method", "limitation",
]
QUALITY_COLUMNS = [
    "metric", "value", "interpretation",
]
EXPERIMENT_COLUMNS = [
    "opportunity_id", "target_query", "target_cluster", "observed_gap",
    "supporting_platforms", "matched_evidence_ids", "proposed_asset_or_change",
    "success_metric", "measurement_method", "important_limitation",
]


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _write_csv(path: Path, columns: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _scope_query_rows(
    scope: str,
    queries: list[Any],
    observations: list[Any],
    evidence_preview: dict[str, list[Any]],
    opportunity_ids: dict[str, str],
) -> list[dict[str, Any]]:
    included = platforms_for_scope(scope)  # type: ignore[arg-type]
    query_by_id = {query.query_id: query for query in queries}
    grouped: dict[str, list[Any]] = defaultdict(list)
    for item in observations:
        if item.platform in included:
            grouped[item.query_id].append(item)
    rows: list[dict[str, Any]] = []
    for query_id in sorted(query_by_id):
        records = grouped[query_id]
        appearances = [item for item in records if item.typewise_mentioned]
        positions = [item.typewise_position for item in appearances if item.typewise_position is not None]
        frequencies = Counter(vendor for item in records for vendor in set(item.vendors_mentioned) if vendor != "Typewise")
        leading = next((vendor for vendor, _ in sorted(frequencies.items(), key=lambda pair: (-pair[1], pair[0]))), "None observed")
        classifications = {"generic guidance" if not item.vendor_order else "vendor-bearing" for item in records}
        classification = next(iter(classifications)) if len(classifications) == 1 else "mixed"
        rows.append({
            "scope": scope,
            "query_id": query_id,
            "query_text": query_by_id[query_id].query_text,
            "category": query_by_id[query_id].category,
            "response_classification": classification,
            "typewise_mentioned": bool(appearances),
            "typewise_cited": any(item.typewise_cited for item in records),
            "best_typewise_position": min(positions) if positions else None,
            "platforms_with_typewise": [platform for platform in included if any(item.platform == platform and item.typewise_mentioned for item in records)],
            "leading_competitor": leading,
            "competitors_mentioned": [vendor for vendor, _ in sorted(frequencies.items(), key=lambda pair: (-pair[1], pair[0]))],
            "matched_evidence_ids": [match.evidence_id for match in evidence_preview[query_id]],
            "opportunity_id": opportunity_ids.get(query_id, ""),
            "analysis_readiness": "complete" if len(records) == len(included) else "partial",
        })
    return rows


def _competitor_rows(scope: str, observations: list[Any]) -> list[dict[str, Any]]:
    included = platforms_for_scope(scope)  # type: ignore[arg-type]
    scoped = [item for item in observations if item.platform in included]
    mentions: Counter[str] = Counter()
    positions: dict[str, list[int]] = defaultdict(list)
    first_positions: Counter[str] = Counter()
    platforms: dict[str, set[str]] = defaultdict(set)
    queries: dict[str, set[str]] = defaultdict(set)
    for item in scoped:
        for vendor in set(item.vendors_mentioned) - {"Typewise"}:
            mentions[vendor] += 1
            platforms[vendor].add(item.platform)
            queries[vendor].add(item.query_id)
        if item.vendor_order:
            first = item.vendor_order[0]
            if first != "Typewise":
                first_positions[first] += 1
        for position, vendor in enumerate(item.vendor_order, start=1):
            if vendor != "Typewise" and vendor not in item.vendor_order[:position - 1]:
                positions[vendor].append(position)
    return [{
        "scope": scope, "vendor": vendor, "mention_count": count,
        "share_of_voice": count / len(scoped) if scoped else 0.0,
        "average_position": round(sum(positions[vendor]) / len(positions[vendor]), 3) if positions[vendor] else None,
        "first_position_count": first_positions[vendor],
        "platform_distribution": sorted(platforms[vendor]),
        "query_distribution": sorted(queries[vendor]),
    } for vendor, count in sorted(mentions.items(), key=lambda pair: (-pair[1], pair[0]))]



def _observation_rows(scope: str, observations: list[Any]) -> list[dict[str, Any]]:
    """Expose retained observation fields for read-only dashboard filtering."""
    included = platforms_for_scope(scope)  # type: ignore[arg-type]
    return [{
        "scope": scope, "observation_id": item.observation_id, "query_id": item.query_id,
        "platform": item.platform,
        "response_classification": "generic guidance" if not item.vendor_order else "vendor-bearing",
        "vendor_order": item.vendor_order, "typewise_mentioned": item.typewise_mentioned,
        "typewise_cited": item.typewise_cited, "typewise_position": item.typewise_position,
    } for item in sorted(observations, key=lambda record: record.observation_id) if item.platform in included]


def _typewise_position_metrics(observations: list[Any]) -> dict[str, Any]:
    positions = [item.typewise_position for item in observations if item.typewise_position is not None]
    return {
        "typewise_first_position_count": sum(position == 1 for position in positions),
        "typewise_average_position": round(sum(positions) / len(positions), 3) if positions else None,
    }

def _quality_summary(observations: list[Any], review_registry: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    qualities = [assess_capture_quality(item.raw_result, item.platform) for item in observations]
    findings = audit_observations()
    warnings = [item for item in findings if item["severity"] == "warning"]
    categories = Counter(item["check"] for item in warnings)
    generic = sum(not item.vendor_order for item in observations)
    approved = sorted(query_id for query_id, entry in review_registry.items() if isinstance(entry, dict) and entry.get("status") == "approved")
    summary = {
        "validation_errors": sum(item["severity"] == "error" for item in findings),
        "quality_warning_count": len(warnings),
        "warning_categories": dict(sorted(categories.items())),
        "url_completeness": dict(sorted(Counter(item.url_completeness for item in qualities).items())),
        "citation_completeness": dict(sorted(Counter(item.citation_completeness for item in qualities).items())),
        "metadata_completeness": dict(sorted(Counter(item.metadata_completeness for item in qualities).items())),
        "generic_guidance_observations": generic,
        "reviewed_queries_approved": len(approved),
        "reviewed_query_ids": approved,
        "duplicate_review_keys": [],
        "methodological_limitations": [
            "Observations are manual, session-specific snapshots and can vary by time, geography, account, model, personalization, and product changes.",
            "A visible evidence-to-query match supports a content experiment; it does not prove that any platform should mention Typewise.",
            "Empty vendor orders represent complete generic-guidance responses when retained captures contain no substantive vendor recommendation.",
            "Unavailable source URLs and partial metadata are reported as capture-quality limitations and are not fabricated.",
        ],
    }
    return summary, findings


def build_final_analysis() -> dict[str, Any]:
    """Build one deterministic data model for the dashboard, report, and exports."""
    results = validate_all_datasets()
    if not all(result.is_valid for result in results.values()):
        messages = "; ".join(str(issue) for result in results.values() for issue in result.errors)
        raise ValueError(f"Cannot build final analysis from invalid datasets: {messages}")
    queries = results["queries"].records
    observations = results["observations"].records
    evidence = results["evidence"].records
    collection = build_collection_status()
    registry = load_review_registry()
    expected_queries = {query.query_id for query in queries}
    approved = {query_id for query_id, entry in registry.items() if isinstance(entry, dict) and entry.get("status") == "approved"}
    if set(registry) != expected_queries or approved != expected_queries:
        raise ValueError("Final reporting requires exactly one approved reviewed-order entry for every collected query.")
    if collection["duplicate_combinations"]:
        raise ValueError("Final reporting requires no duplicate query/platform observations.")
    preview = preview_evidence_matches(queries, evidence)
    scopes: dict[str, Any] = {}
    primary_backlog: list[Any] = []
    for scope in ANALYSIS_SCOPES:
        visibility = calculate_visibility(queries, observations, scope=scope)
        backlog = generate_opportunity_backlog(queries, observations, evidence, visibility, scope=scope)
        if scope == "primary":
            primary_backlog = backlog
        opportunity_ids = {item.query_id: item.opportunity_id for item in backlog}
        scopes[scope] = {
            "summary": {**visibility.summary.model_dump(mode="json"), **_typewise_position_metrics([item for item in observations if item.platform in platforms_for_scope(scope)])},
            "included_platforms": visibility.included_platforms,
            "most_visible_competitor": visibility.most_visible_competitor,
            "platform_visibility": [item.model_dump(mode="json") for item in visibility.visibility_by_platform],
            "category_visibility": [item.model_dump(mode="json") for item in visibility.visibility_by_category],
            "competitors": _competitor_rows(scope, observations),
            "query_results": _scope_query_rows(scope, queries, observations, preview, opportunity_ids),
            "observations": _observation_rows(scope, observations),
            "cited_domains": [item.model_dump(mode="json") for item in visibility.cited_domain_frequency],
        }
    quality, quality_findings = _quality_summary(observations, registry)
    opportunities = []
    query_by_id = {item.query_id: item for item in queries}
    primary_records = [item for item in observations if item.platform in platforms_for_scope("primary")]
    for item in primary_backlog:
        supporting = sorted({record.platform for record in primary_records if record.query_id == item.query_id and not record.typewise_mentioned})
        opportunities.append({
            "opportunity_id": item.opportunity_id, "query_id": item.query_id,
            "query_text": query_by_id[item.query_id].query_text,
            "score": item.total_opportunity_score, "status": item.status,
            "rationale": f"Buyer intent {item.buyer_intent}/5; Typewise relevance {item.typewise_relevance}/5; evidence strength {item.evidence_strength}/5; competitor dominance {item.competitor_dominance}/5; execution ease {item.execution_ease}/5.",
            "visibility_gap": item.visibility_gap, "matched_evidence_ids": item.matched_evidence_ids,
            "recommended_action": item.recommended_experiment, "supporting_platforms": supporting,
            "distribution_channel": item.distribution_channel, "success_metric": item.expected_signal,
            "measurement_method": "Re-run the exact stored query on the same labelled platforms after the change and compare retained, normalized observations by scope.",
            "limitation": "This is a prioritisation recommendation from the observed snapshot, not a guarantee of inclusion or causal impact.",
        })
    evidence_rows = []
    matched_by_evidence: dict[str, list[str]] = defaultdict(list)
    for query_id, matches in preview.items():
        for match in matches:
            matched_by_evidence[match.evidence_id].append(query_id)
    for item in sorted(evidence, key=lambda record: record.evidence_id):
        evidence_rows.append({**item.model_dump(mode="json"), "matched_queries": sorted(matched_by_evidence[item.evidence_id])})
    experiments = [{
        "opportunity_id": item["opportunity_id"], "target_query": item["query_text"],
        "target_cluster": query_by_id[item["query_id"]].category, "observed_gap": item["visibility_gap"],
        "supporting_platforms": item["supporting_platforms"], "matched_evidence_ids": item["matched_evidence_ids"],
        "proposed_asset_or_change": item["recommended_action"], "success_metric": item["success_metric"],
        "measurement_method": item["measurement_method"], "important_limitation": item["limitation"],
    } for item in opportunities]
    return {
        "dataset": {"queries": len(queries), "primary_observations": collection["primary_collected"], "extended_observations": collection["extended_collected"], "total_observations": collection["total_observations"], "collection_complete": not collection["primary_remaining"] and not collection["extended_remaining"], "review_complete": len(approved) == len(queries), "duplicate_observations": collection["duplicate_combinations"]},
        "scopes": scopes,
        "opportunities": opportunities,
        "evidence": evidence_rows,
        "quality": quality,
        "quality_findings": quality_findings,
        "experiments": experiments,
    }


def _csv_row(row: dict[str, Any], columns: list[str]) -> dict[str, Any]:
    return {column: _json(row[column]) if isinstance(row.get(column), (list, dict)) else row.get(column, "") for column in columns}


def render_executive_report(analysis: dict[str, Any]) -> str:
    """Render a concise, deterministic executive report from the canonical result."""
    dataset = analysis["dataset"]
    lines = [
        "# Typewise Findability Engine: Final Executive Report", "",
        "## Executive summary", "",
        f"- Observed fact: {dataset['queries']} buyer queries, {dataset['primary_observations']} primary observations, {dataset['extended_observations']} extended observations, and {dataset['total_observations']} total observations are retained.",
        f"- Observed fact: collection complete = {dataset['collection_complete']}; reviewed-order coverage complete = {dataset['review_complete']}; duplicate observations = {len(dataset['duplicate_observations'])}.",
    ]
    for scope in ANALYSIS_SCOPES:
        result = analysis["scopes"][scope]
        summary = result["summary"]
        lines.append(f"- Deterministic calculated metric ({scope}): Typewise mentioned in {summary['typewise_mention_count']}/{summary['total_observations']} ({summary['typewise_mention_rate']:.2%}); cited in {summary['typewise_citation_count']}/{summary['total_observations']} ({summary['typewise_citation_rate']:.2%}); first positions: {summary['typewise_first_position_count']}; average position: {summary['typewise_average_position'] if summary['typewise_average_position'] is not None else 'not mentioned'}; most visible competitor: {result['most_visible_competitor'] or 'none'}.")
    lines.extend(["", "## Methodology", "", "- Observed fact: each record preserves one exact-query, manually retained platform response and reviewed first-substantive vendor order.", "- Deterministic calculated metric: vendors are counted at most once per observation; position is the one-based first appearance; scopes remain explicitly labelled.", "- Interpretive limitation: this snapshot is not market share, statistical significance, or evidence of causality.", "", "## Typewise visibility and competitor findings", ""])
    for scope in ANALYSIS_SCOPES:
        top = analysis["scopes"][scope]["competitors"][:5]
        lines.append(f"### {scope.title()} scope")
        lines.append("")
        lines.append("| Competitor | Mentions | Average position | First positions |")
        lines.append("| --- | ---: | ---: | ---: |")
        lines.extend(f"| {item['vendor']} | {item['mention_count']} | {item['average_position'] if item['average_position'] is not None else 'n/a'} | {item['first_position_count']} |" for item in top)
        lines.append("")
    gaps = [item for item in analysis["scopes"]["primary"]["query_results"] if not item["typewise_mentioned"]]
    lines.extend(["## Query-gap findings", "", f"- Observed fact: Typewise is absent in {len(gaps)} of {len(analysis['scopes']['primary']['query_results'])} primary-scope query summaries.", "- Evidence-backed recommendation: prioritize the ranked backlog below only where the observed gap, supporting platforms, and matched evidence are all present.", "", "## Ranked opportunities", "", "| ID | Query | Score | Evidence |", "| --- | --- | ---: | --- |"])
    lines.extend(f"| {item['opportunity_id']} | {item['query_id']} | {item['score']} | {', '.join(item['matched_evidence_ids'])} |" for item in analysis["opportunities"])
    quality = analysis["quality"]
    lines.extend(["", "## Data quality and limitations", "", f"- Observed fact: validation errors = {quality['validation_errors']}; capture-quality warnings = {quality['quality_warning_count']}; generic-guidance observations = {quality['generic_guidance_observations']}.", f"- Observed fact: URL completeness = {quality['url_completeness']}; metadata completeness = {quality['metadata_completeness']}.", *[f"- Interpretive limitation: {item}" for item in quality["methodological_limitations"]], "", "## Recommended next experiments", ""])
    for item in analysis["experiments"][:5]:
        lines.append(f"- Evidence-backed recommendation: {item['proposed_asset_or_change']} for {item['target_query']} (supporting platforms: {', '.join(item['supporting_platforms'])}; evidence: {', '.join(item['matched_evidence_ids'])}; success metric: {item['success_metric']}). Limitation: {item['important_limitation']}")
    lines.append("")
    return "\n".join(lines)


def write_final_outputs(analysis: dict[str, Any], output_dir: Path = OUTPUT_DIR) -> None:
    """Write all final artifacts from a canonical result without modifying production data."""
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / FINAL_JSON).write_text(json.dumps(analysis, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    (output_dir / FINAL_REPORT).write_text(render_executive_report(analysis), encoding="utf-8")
    query_rows = [row for scope in ANALYSIS_SCOPES for row in analysis["scopes"][scope]["query_results"]]
    competitor_rows = [row for scope in ANALYSIS_SCOPES for row in analysis["scopes"][scope]["competitors"]]
    gap_rows = [row for row in query_rows if not row["typewise_mentioned"]]
    _write_csv(output_dir / "final_query_results.csv", QUERY_COLUMNS, [_csv_row(row, QUERY_COLUMNS) for row in query_rows])
    _write_csv(output_dir / "final_competitor_visibility.csv", COMPETITOR_COLUMNS, [_csv_row(row, COMPETITOR_COLUMNS) for row in competitor_rows])
    _write_csv(output_dir / "final_typewise_gaps.csv", GAP_COLUMNS, [_csv_row({**row, "interpretive_limitation": "Absence is an observed result, not missing data or proof of an expected mention."}, GAP_COLUMNS) for row in gap_rows])
    opportunity_rows = [_csv_row(row, OPPORTUNITY_COLUMNS) for row in analysis["opportunities"]]
    _write_csv(output_dir / "final_opportunity_backlog.csv", OPPORTUNITY_COLUMNS, opportunity_rows)
    _write_csv(output_dir / "final_opportunities.csv", OPPORTUNITY_COLUMNS, opportunity_rows)
    quality_rows = [
        {"metric": "validation_errors", "value": analysis["quality"]["validation_errors"], "interpretation": "Must remain zero for a valid final dataset."},
        {"metric": "quality_warning_count", "value": analysis["quality"]["quality_warning_count"], "interpretation": "Capture-quality limitations, not fabricated replacements."},
        {"metric": "generic_guidance_observations", "value": analysis["quality"]["generic_guidance_observations"], "interpretation": "Complete responses with empty vendor orders remain valid."},
        {"metric": "url_completeness", "value": analysis["quality"]["url_completeness"], "interpretation": "Visible URLs may be unavailable even where a genuine answer is retained."},
        {"metric": "metadata_completeness", "value": analysis["quality"]["metadata_completeness"], "interpretation": "Unknown metadata is retained rather than inferred."},
    ]
    _write_csv(output_dir / "final_data_quality.csv", QUALITY_COLUMNS, [_csv_row(row, QUALITY_COLUMNS) for row in quality_rows])
    _write_csv(output_dir / "final_recommended_experiments.csv", EXPERIMENT_COLUMNS, [_csv_row(row, EXPERIMENT_COLUMNS) for row in analysis["experiments"]])


def main() -> int:
    parser = argparse.ArgumentParser(description="Build deterministic final dashboard and executive-report artifacts.")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()
    try:
        analysis = build_final_analysis()
        write_final_outputs(analysis, args.output_dir)
    except ValueError as exc:
        print(exc)
        return 1
    print(f"Generated final dashboard and report artifacts in {args.output_dir}")
    print(f"Data-backed primary opportunities: {len(analysis['opportunities'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
