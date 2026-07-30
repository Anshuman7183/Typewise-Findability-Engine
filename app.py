"""Read-only Streamlit dashboard backed by canonical final-report artifacts."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"
ANALYSIS_PATH = OUTPUT_DIR / "final_analysis.json"


@st.cache_data
def load_analysis() -> dict:
    """Load the deterministic reporting artifact without recalculating or writing data."""
    return json.loads(ANALYSIS_PATH.read_text(encoding="utf-8"))


def frame(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows) if rows else pd.DataFrame()


def percent(value: float) -> str:
    return f"{value:.1%}"


def filter_observations(rows: list[dict], scope: str) -> pd.DataFrame:
    """Apply dashboard filters to canonical observation rows only."""
    data = frame(rows)
    if data.empty:
        return data
    platforms = st.multiselect("Platforms", sorted(data["platform"].unique()), default=sorted(data["platform"].unique()), key=f"platform_filter_{scope}")
    data = data[data["platform"].isin(platforms)]
    query_options = sorted(data["query_id"].unique())
    selected_queries = st.multiselect("Queries", query_options, default=query_options, key=f"query_filter_{scope}")
    classifications = sorted(data["response_classification"].unique())
    selected_classes = st.multiselect("Response classification", classifications, default=classifications, key=f"class_filter_{scope}")
    vendor_options = sorted({vendor for vendors in data["vendor_order"] for vendor in vendors})
    selected_vendor = st.selectbox("Vendor appearing in reviewed order", ["All vendors", *vendor_options], key=f"vendor_filter_{scope}")
    filtered = data[data["query_id"].isin(selected_queries) & data["response_classification"].isin(selected_classes)]
    if selected_vendor != "All vendors":
        filtered = filtered[filtered["vendor_order"].apply(lambda values: selected_vendor in values)]
    return filtered

def main() -> None:
    st.set_page_config(page_title="Typewise Findability Engine", layout="wide")
    st.title("Typewise Findability Engine")
    st.caption("Read-only dashboard of the frozen Q001â€“Q020 collection. Metrics are deterministic calculations from retained, validated observationsâ€”not market share or causal proof.")
    if not ANALYSIS_PATH.exists():
        st.error("Final reporting artifacts are missing. Run `python -m src.final_reporting` before starting the dashboard.")
        return
    try:
        analysis = load_analysis()
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        st.error(f"Could not load final analysis: {exc}")
        return

    dataset = analysis["dataset"]
    scopes = analysis["scopes"]
    tabs = st.tabs(["Executive summary", "Visibility analysis", "Query-gap analysis", "Competitor analysis", "Opportunity backlog", "Evidence view", "Data quality"])

    with tabs[0]:
        primary = scopes["primary"]["summary"]
        extended = scopes["extended"]["summary"]
        all_scope = scopes["all"]["summary"]
        cards = st.columns(6)
        cards[0].metric("Queries", dataset["queries"])
        cards[1].metric("Primary observations", dataset["primary_observations"])
        cards[2].metric("Extended observations", dataset["extended_observations"])
        cards[3].metric("Total observations", dataset["total_observations"])
        cards[4].metric("Data-backed opportunities", len(analysis["opportunities"]))
        cards[5].metric("Review coverage", "Complete" if dataset["review_complete"] else "Incomplete")
        st.subheader("Typewise visibility by scope")
        st.dataframe(pd.DataFrame([
            {"scope": scope, "mention rate": percent(item["summary"]["typewise_mention_rate"]), "citation rate": percent(item["summary"]["typewise_citation_rate"]), "most visible competitor": item["most_visible_competitor"] or "None observed"}
            for scope, item in scopes.items()
        ]), hide_index=True, use_container_width=True)
        st.info("Observed fact: collection and review are complete. Interpretive limitation: the retained answers are time- and session-specific snapshots.")

    with tabs[1]:
        scope = st.selectbox("Analysis scope", ["primary", "extended", "all"], format_func=str.title, key="visibility_scope")
        scoped = scopes[scope]
        summary = scoped["summary"]
        cards = st.columns(5)
        cards[0].metric("Observations", summary["total_observations"])
        cards[1].metric("Mention rate", percent(summary["typewise_mention_rate"]))
        cards[2].metric("Citation rate", percent(summary["typewise_citation_rate"]))
        cards[3].metric("Typewise first positions", summary["typewise_first_position_count"])
        cards[4].metric("Typewise average position", f"{summary['typewise_average_position']:.2f}" if summary["typewise_average_position"] is not None else "Not mentioned")
        filtered_observations = filter_observations(scoped["observations"], scope)
        query_rows = frame(scoped["query_results"])
        if not filtered_observations.empty:
            query_rows = query_rows[query_rows["query_id"].isin(filtered_observations["query_id"].unique())]
        st.caption("Filtered retained observations")
        st.dataframe(filtered_observations, hide_index=True, use_container_width=True)
        st.caption("Query-level visibility and reviewed first-appearance context")
        st.dataframe(query_rows, hide_index=True, use_container_width=True)
        st.caption("Platform comparison")
        st.dataframe(frame(scoped["platform_visibility"]), hide_index=True, use_container_width=True)

    with tabs[2]:
        scope = st.selectbox("Gap scope", ["primary", "extended", "all"], format_func=str.title, key="gap_scope")
        rows = frame(scopes[scope]["query_results"])
        gaps = rows[~rows["typewise_mentioned"]].copy()
        gaps.insert(4, "Typewise status", "Absent (observed)")
        st.caption("Absence is an observed result, not missing data. Evidence matches are research preparation, not proof of an expected platform mention.")
        st.dataframe(gaps, hide_index=True, use_container_width=True)

    with tabs[3]:
        scope = st.selectbox("Competitor scope", ["primary", "extended", "all"], format_func=str.title, key="competitor_scope")
        competitors = frame(scopes[scope]["competitors"])
        st.dataframe(competitors, hide_index=True, use_container_width=True)
        if not competitors.empty:
            st.bar_chart(competitors.set_index("vendor")["mention_count"])
        st.caption("Frequency is per observation, aliases are canonicalized before analysis, and integration-only mentions remain excluded by the reviewed extraction protocol.")

    with tabs[4]:
        backlog = frame(analysis["opportunities"])
        st.dataframe(backlog, hide_index=True, use_container_width=True)
        st.caption("Evidence-backed recommendation: use the ranked backlog for experiments. Limitation: its scoring model is prioritization, not a prediction or guarantee.")

    with tabs[5]:
        evidence = frame(analysis["evidence"])
        st.dataframe(evidence, hide_index=True, use_container_width=True)
        st.caption("These are the 10 verified Typewise evidence records and deterministic query matches. A match does not prove a platform should have mentioned Typewise.")

    with tabs[6]:
        quality = analysis["quality"]
        cards = st.columns(4)
        cards[0].metric("Validation errors", quality["validation_errors"])
        cards[1].metric("Warnings", quality["quality_warning_count"])
        cards[2].metric("Generic guidance", quality["generic_guidance_observations"])
        cards[3].metric("Approved reviews", quality["reviewed_queries_approved"])
        st.write("Warning categories", quality["warning_categories"])
        st.write("URL completeness", quality["url_completeness"])
        st.write("Metadata completeness", quality["metadata_completeness"])
        st.dataframe(frame(analysis["quality_findings"]), hide_index=True, use_container_width=True)
        st.subheader("Methodological limitations")
        for limitation in quality["methodological_limitations"]:
            st.write(f"- {limitation}")


if __name__ == "__main__":
    main()
