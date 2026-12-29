"""Read-only Streamlit presentation for the frozen Typewise research snapshot."""

from __future__ import annotations

import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
ANALYSIS_PATH = ROOT / "outputs" / "final_analysis.json"
SCOPE_ORDER = ("primary", "extended", "all")
SCOPE_LABELS = {"primary": "Primary", "extended": "Extended", "all": "All"}
PLATFORM_LABELS = {
    "google": "Google",
    "chatgpt": "ChatGPT",
    "gemini": "Gemini",
    "perplexity": "Perplexity",
    "claude": "Claude",
    "copilot": "Microsoft Copilot",
}
PLATFORM_ORDER = tuple(PLATFORM_LABELS)
SECTIONS = (
    "Overview",
    "Visibility",
    "Query gaps",
    "Competitors",
    "Opportunities",
    "Evidence",
    "Data quality",
)
SCOPED_SECTIONS = {"Visibility", "Query gaps", "Competitors"}
SNAPSHOT_DIVIDER = chr(0x00B7)
ORDER_DIVIDER = chr(0x2192)
DISPLAY_LABELS = {
    "analysis_readiness": "Analysis readiness",
    "best_typewise_position": "Best position",
    "category": "Category",
    "citation_domains": "Citation domains",
    "competitors_mentioned": "Competitors mentioned",
    "leading_competitor": "Leading competitor",
    "observation_id": "Observation ID",
    "opportunity_id": "Opportunity ID",
    "platform": "Platform",
    "platforms_with_typewise": "Platforms with Typewise",
    "query_id": "Query ID",
    "query_text": "Buyer query",
    "response_classification": "Response type",
    "scope": "Scope",
    "typewise_cited": "Typewise cited",
    "typewise_mentioned": "Typewise mentioned",
    "typewise_position": "Typewise position",
    "vendor_order": "Vendor order",
}
DOWNLOAD_ARTIFACTS = (
    ("Executive report", "final_executive_report.md", "text/markdown"),
    ("Query results", "final_query_results.csv", "text/csv"),
    ("Typewise gaps", "final_typewise_gaps.csv", "text/csv"),
    ("Opportunities", "final_opportunities.csv", "text/csv"),
    ("Analysis JSON", "final_analysis.json", "application/json"),
)


@st.cache_data
def load_analysis() -> dict:
    """Load the canonical reporting artifact without recalculating or writing data."""
    return json.loads(ANALYSIS_PATH.read_text(encoding="utf-8"))


def frame(rows: list[dict]) -> pd.DataFrame:
    """Create a display frame from canonical rows only."""
    return pd.DataFrame(rows) if rows else pd.DataFrame()


def percent(value: float) -> str:
    """Format a canonical numeric rate for display."""
    return f"{value:.2%}"


def inject_styles() -> None:
    """Apply a compact dark presentation with a restrained red accent."""
    st.markdown(
        """
        <style>
        .stApp { background: #0e1117; color: #e8edf3; }
        .block-container { max-width: 1240px; padding-top: 1.75rem; padding-bottom: 2rem; }
        [data-testid="stSidebar"] { background: #11161e; border-right: 1px solid #2a333e; }
        [data-testid="stSidebar"] > div:first-child { padding-top: 1.35rem; }
        h1, h2, h3 { letter-spacing: -0.02em; }
        h1 { margin-bottom: 0.25rem; }
        [data-testid="stMetric"] {
            background: #151b23;
            border: 1px solid #303945;
            border-top: 2px solid #cf4a4a;
            border-radius: 8px;
            padding: 0.8rem 0.95rem;
        }
        [data-testid="stMetricLabel"] { color: #aeb9c5; font-size: 0.82rem; }
        [data-testid="stMetricValue"] { color: #f5f7fa; font-size: 1.55rem; }
        [data-testid="stDataFrame"] { border: 1px solid #303945; border-radius: 8px; overflow: hidden; }
        .supporting-line { color: #aeb9c5; font-size: 1rem; margin: 0.05rem 0; }
        .limitation-line { color: #8793a1; font-size: 0.86rem; margin: 0.45rem 0 1.35rem; }
        .method-note { color: #b9c2cb; background: #151b23; border: 1px solid #303945; border-left: 3px solid #cf4a4a; border-radius: 6px; padding: 0.65rem 0.8rem; font-size: 0.9rem; margin: 0.7rem 0 1.2rem; }
        .section-label { color: #cf4a4a; font-size: 0.76rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 0.1rem; }
        .sidebar-note { color: #8793a1; font-size: 0.8rem; line-height: 1.4; }
        .snapshot-meta { color: #8793a1; font-size: 0.78rem; margin: 0.35rem 0 0.8rem; }
        .coverage-strip { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0.55rem; margin: 0.25rem 0 0.95rem; }
        .coverage-item { background: #121820; border: 1px solid #2a333e; border-radius: 7px; padding: 0.55rem 0.65rem; }
        .coverage-item span { color: #8793a1; display: block; font-size: 0.72rem; margin-bottom: 0.12rem; }
        .coverage-item strong { color: #dce3eb; font-size: 0.95rem; font-weight: 600; }
        .footer { color: #7f8a98; border-top: 1px solid #2a333e; font-size: 0.78rem; margin-top: 1.7rem; padding-top: 0.8rem; }
        .st-key-section_navigation [role="radiogroup"] { flex-wrap: wrap; gap: 0.25rem; max-width: 100%; }
        .st-key-section_navigation button { white-space: nowrap; }
        @media (max-width: 980px) { .coverage-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
        @media (max-width: 760px) {
          .block-container { padding: 1.2rem 0.85rem 2rem; }
          [data-testid="stMetric"] { padding: 0.65rem 0.7rem; }
          [data-testid="stMetricValue"] { font-size: 1.3rem; }
          .coverage-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def sidebar_filters(scopes: dict, section: str) -> tuple[str, pd.DataFrame]:
    """Show only filters used by the active canonical analysis view."""
    with st.sidebar:
        st.markdown("### Explore")
        scope = st.selectbox("Scope", SCOPE_ORDER, format_func=lambda value: SCOPE_LABELS[value], key="global_scope")
        scoped = scopes[scope]
        rows = frame(scoped["observations"])
        if section != "Visibility":
            st.markdown("<p class='sidebar-note'>The selected scope controls this view.</p>", unsafe_allow_html=True)
            return scope, rows
        platforms = sorted(rows["platform"].unique())
        selected_platforms = st.multiselect("Platforms", platforms, format_func=lambda value: PLATFORM_LABELS[value], placeholder="All platforms")
        working = rows[rows["platform"].isin(selected_platforms or platforms)]
        query_ids = sorted(working["query_id"].unique())
        selected_queries = st.multiselect("Queries", query_ids, placeholder="All queries")
        selected_query_text(selected_queries, query_lookup(scoped))
        classifications = sorted(working["response_classification"].unique())
        selected_classifications = st.multiselect("Response type", classifications, placeholder="All response types")
        vendors = sorted({vendor for order in working["vendor_order"] for vendor in order})
        selected_vendor = st.selectbox("Vendor in reviewed order", ["All vendors", *vendors])
        filtered = working[
            working["query_id"].isin(selected_queries or query_ids)
            & working["response_classification"].isin(selected_classifications or classifications)
        ]
        if selected_vendor != "All vendors":
            filtered = filtered[filtered["vendor_order"].apply(lambda order: selected_vendor in order)]
        st.markdown("<p class='sidebar-note'>Leave a multi-select empty to include all values.</p>", unsafe_allow_html=True)
    return scope, filtered

def hide_sidebar() -> None:
    """Remove the unused sidebar from sections that do not expose filters."""
    st.markdown(
        "<style>[data-testid='stSidebar'], [data-testid='stSidebarCollapsedControl'] { display: none !important; }</style>",
        unsafe_allow_html=True,
    )


def download_results() -> None:
    """Expose existing final artifacts without regenerating or mutating them."""
    st.subheader("Download results")
    columns = st.columns(3)
    for index, (label, filename, mime) in enumerate(DOWNLOAD_ARTIFACTS):
        artifact = ROOT / "outputs" / filename
        if artifact.exists():
            columns[index % len(columns)].download_button(
                label,
                data=artifact.read_bytes(),
                file_name=filename,
                mime=mime,
                key=f"download_{filename}",
                width="stretch",
            )


def human_label(name: str) -> str:
    """Translate internal schema names for display without changing their source keys."""
    return DISPLAY_LABELS.get(name, name.replace("_", " ").title())


def compact_list(value: object, limit: int = 4) -> str:
    """Keep long canonical lists readable in narrow tables while retaining full details below."""
    if not isinstance(value, list):
        return "" if value is None else str(value)
    if len(value) <= limit:
        return ", ".join(str(item) for item in value)
    return f"{', '.join(str(item) for item in value[:limit])} + {len(value) - limit} more"


def readable_value(value: object) -> str:
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, list):
        return compact_list(value)
    if value is None:
        return "Not mentioned"
    return str(value)


def display_table(rows: pd.DataFrame, columns: list[str], column_config: dict | None = None) -> None:
    """Render selected canonical fields with readable labels and no index column."""
    table = rows.reindex(columns=columns).copy()
    for column in table.columns:
        if column in {"vendor_order", "competitors_mentioned", "citation_domains", "platforms_with_typewise"}:
            table[column] = table[column].apply(compact_list)
        elif column in {"typewise_mentioned", "typewise_cited"}:
            table[column] = table[column].map({True: "Yes", False: "No"})
        elif column in {"typewise_position", "best_typewise_position"}:
            table[column] = table[column].apply(lambda value: "Not mentioned" if pd.isna(value) else str(int(value)) if isinstance(value, float) and value.is_integer() else str(value))
    table = table.rename(columns={column: human_label(column) for column in table.columns})
    st.dataframe(table, hide_index=True, width="stretch", column_config=column_config)


def query_lookup(scoped: dict) -> dict[str, dict]:
    """Read exact query text from the canonical query-level analysis."""
    return {row["query_id"]: row for row in scoped["query_results"]}


def selected_query_text(selected_ids: list[str], queries: dict[str, dict]) -> None:
    """Render exact selected buyer queries as compact, separate native elements."""
    selected = [query_id for query_id in sorted(selected_ids) if query_id in queries]
    if not selected:
        return
    if len(selected) > 5:
        container = st.expander("Selected buyer queries", expanded=False)
    else:
        st.markdown("#### Selected buyer queries")
        container = st.container()
    with container:
        for query_id in selected:
            st.markdown(f"**{query_id}**")
            st.caption(queries[query_id]["query_text"])

def coverage_strip(dataset: dict) -> None:
    """Render secondary coverage with less visual weight than the primary metrics."""
    items = (
        ("Queries", dataset["queries"]),
        ("Primary observations", dataset["primary_observations"]),
        ("Extended observations", dataset["extended_observations"]),
        ("Total observations", dataset["total_observations"]),
        ("Review coverage", "Complete" if dataset["review_complete"] else "Incomplete"),
    )
    content = "".join(
        f"<div class='coverage-item'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in items
    )
    st.markdown(f"<div class='coverage-strip'>{content}</div>", unsafe_allow_html=True)


def platform_visibility_chart(scopes: dict) -> None:
    """Chart canonical platform rates without introducing UI-side calculations."""
    rows = frame(scopes["all"]["platform_visibility"])[
        ["segment", "typewise_mention_rate", "typewise_citation_rate"]
    ].rename(
        columns={
            "segment": "Platform",
            "typewise_mention_rate": "Mention rate",
            "typewise_citation_rate": "Citation rate",
        }
    )
    rows["Platform"] = rows["Platform"].map(PLATFORM_LABELS)
    chart_rows = rows.melt(
        id_vars="Platform",
        value_vars=["Mention rate", "Citation rate"],
        var_name="Metric",
        value_name="Rate",
    )
    chart = (
        alt.Chart(chart_rows)
        .mark_bar()
        .encode(
            x=alt.X("Rate:Q", axis=alt.Axis(format=".0%", title=None), scale=alt.Scale(domain=[0, 1])),
            y=alt.Y(
                "Platform:N",
                sort=[PLATFORM_LABELS[platform] for platform in PLATFORM_ORDER],
                title=None,
            ),
            yOffset=alt.YOffset("Metric:N"),
            color=alt.Color(
                "Metric:N",
                scale=alt.Scale(
                    domain=["Mention rate", "Citation rate"],
                    range=["#cf4a4a", "#9aa7b5"],
                ),
                legend=alt.Legend(title=None, orient="bottom"),
            ),
            tooltip=[
                alt.Tooltip("Platform:N"),
                alt.Tooltip("Metric:N"),
                alt.Tooltip("Rate:Q", format=".2%"),
            ],
        )
        .properties(height=290)
    )
    st.altair_chart(chart, width="stretch")


def competitor_frequency_chart(competitors: pd.DataFrame, limit: int, height: int) -> None:
    """Show a bounded canonical competitor ranking without resorting it in the UI."""
    rows = competitors.head(limit)[["vendor", "mention_count"]].rename(
        columns={"vendor": "Vendor", "mention_count": "Mentions"}
    )
    if rows.empty:
        st.caption("No competitor frequency data is available.")
        return
    chart = (
        alt.Chart(rows)
        .mark_bar(color="#cf4a4a")
        .encode(
            x=alt.X("Mentions:Q", axis=alt.Axis(title=None, tickMinStep=1)),
            y=alt.Y("Vendor:N", sort=rows["Vendor"].tolist(), title=None),
            tooltip=[alt.Tooltip("Vendor:N"), alt.Tooltip("Mentions:Q", format=",")],
        )
        .properties(height=height)
    )
    st.altair_chart(chart, width="stretch")


def overview(scopes: dict, dataset: dict, opportunities: list[dict]) -> None:
    """Render the 30-second summary strictly from canonical fields."""
    primary = scopes["primary"]["summary"]
    all_scope = scopes["all"]["summary"]
    absent_queries = [row for row in scopes["primary"]["query_results"] if not row["typewise_mentioned"]]

    st.markdown("<p class='section-label'>Frozen research snapshot</p>", unsafe_allow_html=True)
    cards = st.columns(4)
    cards[0].metric("Primary mention rate", percent(primary["typewise_mention_rate"]))
    cards[1].metric("Primary citation rate", percent(primary["typewise_citation_rate"]))
    cards[2].metric("Queries with no primary mention", len(absent_queries))
    cards[3].metric("Ranked opportunities", len(opportunities))

    st.markdown("<p class='section-label'>Dataset coverage</p>", unsafe_allow_html=True)
    coverage_strip(dataset)
    st.markdown(
        f"<p class='snapshot-meta'>Snapshot metadata: frozen collection {SNAPSHOT_DIVIDER} reviewed orders complete.</p>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p class='method-note'>Collection is complete. These results reflect responses captured during the research period and may change over time.</p>",
        unsafe_allow_html=True,
    )

    st.subheader("What stands out")
    st.markdown(
        "\n".join(
            [
                f"- Typewise appeared in **{primary['typewise_mention_count']} of {primary['total_observations']}** primary observations.",
                f"- Typewise was cited in **{primary['typewise_citation_count']} of {primary['total_observations']}** primary observations.",
                f"- Typewise was absent across all primary platforms for **{len(absent_queries)} queries**.",
                f"- **{scopes['primary']['most_visible_competitor']}** led the primary scope.",
            ]
        )
    )

    st.subheader("Scope comparison")
    scope_rows = [
        {
            "Scope": SCOPE_LABELS[scope],
            "Typewise mention rate": percent(scopes[scope]["summary"]["typewise_mention_rate"]),
            "Typewise citation rate": percent(scopes[scope]["summary"]["typewise_citation_rate"]),
            "Leading competitor": scopes[scope]["most_visible_competitor"] or "None observed",
        }
        for scope in SCOPE_ORDER
    ]
    st.dataframe(pd.DataFrame(scope_rows), hide_index=True, width="stretch")

    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Typewise visibility by platform")
        platform_visibility_chart(scopes)
    with right:
        st.subheader("Top competitor frequency")
        competitor_frequency_chart(frame(scopes["all"]["competitors"]), limit=8, height=290)

    st.caption(
        f"All-platform reference: Typewise mention rate {percent(all_scope['typewise_mention_rate'])}; "
        f"citation rate {percent(all_scope['typewise_citation_rate'])}."
    )
    download_results()


def observation_details(observations: pd.DataFrame, queries: dict[str, dict]) -> None:
    """Provide a structured full-row panel using retained canonical fields only."""
    if observations.empty:
        return
    choices = observations["observation_id"].tolist()
    selected_id = st.selectbox(
        "Select an observation for full details",
        choices,
        format_func=lambda value: f"{value} - {observations.loc[observations['observation_id'] == value, 'query_id'].iloc[0]} / {PLATFORM_LABELS[observations.loc[observations['observation_id'] == value, 'platform'].iloc[0]]}",
    )
    row = observations.loc[observations["observation_id"] == selected_id].iloc[0].to_dict()
    query = queries.get(row["query_id"], {})
    position = row.get("typewise_position")
    position_value = "Not mentioned" if position is None or pd.isna(position) else str(int(position)) if isinstance(position, float) and position.is_integer() else str(position)
    vendor_order = row.get("vendor_order") or []
    competitors = query.get("competitors_mentioned") or []

    with st.container(border=True):
        st.markdown("#### Observation details")
        st.caption(f"{row['observation_id']} {SNAPSHOT_DIVIDER} {row['query_id']} {SNAPSHOT_DIVIDER} {PLATFORM_LABELS[row['platform']]}")
        st.markdown("**Buyer query**")
        st.write(query.get("query_text", "Not retained in canonical final analysis"))
        columns = st.columns(3)
        summary = (
            ("Platform", PLATFORM_LABELS[row["platform"]]),
            ("Scope", SCOPE_LABELS.get(row["scope"], str(row["scope"]).title())),
            ("Response type", str(row["response_classification"]).capitalize()),
            ("Typewise mentioned", "Yes" if row["typewise_mentioned"] else "No"),
            ("Typewise cited", "Yes" if row["typewise_cited"] else "No"),
            ("Typewise position", position_value),
        )
        for index, (label, value) in enumerate(summary):
            with columns[index % len(columns)]:
                st.markdown(f"**{label}**")
                st.write(value)
        st.markdown("**Vendor order**")
        st.write(f" {ORDER_DIVIDER} ".join(vendor_order) if vendor_order else "No substantive vendors were identified in this response.")
        st.markdown("**Competitors mentioned**")
        st.write(", ".join(competitors) if competitors else "No competitors were identified.")
        st.caption("Citation domains, capture metadata, and observation-level quality warnings are available in the retained research files but are not included in the canonical dashboard artifact.")

def visibility(scopes: dict, scope: str, filtered_observations: pd.DataFrame) -> None:
    """Render scope metrics and filtered canonical observations with query context."""
    scoped = scopes[scope]
    summary = scoped["summary"]
    cards = st.columns(5)
    cards[0].metric("Observations", summary["total_observations"])
    cards[1].metric("Mention rate", percent(summary["typewise_mention_rate"]))
    cards[2].metric("Citation rate", percent(summary["typewise_citation_rate"]))
    cards[3].metric("Typewise first positions", summary["typewise_first_position_count"])
    average_position = summary["typewise_average_position"]
    cards[4].metric("Average position", f"{average_position:.2f}" if average_position is not None else "Not mentioned")

    queries = query_lookup(scoped)
    observations = filtered_observations.copy()
    observations.insert(1, "query_text", observations["query_id"].map(lambda value: queries[value]["query_text"]))
    query_rows = frame(scoped["query_results"])
    query_rows = query_rows[query_rows["query_id"].isin(observations["query_id"].unique())] if not observations.empty else query_rows.iloc[0:0]
    observation_columns = ["query_id", "query_text", "platform", "scope", "response_classification", "typewise_mentioned", "typewise_cited", "typewise_position", "vendor_order"]
    table_config = {
        "Query ID": st.column_config.TextColumn(width="small"),
        "Buyer query": st.column_config.TextColumn(width="large"),
        "Platform": st.column_config.TextColumn(width="medium"),
        "Scope": st.column_config.TextColumn(width="small"),
        "Response type": st.column_config.TextColumn(width="medium"),
        "Typewise mentioned": st.column_config.TextColumn(width="small"),
        "Typewise cited": st.column_config.TextColumn(width="small"),
        "Typewise position": st.column_config.TextColumn(width="small"),
        "Vendor order": st.column_config.TextColumn(width="large"),
    }
    st.subheader("Filtered observations")
    display_table(observations, observation_columns, table_config)
    observation_details(observations, queries)
    st.subheader("Query-level visibility")
    display_table(query_rows, ["query_id", "query_text", "typewise_mentioned", "typewise_cited", "best_typewise_position", "leading_competitor", "opportunity_id"], {
        "Query ID": st.column_config.TextColumn(width="small"),
        "Buyer query": st.column_config.TextColumn(width="large"),
        "Leading competitor": st.column_config.TextColumn(width="medium"),
    })
    st.subheader("Platform comparison")
    display_table(frame(scoped["platform_visibility"]), list(frame(scoped["platform_visibility"]).columns))

def query_gaps(scopes: dict, scope: str) -> None:
    """Show canonical query absences without treating them as missing data."""
    rows = frame(scopes[scope]["query_results"])
    gaps = rows[~rows["typewise_mentioned"]].copy()
    gaps.insert(4, "Typewise status", "Absent (observed)")
    st.caption("Absence is an observed result, not missing data. Evidence matches are research preparation, not proof of an expected platform mention.")
    display_table(gaps, list(gaps.columns))


def competitors(scopes: dict, scope: str) -> None:
    """Show canonical competitor ranking and frequency."""
    rows = frame(scopes[scope]["competitors"])
    display_table(rows, list(rows.columns))
    competitor_frequency_chart(rows, limit=12, height=330)
    st.caption("Frequency is per observation. Reviewed extraction excludes integration-only and non-substantive mentions.")


def opportunities(analysis: dict) -> None:
    rows = frame(analysis["opportunities"])
    display_table(rows, list(rows.columns))
    st.caption("The score is a deterministic, evidence-backed prioritization model, not a prediction or causal guarantee.")


def evidence(analysis: dict) -> None:
    rows = frame(analysis["evidence"])
    display_table(rows, list(rows.columns))
    st.caption("A verified evidence match supports a research direction; it does not prove a platform should mention Typewise.")


def data_quality(analysis: dict) -> None:
    quality = analysis["quality"]
    cards = st.columns(4)
    cards[0].metric("Validation errors", quality["validation_errors"])
    cards[1].metric("Warnings", quality["quality_warning_count"])
    cards[2].metric("Generic guidance", quality["generic_guidance_observations"])
    cards[3].metric("Approved reviews", quality["reviewed_queries_approved"])
    st.subheader("Capture coverage")
    st.write("Warning categories", quality["warning_categories"])
    st.write("URL completeness", quality["url_completeness"])
    st.write("Metadata completeness", quality["metadata_completeness"])
    quality_rows = frame(analysis["quality_findings"])
    display_table(quality_rows, list(quality_rows.columns))
    st.subheader("Methodological limitations")
    for limitation in quality["methodological_limitations"]:
        st.write(f"- {limitation}")


def main() -> None:
    st.set_page_config(page_title="Typewise Findability Engine", page_icon="T", layout="wide", initial_sidebar_state="expanded")
    inject_styles()
    st.title("Typewise Findability Engine")
    st.markdown("<p class='supporting-line'>A cross-platform audit of how Typewise appears in customer-service software discovery.</p>", unsafe_allow_html=True)
    st.markdown("<p class='supporting-line'>Based on 20 buyer queries and 120 observations collected across Google and five AI assistants.</p>", unsafe_allow_html=True)
    st.markdown("<p class='limitation-line'>Results are snapshots of the collection period, not estimates of market share.</p>", unsafe_allow_html=True)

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
    section = st.segmented_control(
        "Dashboard section",
        SECTIONS,
        default="Overview",
        selection_mode="single",
        label_visibility="collapsed",
        key="section_navigation",
        width="stretch",
    )
    if section in SCOPED_SECTIONS:
        scope, filtered_observations = sidebar_filters(scopes, section)
    else:
        hide_sidebar()
        scope, filtered_observations = "primary", frame([])

    if section == "Overview":
        overview(scopes, dataset, analysis["opportunities"])
    elif section == "Visibility":
        visibility(scopes, scope, filtered_observations)
    elif section == "Query gaps":
        query_gaps(scopes, scope)
    elif section == "Competitors":
        competitors(scopes, scope)
    elif section == "Opportunities":
        opportunities(analysis)
    elif section == "Evidence":
        evidence(analysis)
    else:
        data_quality(analysis)

    st.markdown(
        "<div class='footer'>Independent research project by Anshuman Anand Nayak. Not an official Typewise product or publication.</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
