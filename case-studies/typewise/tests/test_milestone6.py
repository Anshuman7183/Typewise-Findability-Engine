import csv
from datetime import date

import pytest

from src.calculate_visibility import calculate_visibility
from src.capture_quality import assess_capture_quality
from src.collection_status import build_collection_status
from src.extract_vendors import extract_vendors
from src.import_observations import import_observations
from src.next_collection_task import next_task
from src.normalize_observation import extract_cited_domains
from src.platforms import ALL_PLATFORMS, EXTENDED_PLATFORMS, PRIMARY_PLATFORMS
from src.q001_audit import Q001_EXPECTED_VENDOR_ORDER, Q002_EXPECTED_VENDOR_ORDER, prepare_q001_batch, prepare_query_batch
from src.schemas import EvidenceRecord, ObservationRecord, QueryRecord
from src.score_opportunities import generate_opportunity_backlog
from src.validate_data import EVIDENCE_COLUMNS, OBSERVATION_COLUMNS, QUERY_COLUMNS


def write_csv(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def seed_data(tmp_path, query_count=1, observations=None):
    queries = [
        {
            "query_id": f"Q{index:03d}",
            "query_text": "Best AI customer service platform" if index == 1 else f"Query {index}",
            "category": "general_discovery",
            "buyer_intent_score": "5",
            "typewise_relevance_score": "4",
            "collected_date": "2026-07-27",
        }
        for index in range(1, query_count + 1)
    ]
    write_csv(tmp_path / "queries.csv", QUERY_COLUMNS, queries)
    write_csv(tmp_path / "observations.csv", OBSERVATION_COLUMNS, observations or [])
    write_csv(tmp_path / "typewise_evidence.csv", EVIDENCE_COLUMNS, [])


def observation_row(observation_id, platform):
    return {
        "observation_id": observation_id,
        "query_id": "Q001",
        "platform": platform,
        "raw_result": "A complete manually captured customer service result.",
        "vendors_mentioned": "[]",
        "vendor_order": "[]",
        "typewise_mentioned": "false",
        "typewise_position": "",
        "typewise_cited": "false",
        "cited_domains": "[]",
        "collected_date": "2026-07-28",
        "notes": "",
    }


def model_observation(observation_id, platform, *, mentioned=False):
    vendors = ["Typewise"] if mentioned else ["Zendesk"]
    return ObservationRecord(
        observation_id=observation_id,
        query_id="Q001",
        platform=platform,
        raw_result="A complete manually captured customer service result.",
        vendors_mentioned=vendors,
        vendor_order=vendors,
        typewise_mentioned=mentioned,
        typewise_position=1 if mentioned else None,
        typewise_cited=False,
        cited_domains=[],
        collected_date=date(2026, 7, 28),
    )


def query_model():
    return QueryRecord(
        query_id="Q001",
        query_text="Best AI customer service platform",
        category="general_discovery",
        buyer_intent_score=5,
        typewise_relevance_score=4,
        collected_date=date(2026, 7, 27),
    )


def seed_q001_captures(raw_dir, query_text="Best AI customer service platform"):
    raw_dir.mkdir()
    for platform in ALL_PLATFORMS:
        rendered = [
            "Sierra customer support platform" if vendor == "Sierra" else vendor
            for vendor in Q001_EXPECTED_VENDOR_ORDER[platform]
        ]
        vendors = ", ".join(rendered)
        if platform == "google":
            body = f"Result 1\nTitle: Customer service platforms\nSnippet: {vendors}\nURL: https://example.org/source"
        else:
            body = f"{vendors}\n\nVisible citations:\n\n1. Title: Customer service platform source\nURL: https://example.org/source"
        (raw_dir / f"Q001_{platform}.txt").write_text(
            "\n".join([
                "Collection date: 2026-07-28",
                f"Platform: {platform}",
                "Query ID: Q001",
                f"Query: {query_text}",
                "Model or mode: Test",
                "Login status: Test",
                "Region: Test",
                "Search or browsing enabled: Yes",
                "Notes: No follow-up was submitted.",
                "---",
                body,
            ]),
            encoding="utf-8",
        )


def test_claude_is_accepted_as_canonical_platform():
    assert model_observation("OBS001", "claude").platform == "claude"


def test_copilot_is_accepted_as_canonical_platform():
    assert model_observation("OBS001", "copilot").platform == "copilot"


@pytest.mark.parametrize("platform", PRIMARY_PLATFORMS)
def test_primary_platforms_still_validate(platform):
    assert model_observation("OBS001", platform).platform == platform


def test_platform_tier_expected_totals_remain_80_40_and_120(tmp_path):
    seed_data(tmp_path, query_count=20)
    status = build_collection_status(tmp_path)
    assert status["primary_expected"] == 80
    assert status["extended_expected"] == 40
    assert status["all_platform_expected"] == 120


def test_next_task_excludes_extended_by_default_and_can_include_it(tmp_path):
    seed_data(
        tmp_path,
        observations=[
            observation_row(f"OBS{index:03d}", platform)
            for index, platform in enumerate(PRIMARY_PLATFORMS, start=1)
        ],
    )
    assert next_task(data_dir=tmp_path) is None
    assert next_task(data_dir=tmp_path, include_extended=True)["platform"] == "claude"


def test_primary_extended_and_all_analysis_scopes_are_isolated():
    observations = [
        model_observation("OBS001", "google"),
        model_observation("OBS002", "claude", mentioned=True),
    ]
    primary = calculate_visibility([query_model()], observations)
    extended = calculate_visibility([query_model()], observations, scope="extended")
    all_scope = calculate_visibility([query_model()], observations, scope="all")
    assert primary.scope == "primary" and primary.summary.total_observations == 1
    assert primary.summary.typewise_mention_count == 0
    assert extended.scope == "extended" and extended.summary.total_observations == 1
    assert extended.summary.typewise_mention_count == 1
    assert all_scope.scope == "all" and all_scope.summary.total_observations == 2
    assert {item.segment for item in all_scope.visibility_by_platform} == {"google", "claude"}


def test_opportunity_generation_defaults_to_primary_observations():
    query = query_model()
    extended_only = [model_observation("OBS001", "claude")]
    evidence = EvidenceRecord(
        evidence_id="E001",
        title="Customer service platform",
        evidence_type="customer_story",
        industry="",
        problem_addressed="Customer service",
        outcome_summary="Outcome",
        source_url="https://www.typewise.app/story",
        relevant_categories=["general_discovery"],
        accessed_date=date(2026, 7, 27),
    )
    analysis = calculate_visibility([query], extended_only)
    assert generate_opportunity_backlog([query], extended_only, [evidence], analysis) == []


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("Gorgias AI Agent supports shops.", "Gorgias"),
        ("Yuma AI handles ecommerce support.", "Yuma AI"),
        ("yuma.ai is a customer service platform.", "Yuma AI"),
        ("Tidio supports small teams.", "Tidio"),
        ("eesel AI overlays a helpdesk.", "eesel AI"),
        ("eesel.ai is a customer support platform.", "eesel AI"),
        ("Decagon is an enterprise support agent.", "Decagon"),
        ("Sierra is an enterprise customer support platform.", "Sierra"),
        ("Creatio automates customer service.", "Creatio"),
        ("Freshdesk with Freddy AI.", "Freshworks"),
        ("Intercom's Fin AI agent.", "Intercom"),
    ],
)
def test_focused_vendor_aliases_are_canonical(text, canonical):
    assert canonical in extract_vendors(text)


@pytest.mark.parametrize(
    "text",
    [
        "The report has a generic fin marker.",
        "We hiked in the Sierra Nevada.",
        "Freddy AI is a fictional character.",
        "URL: https://yuma.ai/navigation",
        "URL: https://eesel.ai/navigation",
        "A creative project is called Decagonal.",
    ],
)
def test_ambiguous_or_partial_aliases_do_not_create_false_positives(text):
    assert extract_vendors(text) == []


def test_unknown_urls_never_become_cited_domains():
    assert extract_cited_domains("Visible citations:\nURL: Unknown") == []


def test_q001_selection_ignores_other_query_files(tmp_path):
    seed_data(tmp_path)
    raw = tmp_path / "raw"
    seed_q001_captures(raw)
    (raw / "Q002_google.txt").write_text("unrelated invalid file", encoding="utf-8")
    prepared = prepare_q001_batch(raw, data_dir=tmp_path)
    assert prepared.audit["safe_to_import"] is True
    assert prepared.audit["selected_file_count"] == 6


def test_q001_dry_run_never_modifies_observations(tmp_path):
    seed_data(tmp_path)
    raw = tmp_path / "raw"
    seed_q001_captures(raw)
    before = (tmp_path / "observations.csv").read_bytes()
    assert import_observations(raw, query_id="Q001", data_dir=tmp_path)[0]
    assert (tmp_path / "observations.csv").read_bytes() == before


def test_q002_selection_ignores_other_queries_and_keeps_dry_run_stable(tmp_path):
    seed_data(tmp_path, query_count=2)
    raw = tmp_path / "raw"; raw.mkdir()
    for platform in ALL_PLATFORMS:
        vendors = [
            "Sierra AI" if vendor == "Sierra" else "Lindy AI" if vendor == "Lindy" else vendor
            for vendor in Q002_EXPECTED_VENDOR_ORDER[platform]
        ]
        body = ", ".join(vendors)
        if platform == "google":
            body = f"Result 1\nTitle: Customer service platforms\nSnippet: {body}\nURL: https://example.org/source"
        else:
            body = f"{body}\n\nVisible citations:\n\n1. Title: Customer service platform source\nURL: https://example.org/source"
        (raw / f"Q002_{platform}.txt").write_text(
            "\n".join([
                "Collection date: 2026-07-28", f"Platform: {platform}", "Query ID: Q002",
                "Query: Query 2", "Model or mode: Test", "Login status: Test", "Region: Test",
                "Search or browsing enabled: Yes", "---", body,
            ]), encoding="utf-8",
        )
    (raw / "Q001_google.txt").write_text("unrelated invalid file", encoding="utf-8")
    prepared = prepare_query_batch(raw, query_id="Q002", data_dir=tmp_path)
    before = (tmp_path / "observations.csv").read_bytes()
    assert prepared.audit["safe_to_import"] is True
    assert prepared.audit["selected_file_count"] == 6
    assert import_observations(raw, query_id="Q002", data_dir=tmp_path)[0]
    assert (tmp_path / "observations.csv").read_bytes() == before


def test_atomic_q001_import_rejects_all_when_one_capture_is_invalid(tmp_path):
    seed_data(tmp_path)
    raw = tmp_path / "raw"
    seed_q001_captures(raw)
    (raw / "Q001_claude.txt").write_text("CAPTCHA: verify you are human", encoding="utf-8")
    before = (tmp_path / "observations.csv").read_bytes()
    assert not import_observations(raw, query_id="Q001", write=True, data_dir=tmp_path)[0]
    assert (tmp_path / "observations.csv").read_bytes() == before


def test_existing_q001_platform_pair_rejects_atomic_batch(tmp_path):
    seed_data(tmp_path, observations=[observation_row("OBS001", "google")])
    raw = tmp_path / "raw"
    seed_q001_captures(raw)
    assert not import_observations(raw, query_id="Q001", data_dir=tmp_path)[0]


def test_cross_platform_audit_detects_inconsistent_query_text(tmp_path):
    seed_data(tmp_path)
    raw = tmp_path / "raw"
    seed_q001_captures(raw)
    path = raw / "Q001_gemini.txt"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "Query: Best AI customer service platform",
            "Query: Different query",
        ),
        encoding="utf-8",
    )
    prepared = prepare_q001_batch(raw, data_dir=tmp_path)
    gemini = next(item for item in prepared.audit["observations"] if item["platform"] == "gemini")
    assert prepared.audit["safe_to_import"] is False
    assert any("does not exactly match" in error for error in gemini["validation_errors"])


def test_capture_quality_keeps_genuine_answer_with_unknown_urls_usable():
    raw = "\n".join([
        "Collection date: 2026-07-28",
        "Platform: ChatGPT",
        "Query ID: Q001",
        "Query: Best AI customer service platform",
        "Model or mode: Unknown",
        "Login status: Logged in",
        "Region: India",
        "Search or browsing enabled: Yes",
        "---",
        "A genuine customer service comparison answer with enough retained detail " * 3,
        "Visible citations:",
        "1. Title: Source",
        "URL: Unknown",
    ])
    quality = assess_capture_quality(raw, "chatgpt")
    assert quality.capture_usable is True
    assert quality.citation_completeness == "complete"
    assert quality.url_completeness == "unavailable"
