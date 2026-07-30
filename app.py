"""Streamlit data-readiness shell for the foundation milestone."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.validate_data import DATA_DIR, validate_all_datasets
from src.collection_status import build_collection_status
from src.calculate_visibility import calculate_visibility
from src.match_evidence import preview_evidence_matches
from src.score_opportunities import generate_opportunity_backlog
from src.next_collection_task import next_task
from src.audit_observations import audit_observations
from src.platforms import platforms_for_scope


def load_frame(path: Path) -> pd.DataFrame | None:
    """Load a display-only CSV frame while allowing the app to fail gracefully."""
    try:
        return pd.read_csv(path)
    except (OSError, UnicodeDecodeError, pd.errors.ParserError) as exc:
        st.error(f"Could not load {path.name}: {exc}")
        return None


def main() -> None:
    """Render the intentionally narrow data-readiness application shell."""
    st.set_page_config(page_title="Typewise Findability Engine", layout="wide")
    st.title("Typewise Findability Engine")
    st.info("Independent candidate-built project. The query scores are candidate-created prioritisation inputs, not observed market results.")

    results = validate_all_datasets()
    query_result = results["queries"]
    observation_result = results["observations"]
    evidence_result = results["evidence"]
    all_valid = all(result.is_valid for result in results.values())

    status = build_collection_status()
    cards = st.columns(6)
    cards[0].metric("Buyer queries", query_result.row_count)
    cards[1].metric("Overall captured", status["total_observations"])
    cards[2].metric("Typewise evidence items", evidence_result.row_count)
    cards[3].metric("Primary progress", f"{status['primary_collected']}/{status['primary_expected']}")
    cards[4].metric("Primary completion", f"{status['primary_completion_percentage']}%")
    cards[5].metric("Extended progress", f"{status['extended_collected']}/{status['extended_expected']}")

    if not all_valid:
        st.error("One or more datasets need correction before analysis can begin.")
        for result in results.values():
            for issue in result.errors:
                st.code(str(issue))

    st.subheader("Buyer query library")
    queries = load_frame(DATA_DIR / "queries.csv")
    if queries is not None:
        st.dataframe(queries, use_container_width=True, hide_index=True)

    st.subheader("Verified Typewise evidence")
    evidence = load_frame(DATA_DIR / "typewise_evidence.csv")
    if evidence is not None:
        if evidence.empty:
            st.warning("No verified Typewise evidence has been added yet.")
        else:
            st.dataframe(evidence, use_container_width=True, hide_index=True)

    st.subheader("Research readiness")
    if observation_result.row_count == 0:
        st.warning("No discovery observations have been collected. Visibility metrics will appear after real, timestamped observations are added.")
    st.caption(
        f"Primary: {status['primary_collected']} collected, {status['primary_remaining']} remaining. "
        f"Extended: {status['extended_collected']} collected, {status['extended_remaining']} remaining."
    )
    st.caption(f"Progress by platform: {status['observations_by_platform'] or 'none yet'}")
    st.caption("The PRD completion gate remains at least 60 valid primary-platform observations; extended captures are supplementary.")

    st.subheader("Analysis Preview")
    scope_label = st.selectbox("Display scope", ("Primary", "Extended", "All"), index=0)
    scope = scope_label.casefold()
    scoped_platforms = platforms_for_scope(scope)
    scoped_observations = [item for item in observation_result.records if item.platform in scoped_platforms]
    if not scoped_observations or not observation_result.is_valid:
        st.info(f"No {scope}-scope visibility conclusions are available yet.")
    elif query_result.is_valid:
        analysis = calculate_visibility(query_result.records, observation_result.records, scope=scope)
        metrics = st.columns(4)
        metrics[0].metric("Observations", analysis.summary.total_observations)
        metrics[1].metric("Typewise mention rate", f"{analysis.summary.typewise_mention_rate:.1%}")
        metrics[2].metric("Typewise citation rate", f"{analysis.summary.typewise_citation_rate:.1%}")
        metrics[3].metric("Most visible competitor", analysis.most_visible_competitor or "None")
        st.caption(f"Analysis scope: {analysis.scope} ({', '.join(analysis.included_platforms)})")
        st.caption("Visibility by platform")
        st.dataframe(pd.DataFrame([item.model_dump() for item in analysis.visibility_by_platform]), hide_index=True, use_container_width=True)
        st.caption("Visibility by category")
        st.dataframe(pd.DataFrame([item.model_dump() for item in analysis.visibility_by_category]), hide_index=True, use_container_width=True)

    st.subheader("Evidence Matching and Opportunity Readiness")
    if query_result.is_valid and evidence_result.is_valid:
        preview = preview_evidence_matches(query_result.records, evidence_result.records)
        preview_rows = [{"query_id": query_id, "evidence_id": match.evidence_id, "title": match.evidence_title, "match_score": match.match_score, "reason": match.match_reason} for query_id, matches in preview.items() for match in matches]
        if preview_rows:
            st.caption("Research-preparation evidence matches; these are not visibility opportunities.")
            st.dataframe(pd.DataFrame(preview_rows), hide_index=True, use_container_width=True)
        if not scoped_observations:
            st.info(f"Evidence matching is ready, but data-backed opportunities require real {scope}-scope observations.")
        elif observation_result.is_valid:
            analysis = calculate_visibility(query_result.records, observation_result.records, scope=scope)
            backlog = generate_opportunity_backlog(query_result.records, observation_result.records, evidence_result.records, analysis, scope=scope)
            if backlog:
                st.dataframe(pd.DataFrame([item.model_dump() for item in backlog]), hide_index=True, use_container_width=True)
            else:
                st.info("No data-backed opportunities meet the current eligibility rules.")

    st.subheader("Collection and Data Quality")
    findings = audit_observations()
    warnings = [item for item in findings if item["severity"] == "warning"]
    errors = [item for item in findings if item["severity"] == "error"]
    st.caption(f"Validation errors: {len(errors)} | Quality warnings: {len(warnings)}")
    task = next_task()
    if task:
        st.info(f"Next task: {task['query_id']} on {task['platform']} — {task['expected_filename']}")
    if findings:
        st.dataframe(pd.DataFrame(findings), hide_index=True, use_container_width=True)


if __name__ == "__main__":
    main()
