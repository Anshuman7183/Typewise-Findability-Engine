"""Safe command for previewing and recording a manually collected observation."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path

from .normalize_observation import build_observation_record
from .validate_data import DATA_DIR, OBSERVATION_COLUMNS, validate_all_datasets


def _next_observation_id(existing_ids: set[str]) -> str:
    """Return the next stable ``OBS`` ID without reusing an existing number."""
    numbers = [int(value[3:]) for value in existing_ids if value.startswith("OBS") and value[3:].isdigit()]
    return f"OBS{max(numbers, default=0) + 1:03d}"


def _csv_row(record) -> dict[str, str]:
    """Serialise list fields with the project JSON-array convention."""
    values = record.model_dump(mode="json")
    for field in ("vendors_mentioned", "vendor_order", "cited_domains"):
        values[field] = json.dumps(values[field])
    values["typewise_position"] = "" if values["typewise_position"] is None else str(values["typewise_position"])
    values["collected_date"] = str(values["collected_date"])
    return values


def record_observation(*, query_id: str, platform: str, input_file: Path, notes: str, collected_date: date, data_dir: Path = DATA_DIR, write: bool = False) -> tuple[bool, str]:
    """Preview or append one validated manual observation; never partially writes."""
    try:
        raw_result = input_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return False, f"Could not read input file: {exc}"
    if not raw_result.strip():
        return False, "Raw result is blank. Nothing was written."

    results = validate_all_datasets(data_dir)
    queries = results["queries"]
    observations = results["observations"]
    if not queries.is_valid or not observations.is_valid:
        return False, "Existing query or observation data is invalid; fix it before recording a new observation."
    if query_id not in {query.query_id for query in queries.records}:
        return False, f"Unknown query ID: {query_id}"
    try:
        record = build_observation_record(
            observation_id=_next_observation_id({record.observation_id for record in observations.records}),
            query_id=query_id,
            platform=platform,
            raw_result=raw_result,
            collected_date=collected_date,
            notes=notes,
        )
    except ValueError as exc:
        return False, str(exc)
    if any(item.query_id == record.query_id and item.platform == record.platform for item in observations.records):
        return False, f"Duplicate observation: {record.query_id} already has a {record.platform} record."

    preview = json.dumps(record.model_dump(mode="json"), indent=2)
    if not write:
        return True, f"Preview only; no data written.\n{preview}"
    try:
        with (data_dir / "observations.csv").open("a", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=OBSERVATION_COLUMNS)
            writer.writerow(_csv_row(record))
    except OSError as exc:
        return False, f"Could not write observation: {exc}"
    return True, f"Recorded {record.observation_id}.\n{preview}"


def main() -> int:
    """Parse CLI arguments and return a non-zero status on a rejected record."""
    parser = argparse.ArgumentParser(description="Preview or record one discovery observation.")
    parser.add_argument("--query-id", required=True)
    parser.add_argument("--platform", required=True)
    parser.add_argument("--input-file", type=Path, required=True)
    parser.add_argument("--notes", default="")
    parser.add_argument("--collected-date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--dry-run", action="store_true", help="Explicitly preview only (the default).")
    parser.add_argument("--write", action="store_true", help="Append after validation succeeds.")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.dry_run and args.write:
        parser.error("--dry-run and --write cannot be used together")
    success, message = record_observation(
        query_id=args.query_id, platform=args.platform, input_file=args.input_file,
        notes=args.notes, collected_date=args.collected_date, data_dir=args.data_dir, write=args.write,
    )
    print(message)
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
