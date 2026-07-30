import csv
from datetime import date

import pytest

from src.calculate_visibility import calculate_visibility
from src.match_evidence import match_evidence_to_query, preview_evidence_matches
from src.score_opportunities import calculate_evidence_strength, export_opportunity_outputs, generate_opportunity_backlog
from src.schemas import EvidenceRecord, ObservationRecord, QueryRecord


def query(query_id="Q001", category="general_discovery", text="AI customer service platform") -> QueryRecord:
    return QueryRecord(query_id=query_id, query_text=text, category=category, buyer_intent_score=5, typewise_relevance_score=4, collected_date=date(2026, 7, 27))


def evidence(evidence_id="E001", category="general_discovery", title="Customer service platform", evidence_type="customer_story", industry="logistics", problem="Customer service automation") -> EvidenceRecord:
    return EvidenceRecord(evidence_id=evidence_id, title=title, evidence_type=evidence_type, industry=industry, problem_addressed=problem, outcome_summary="Customer-reported outcome", source_url="https://www.typewise.app/customer-story", relevant_categories=[category], accessed_date=date(2026, 7, 27))


def observation(observation_id="OBS1", query_id="Q001", mentioned=False, vendors=None, domains=None) -> ObservationRecord:
    vendor_list = vendors or ["Zendesk"]
    return ObservationRecord(observation_id=observation_id, query_id=query_id, platform="google", raw_result="Captured result", vendors_mentioned=vendor_list, vendor_order=vendor_list, typewise_mentioned=mentioned, typewise_position=1 if mentioned else None, typewise_cited=False, cited_domains=domains or [], collected_date=date(2026, 7, 27))


def test_category_overlap_produces_match() -> None:
    assert match_evidence_to_query(query(), [evidence()])[0].matched_categories == ["general_discovery"]


def test_keyword_overlap_affects_match_score() -> None:
    matching = match_evidence_to_query(query(text="AI logistics customer service"), [evidence()])[0]
    generic = match_evidence_to_query(query(text="AI customer service"), [evidence()])[0]
    assert matching.match_score > generic.match_score


def test_unrelated_evidence_is_not_matched() -> None:
    unrelated = evidence(category="compliance_enterprise", title="Regulatory controls", evidence_type="security", industry="cross_industry", problem="Data residency")
    assert match_evidence_to_query(query(category="vertical_workflow", text="logistics workflow"), [unrelated]) == []


def test_match_order_and_limit_are_deterministic() -> None:
    records = [evidence("E002"), evidence("E001")]
    assert [item.evidence_id for item in match_evidence_to_query(query(), records, limit=1)] == ["E001"]


def test_evidence_strength_stays_in_valid_range_and_rejects_unknown_id() -> None:
    matches = match_evidence_to_query(query(), [evidence()])
    assert 1 <= calculate_evidence_strength(matches, [evidence()]) <= 5
    bad = matches[0].model_copy(update={"evidence_id": "E999"})
    with pytest.raises(ValueError):
        calculate_evidence_strength([bad], [evidence()])


def test_no_opportunity_without_observations_or_without_matches() -> None:
    analysis = calculate_visibility([query()], [])
    assert generate_opportunity_backlog([query()], [], [evidence()], analysis) == []
    observed = [observation()]
    analysis = calculate_visibility([query()], observed)
    assert generate_opportunity_backlog([query()], observed, [], analysis) == []


def test_valid_gap_creates_one_opportunity_using_real_competitor() -> None:
    queries, observations, records = [query()], [observation(vendors=["Zendesk", "Intercom"])], [evidence()]
    backlog = generate_opportunity_backlog(queries, observations, records, calculate_visibility(queries, observations))
    assert len(backlog) == 1
    assert backlog[0].dominant_competitors == ["Intercom", "Zendesk"]
    assert 5 <= backlog[0].total_opportunity_score <= 25


def test_typewise_present_only_query_is_not_an_absence_gap() -> None:
    queries, observations = [query()], [observation(mentioned=True, vendors=["Typewise"])]
    assert generate_opportunity_backlog(queries, observations, [evidence()], calculate_visibility(queries, observations)) == []


def test_duplicate_query_opportunities_are_prevented_and_ordered() -> None:
    queries = [query("Q002"), query("Q001")]
    observations = [observation("OBS1", "Q001"), observation("OBS2", "Q002")]
    records = [evidence()]
    backlog = generate_opportunity_backlog(queries, observations, records, calculate_visibility(queries, observations))
    assert [item.query_id for item in backlog] == ["Q001", "Q002"]
    assert len({item.query_id for item in backlog}) == len(backlog)


def test_empty_backlog_and_preview_exports_have_headers(tmp_path) -> None:
    export_opportunity_outputs({"Q001": []}, [], observation_count=0, output_dir=tmp_path)
    with (tmp_path / "opportunity_backlog_primary.csv").open(encoding="utf-8") as handle:
        assert next(csv.reader(handle))[0] == "opportunity_id"
    with (tmp_path / "evidence_match_preview_primary.csv").open(encoding="utf-8") as handle:
        assert next(csv.reader(handle))[0] == "query_id"
    assert "require real discovery observations" in (tmp_path / "opportunity_report_primary.md").read_text(encoding="utf-8")


def test_preview_contains_auditable_source_url() -> None:
    preview = preview_evidence_matches([query()], [evidence()])
    assert preview["Q001"][0].evidence_source_url == "https://www.typewise.app/customer-story"
