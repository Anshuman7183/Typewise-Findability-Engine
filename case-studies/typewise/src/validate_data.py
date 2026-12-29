"""Reusable CSV validation and the ``python -m src.validate_data`` command."""

from __future__ import annotations

import csv
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Type

from pydantic import BaseModel, ValidationError

from .schemas import EvidenceRecord, ObservationRecord, QueryRecord

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
QUERY_COLUMNS = ["query_id", "query_text", "category", "buyer_intent_score", "typewise_relevance_score", "collected_date"]
OBSERVATION_COLUMNS = ["observation_id", "query_id", "platform", "raw_result", "vendors_mentioned", "vendor_order", "typewise_mentioned", "typewise_position", "typewise_cited", "cited_domains", "collected_date", "notes"]
EVIDENCE_COLUMNS = ["evidence_id", "title", "evidence_type", "industry", "problem_addressed", "outcome_summary", "source_url", "relevant_categories", "accessed_date"]


@dataclass(frozen=True)
class ValidationIssue:
    """One actionable dataset warning or validation error."""

    filename: str
    row_number: int | None
    field: str
    problem: str

    def __str__(self) -> str:
        location = f"row {self.row_number}" if self.row_number is not None else "header"
        return f"{self.filename}: {location}, {self.field}: {self.problem}"


@dataclass
class DatasetValidationResult:
    """Structured result for a single CSV dataset."""

    dataset_name: str
    row_count: int = 0
    valid_row_count: int = 0
    errors: list[ValidationIssue] = field(default_factory=list)
    warnings: list[ValidationIssue] = field(default_factory=list)
    records: list[BaseModel] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors


def _read_csv(path: Path, expected_columns: list[str]) -> tuple[list[dict[str, str]], list[ValidationIssue]]:
    """Read a UTF-8 CSV and check that its headers exactly match the schema."""
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = reader.fieldnames
            if headers is None:
                return [], [ValidationIssue(path.name, None, "columns", "CSV is missing a header row")]
            if headers != expected_columns:
                return [], [ValidationIssue(path.name, None, "columns", f"expected {expected_columns}; found {headers}")]
            return list(reader), []
    except FileNotFoundError:
        return [], [ValidationIssue(path.name, None, "file", "file does not exist")]
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return [], [ValidationIssue(path.name, None, "file", f"could not read CSV: {exc}")]


def validate_dataset(path: Path, model: Type[BaseModel], expected_columns: list[str]) -> DatasetValidationResult:
    """Validate headers and each row of a CSV using a Pydantic model."""
    rows, read_errors = _read_csv(path, expected_columns)
    result = DatasetValidationResult(dataset_name=path.name, row_count=len(rows), errors=read_errors)
    if read_errors:
        return result
    for row_number, row in enumerate(rows, start=2):
        try:
            record = model.model_validate(row)
        except ValidationError as exc:
            for error in exc.errors():
                location = ".".join(str(part) for part in error["loc"]) or "row"
                result.errors.append(ValidationIssue(path.name, row_number, location, error["msg"]))
        else:
            result.records.append(record)
            result.valid_row_count += 1
    return result


def validate_all_datasets(data_dir: Path = DATA_DIR) -> dict[str, DatasetValidationResult]:
    """Validate all foundation datasets and their cross-dataset relationships."""
    queries = validate_dataset(data_dir / "queries.csv", QueryRecord, QUERY_COLUMNS)
    observations = validate_dataset(data_dir / "observations.csv", ObservationRecord, OBSERVATION_COLUMNS)
    evidence = validate_dataset(data_dir / "typewise_evidence.csv", EvidenceRecord, EVIDENCE_COLUMNS)

    _add_duplicate_errors(queries, "query_id")
    _add_duplicate_errors(observations, "observation_id")
    _add_duplicate_errors(evidence, "evidence_id")
    _add_duplicate_errors(evidence, "source_url")
    _add_duplicate_observation_pairs(observations)
    known_query_ids = {record.query_id for record in queries.records}
    for record in observations.records:
        if record.query_id not in known_query_ids:
            observations.errors.append(ValidationIssue("observations.csv", _record_row(observations, record), "query_id", f"unknown query ID {record.query_id}"))
    return {"queries": queries, "observations": observations, "evidence": evidence}


def _record_row(result: DatasetValidationResult, record: BaseModel) -> int | None:
    """Map a retained record back to its CSV row for cross-record errors."""
    try:
        return result.records.index(record) + 2
    except ValueError:
        return None


def _add_duplicate_errors(result: DatasetValidationResult, field_name: str) -> None:
    """Add errors for repeated stable IDs."""
    seen: set[Any] = set()
    for record in result.records:
        value = getattr(record, field_name)
        if value in seen:
            result.errors.append(ValidationIssue(result.dataset_name, _record_row(result, record), field_name, f"duplicate value {value}"))
        seen.add(value)


def _add_duplicate_observation_pairs(result: DatasetValidationResult) -> None:
    """Reject more than one observation for the same query/platform snapshot."""
    seen: set[tuple[str, str]] = set()
    for record in result.records:
        pair = (record.query_id, record.platform)
        if pair in seen:
            result.errors.append(ValidationIssue(result.dataset_name, _record_row(result, record), "query_id/platform", f"duplicate observation for {pair[0]} on {pair[1]}"))
        seen.add(pair)


def main() -> int:
    """Print validation results and return an appropriate process exit code."""
    results = validate_all_datasets()
    all_valid = True
    for result in results.values():
        state = "valid" if result.is_valid else "invalid"
        print(f"{result.dataset_name}: {state} ({result.valid_row_count}/{result.row_count} valid rows)")
        for issue in [*result.errors, *result.warnings]:
            print(f"  {issue}")
        all_valid = all_valid and result.is_valid
    return 0 if all_valid else 1


if __name__ == "__main__":
    sys.exit(main())
