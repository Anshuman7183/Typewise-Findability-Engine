import csv
import json
from datetime import date

from src.calculate_visibility import calculate_visibility
from src.generate_report import GAP_COLUMNS, _write_gap_csv, render_markdown_report
from src.schemas import ObservationRecord, QueryRecord
from src.validate_data import EVIDENCE_COLUMNS, OBSERVATION_COLUMNS, QUERY_COLUMNS, validate_all_datasets


def query(query_id="Q001", category="general_discovery") -> QueryRecord:
    return QueryRecord(query_id=query_id, query_text=f"Query {query_id}", category=category, buyer_intent_score=5, typewise_relevance_score=4, collected_date=date(2026, 7, 27))


def observation(observation_id, query_id="Q001", platform="google", vendors=None, order=None, mentioned=False, cited=False, domains=None) -> ObservationRecord:
    return ObservationRecord(observation_id=observation_id, query_id=query_id, platform=platform, raw_result="Captured result", vendors_mentioned=vendors or [], vendor_order=order or [], typewise_mentioned=mentioned, typewise_position=(order or []).index("Typewise") + 1 if mentioned and "Typewise" in (order or []) else None, typewise_cited=cited, cited_domains=domains or [], collected_date=date(2026, 7, 27))


def test_empty_observations_are_zero_safe_and_insufficient() -> None:
    result = calculate_visibility([query()], [])
    assert result.summary.total_observations == 0
    assert result.summary.typewise_mention_rate == 0.0
    assert result.summary.insufficient_data is True
    assert result.vendor_visibility == [] and result.visibility_by_platform == []


def test_mention_and_citation_rates_are_correct() -> None:
    records = [observation("OBS1", vendors=["Typewise"], order=["Typewise"], mentioned=True, cited=True), observation("OBS2", vendors=["Zendesk"], order=["Zendesk"])]
    result = calculate_visibility([query()], records)
    assert result.summary.typewise_mention_rate == 0.5
    assert result.summary.typewise_citation_rate == 0.5


def test_vendor_frequency_share_and_position_use_observation_rules() -> None:
    records = [observation("OBS1", vendors=["Zendesk", "Zendesk"], order=["Zendesk", "Typewise"], mentioned=True), observation("OBS2", vendors=["Zendesk"], order=["Typewise", "Zendesk"], mentioned=True)]
    result = calculate_visibility([query()], records)
    zendesk = next(item for item in result.vendor_visibility if item.vendor == "Zendesk")
    assert zendesk.mention_count == 2
    assert zendesk.share_of_voice == 1.0
    assert zendesk.average_position == 1.5


def test_most_visible_competitor_excludes_typewise() -> None:
    result = calculate_visibility([query()], [observation("OBS1", vendors=["Typewise", "Zendesk"], order=["Typewise", "Zendesk"], mentioned=True)])
    assert result.most_visible_competitor == "Zendesk"


def test_platform_and_category_segments_join_through_query_id() -> None:
    records = [observation("OBS1", "Q001", "google", ["Typewise"], ["Typewise"], True), observation("OBS2", "Q002", "gemini", ["Zendesk"], ["Zendesk"])]
    result = calculate_visibility([query("Q001", "general_discovery"), query("Q002", "business_outcomes")], records)
    assert {item.segment for item in result.visibility_by_platform} == {"google", "gemini"}
    categories = {item.segment: item for item in result.visibility_by_category}
    assert categories["general_discovery"].typewise_mention_rate == 1.0
    assert categories["business_outcomes"].typewise_mention_rate == 0.0


def test_domain_frequency_is_deterministic() -> None:
    records = [observation("OBS1", domains=["b.example", "a.example"]), observation("OBS2", domains=["a.example"])]
    result = calculate_visibility([query()], records)
    assert [(item.domain, item.citation_count) for item in result.cited_domain_frequency] == [("a.example", 2), ("b.example", 1)]


def test_query_gaps_identify_missing_and_complete_platforms() -> None:
    partial = [observation("OBS1", platform="google")]
    complete = [observation(f"OBS{index}", "Q002", platform) for index, platform in enumerate(("google", "chatgpt", "gemini", "perplexity"), start=2)]
    gaps = {gap.query_id: gap for gap in calculate_visibility([query("Q001"), query("Q002")], partial + complete).query_gaps}
    assert gaps["Q001"].analysis_readiness == "partial"
    assert gaps["Q001"].missing_platforms == ["chatgpt", "gemini", "perplexity"]
    assert gaps["Q002"].analysis_readiness == "complete"


def test_invalid_query_reference_is_rejected_by_validation(tmp_path) -> None:
    with (tmp_path / "queries.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=QUERY_COLUMNS); writer.writeheader(); writer.writerow({"query_id": "Q001", "query_text": "Query", "category": "general_discovery", "buyer_intent_score": "5", "typewise_relevance_score": "4", "collected_date": "2026-07-27"})
    with (tmp_path / "observations.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OBSERVATION_COLUMNS); writer.writeheader(); writer.writerow({"observation_id": "OBS1", "query_id": "Q999", "platform": "google", "raw_result": "Result", "vendors_mentioned": "[]", "vendor_order": "[]", "typewise_mentioned": "false", "typewise_position": "", "typewise_cited": "false", "cited_domains": "[]", "collected_date": "2026-07-27", "notes": ""})
    with (tmp_path / "typewise_evidence.csv").open("w", newline="", encoding="utf-8") as handle:
        csv.DictWriter(handle, fieldnames=EVIDENCE_COLUMNS).writeheader()
    assert not validate_all_datasets(tmp_path)["observations"].is_valid


def test_markdown_json_and_csv_exports_handle_empty_data(tmp_path) -> None:
    result = calculate_visibility([query()], [])
    markdown = render_markdown_report(result, query_count=1, evidence_count=0)
    assert "No visibility conclusions can be drawn yet" in markdown
    assert json.loads(json.dumps(result.model_dump(mode="json")))["summary"]["total_observations"] == 0
    path = tmp_path / "gaps.csv"
    _write_gap_csv(path, result)
    with path.open(encoding="utf-8") as handle:
        assert next(csv.reader(handle)) == GAP_COLUMNS
