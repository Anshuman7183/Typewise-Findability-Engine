import csv

from src.validate_data import QUERY_COLUMNS, OBSERVATION_COLUMNS, validate_all_datasets


def write_csv(path, columns, rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def query(query_id: str) -> dict[str, str]:
    return {"query_id": query_id, "query_text": "Best AI customer service platform", "category": "general_discovery", "buyer_intent_score": "5", "typewise_relevance_score": "4", "collected_date": "2026-07-27"}


def test_duplicate_query_ids_are_detected(tmp_path) -> None:
    write_csv(tmp_path / "queries.csv", QUERY_COLUMNS, [query("Q001"), query("Q001")])
    write_csv(tmp_path / "observations.csv", OBSERVATION_COLUMNS, [])
    write_csv(tmp_path / "typewise_evidence.csv", ["evidence_id", "title", "evidence_type", "industry", "problem_addressed", "outcome_summary", "source_url", "relevant_categories", "accessed_date"], [])
    result = validate_all_datasets(tmp_path)["queries"]
    assert any("duplicate value Q001" in issue.problem for issue in result.errors)


def test_unknown_observation_query_id_is_detected(tmp_path) -> None:
    write_csv(tmp_path / "queries.csv", QUERY_COLUMNS, [query("Q001")])
    observation = {"observation_id": "OBS1", "query_id": "Q999", "platform": "google", "raw_result": "A manually collected result", "vendors_mentioned": "[]", "vendor_order": "[]", "typewise_mentioned": "false", "typewise_position": "", "typewise_cited": "false", "cited_domains": "[]", "collected_date": "2026-07-27", "notes": ""}
    write_csv(tmp_path / "observations.csv", OBSERVATION_COLUMNS, [observation])
    write_csv(tmp_path / "typewise_evidence.csv", ["evidence_id", "title", "evidence_type", "industry", "problem_addressed", "outcome_summary", "source_url", "relevant_categories", "accessed_date"], [])
    result = validate_all_datasets(tmp_path)["observations"]
    assert any("unknown query ID Q999" in issue.problem for issue in result.errors)
