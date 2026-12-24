import csv
from datetime import date

from src.collection_status import build_collection_status
from src.record_observation import record_observation
from src.validate_data import EVIDENCE_COLUMNS, OBSERVATION_COLUMNS, QUERY_COLUMNS, validate_all_datasets


def write_csv(path, columns, rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def create_data_dir(tmp_path) -> None:
    write_csv(tmp_path / "queries.csv", QUERY_COLUMNS, [{"query_id": "Q001", "query_text": "Best AI customer service platform", "category": "general_discovery", "buyer_intent_score": "5", "typewise_relevance_score": "4", "collected_date": "2026-07-27"}])
    write_csv(tmp_path / "observations.csv", OBSERVATION_COLUMNS, [])
    write_csv(tmp_path / "typewise_evidence.csv", EVIDENCE_COLUMNS, [])


def raw_file(tmp_path, text="Typewise and Zendesk. https://www.typewise.app/security"):
    path = tmp_path / "raw.txt"
    path.write_text(text, encoding="utf-8")
    return path


def test_unknown_query_is_rejected_by_recorder(tmp_path) -> None:
    create_data_dir(tmp_path)
    ok, message = record_observation(query_id="Q999", platform="google", input_file=raw_file(tmp_path), notes="", collected_date=date(2026, 7, 27), data_dir=tmp_path)
    assert not ok and "Unknown query ID" in message


def test_blank_raw_file_is_rejected(tmp_path) -> None:
    create_data_dir(tmp_path)
    ok, message = record_observation(query_id="Q001", platform="google", input_file=raw_file(tmp_path, "  \n"), notes="", collected_date=date(2026, 7, 27), data_dir=tmp_path)
    assert not ok and "blank" in message


def test_dry_run_does_not_modify_observations(tmp_path) -> None:
    create_data_dir(tmp_path)
    path = tmp_path / "observations.csv"
    before = path.read_text(encoding="utf-8")
    ok, _ = record_observation(query_id="Q001", platform="google", input_file=raw_file(tmp_path), notes="", collected_date=date(2026, 7, 27), data_dir=tmp_path)
    assert ok and path.read_text(encoding="utf-8") == before


def test_write_appends_and_duplicate_pair_is_rejected(tmp_path) -> None:
    create_data_dir(tmp_path)
    arguments = {"query_id": "Q001", "platform": "google", "input_file": raw_file(tmp_path), "notes": "manual", "collected_date": date(2026, 7, 27), "data_dir": tmp_path}
    assert record_observation(**arguments, write=True)[0]
    ok, message = record_observation(**arguments, write=True)
    assert not ok and "Duplicate observation" in message


def test_collection_status_counts_written_record(tmp_path) -> None:
    create_data_dir(tmp_path)
    record_observation(query_id="Q001", platform="google", input_file=raw_file(tmp_path), notes="", collected_date=date(2026, 7, 27), data_dir=tmp_path, write=True)
    status = build_collection_status(tmp_path)
    assert status["primary_expected"] == 4
    assert status["primary_collected"] == 1
    assert status["primary_remaining"] == 3
    assert status["extended_expected"] == 2
    assert status["extended_collected"] == 0
    assert status["total_observations"] == 1


def test_duplicate_evidence_source_url_is_reported(tmp_path) -> None:
    create_data_dir(tmp_path)
    row = {"evidence_id": "E001", "title": "Evidence", "evidence_type": "security", "industry": "", "problem_addressed": "Need", "outcome_summary": "Claim", "source_url": "https://www.typewise.app/security", "relevant_categories": "[\"compliance_enterprise\"]", "accessed_date": "2026-07-27"}
    duplicate = dict(row, evidence_id="E002")
    write_csv(tmp_path / "typewise_evidence.csv", EVIDENCE_COLUMNS, [row, duplicate])
    result = validate_all_datasets(tmp_path)["evidence"]
    assert any("duplicate value" in issue.problem for issue in result.errors)


def test_invalid_evidence_type_is_rejected(tmp_path) -> None:
    create_data_dir(tmp_path)
    row = {"evidence_id": "E001", "title": "Evidence", "evidence_type": "unsupported", "industry": "", "problem_addressed": "Need", "outcome_summary": "Claim", "source_url": "https://www.typewise.app/security", "relevant_categories": "[\"compliance_enterprise\"]", "accessed_date": "2026-07-27"}
    write_csv(tmp_path / "typewise_evidence.csv", EVIDENCE_COLUMNS, [row])
    assert not validate_all_datasets(tmp_path)["evidence"].is_valid
