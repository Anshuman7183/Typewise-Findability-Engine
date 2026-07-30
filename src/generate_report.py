"""Deterministic Markdown, JSON, and CSV exports for visibility analysis."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from .analysis_models import AnalysisResult
from .calculate_visibility import calculate_visibility
from .platforms import ANALYSIS_SCOPES, AnalysisScope
from .validate_data import ROOT, validate_all_datasets

OUTPUT_DIR = ROOT / "outputs"
GAP_COLUMNS = [
    "query_id", "query_text", "category", "buyer_intent_score", "typewise_relevance_score",
    "observations_collected", "platforms_collected", "typewise_mention_count", "typewise_citation_count",
    "competitors_mentioned", "frequently_cited_domains", "missing_platforms", "analysis_readiness",
]


def _percentage(value: float) -> str:
    """Format a numeric rate only at presentation time."""
    return f"{value:.1%}"


def _table(rows: list[list[str]], headings: list[str]) -> str:
    """Return a small deterministic Markdown table or an explicit empty state."""
    if not rows:
        return "No observations available.\n"
    header = "| " + " | ".join(headings) + " |\n"
    divider = "| " + " | ".join("---" for _ in headings) + " |\n"
    body = "".join("| " + " | ".join(row) + " |\n" for row in rows)
    return header + divider + body


def render_markdown_report(result: AnalysisResult, *, query_count: int, evidence_count: int) -> str:
    """Render an honest report from an analysis result without inventing findings."""
    summary = result.summary
    lines = [
        "# Typewise Visibility Report", "", "## Snapshot metadata", "",
        f"- Generated at (UTC): {datetime.now(timezone.utc).replace(microsecond=0).isoformat()}",
        f"- Analysis scope: `{result.scope}`.",
        f"- Included platforms: {', '.join(result.included_platforms)}.",
        "- Source: validated local CSV snapshot.",
        "- Snapshot limitation: results may vary by time, geography, personalization, account, model, session, and product changes.",
        "", "## Dataset coverage", "",
        f"- Buyer queries: {query_count}", f"- Typewise evidence items: {evidence_count}",
        f"- Valid discovery observations: {summary.total_observations}", "",
        "## Typewise visibility", "",
        f"- Mention count and rate: {summary.typewise_mention_count} ({_percentage(summary.typewise_mention_rate)})",
        f"- Direct-citation count and rate: {summary.typewise_citation_count} ({_percentage(summary.typewise_citation_rate)})", "",
    ]
    if summary.insufficient_data:
        lines.extend(["## Data limitation", "", "No visibility conclusions can be drawn yet because no real platform observations have been collected.", ""])
    lines.extend(["## Competitor visibility", "", _table([[item.vendor, str(item.mention_count), _percentage(item.share_of_voice), "" if item.average_position is None else f"{item.average_position:.2f}"] for item in result.vendor_visibility if item.vendor != "Typewise"], ["Vendor", "Mentions", "Share of voice", "Average position"]), "## Visibility by platform", "", _table([[item.segment, str(item.observation_count), _percentage(item.typewise_mention_rate), _percentage(item.typewise_citation_rate)] for item in result.visibility_by_platform], ["Platform", "Observations", "Mention rate", "Citation rate"]), "## Visibility by category", "", _table([[item.segment, str(item.observation_count), _percentage(item.typewise_mention_rate), _percentage(item.typewise_citation_rate)] for item in result.visibility_by_category], ["Category", "Observations", "Mention rate", "Citation rate"]), "## Most cited domains", "", _table([[item.domain, str(item.citation_count)] for item in result.cited_domain_frequency], ["Domain", "Citations"]), "## Query-level gaps", "", _table([[gap.query_id, gap.category, str(gap.observations_collected), ", ".join(gap.missing_platforms) or "none", gap.analysis_readiness] for gap in result.query_gaps], ["Query", "Category", "Observations", "Missing platforms", "Readiness"]), "## Data limitations", "", "This report does not calculate evidence matches, opportunities, recommendations, or final dashboard rankings. It represents only the collected observation snapshot.", ""])
    return "\n".join(lines)


def _write_gap_csv(path: Path, result: AnalysisResult) -> None:
    """Export query gaps with JSON-array storage for list-valued fields."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=GAP_COLUMNS)
        writer.writeheader()
        for gap in result.query_gaps:
            row = gap.model_dump()
            for field in ("platforms_collected", "competitors_mentioned", "frequently_cited_domains", "missing_platforms"):
                row[field] = json.dumps(row[field])
            writer.writerow(row)


def generate_report(output_dir: Path = OUTPUT_DIR, *, scope: AnalysisScope = "primary") -> AnalysisResult:
    """Validate production datasets and write all three visibility-analysis exports."""
    results = validate_all_datasets()
    if not all(item.is_valid for item in results.values()):
        messages = "; ".join(str(issue) for item in results.values() for issue in item.errors)
        raise ValueError(f"Cannot generate report from invalid datasets: {messages}")
    result = calculate_visibility(results["queries"].records, results["observations"].records, scope=scope)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / f"visibility_report_{scope}.md").write_text(render_markdown_report(result, query_count=len(results["queries"].records), evidence_count=len(results["evidence"].records)), encoding="utf-8")
    (output_dir / f"visibility_metrics_{scope}.json").write_text(json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True), encoding="utf-8")
    _write_gap_csv(output_dir / f"query_gap_analysis_{scope}.csv", result)
    return result


def generate_visibility_report(output_path: Path) -> None:
    """Compatibility wrapper for the foundation interface; writes a Markdown report at a path."""
    result = generate_report(output_path.parent, scope="primary")
    default_path = output_path.parent / "visibility_report_primary.md"
    if default_path != output_path:
        output_path.write_text(default_path.read_text(encoding="utf-8"), encoding="utf-8")
    return None


def main() -> int:
    """Generate exports from validated production data and print their location."""
    parser = argparse.ArgumentParser(description="Generate scoped visibility exports.")
    parser.add_argument("--scope", choices=ANALYSIS_SCOPES, default="primary")
    args = parser.parse_args()
    try:
        result = generate_report(scope=args.scope)
    except ValueError as exc:
        print(exc)
        return 1
    print(f"Generated {result.scope}-scope visibility report exports in {OUTPUT_DIR}")
    if result.summary.insufficient_data:
        print("No visibility conclusions are available yet; the report records insufficient observation data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
