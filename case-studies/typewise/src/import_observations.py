"""Safe atomic import for one reviewed six-platform query batch."""

from __future__ import annotations

import argparse
import csv
import os
import tempfile
from pathlib import Path

from .q001_audit import OUTPUT_DIR, prepare_query_batch, write_query_audit_outputs
from .record_observation import _csv_row
from .reviewed_vendor_orders import REVIEW_REGISTRY_PATH
from .validate_data import DATA_DIR, OBSERVATION_COLUMNS


def import_observations(
    input_dir: Path,
    *,
    query_id: str = "Q001",
    write: bool = False,
    data_dir: Path = DATA_DIR,
    audit_output_dir: Path | None = None,
    registry_path: Path = REVIEW_REGISTRY_PATH,
) -> tuple[bool, list[str]]:
    """Audit all six selected-query files and append none unless the whole batch is valid."""
    query_id = query_id.upper()
    prepared = prepare_query_batch(
        input_dir,
        query_id=query_id,
        data_dir=data_dir,
        registry_path=registry_path,
    )
    if audit_output_dir is not None:
        write_query_audit_outputs(prepared.audit, audit_output_dir)

    messages: list[str] = []
    for item in prepared.audit["observations"]:  # type: ignore[index]
        messages.append(
            f"{item['observation_id']}: {query_id}/{item['platform']} | "
            f"vendors={item['vendor_order']} | "
            f"typewise_mentioned={item['typewise_mentioned']} | "
            f"typewise_position={item['typewise_position']} | "
            f"typewise_cited={item['typewise_cited']} | "
            f"cited_domains={item['cited_domains']} | "
            f"usable={item['capture_usable']} | "
            f"citations={item['citation_completeness']} | "
            f"urls={item['url_completeness']}"
        )
    if not prepared.audit["safe_to_import"]:
        errors = list(prepared.audit["batch_errors"])  # type: ignore[arg-type]
        for item in prepared.audit["observations"]:  # type: ignore[index]
            errors.extend(
                f"{item['filename']}: {error}"
                for error in item["validation_errors"]
            )
        return False, [f"{query_id} batch rejected; no observations were written.", *errors, *messages]

    if not write:
        return True, [
            f"Preview only; all six {query_id} candidates passed and no observations were written.",
            *messages,
        ]

    target = data_dir / "observations.csv"
    temporary: Path | None = None
    try:
        existing = target.read_text(encoding="utf-8")
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            newline="",
            delete=False,
            dir=data_dir,
            suffix=".csv",
        ) as handle:
            handle.write(existing)
            writer = csv.DictWriter(handle, fieldnames=OBSERVATION_COLUMNS)
            for record in prepared.records:
                writer.writerow(_csv_row(record))
            temporary = Path(handle.name)
        os.replace(temporary, target)
    except OSError as exc:
        if temporary and temporary.exists():
            temporary.unlink()
        return False, [f"Could not atomically write {query_id} observations: {exc}"]
    return True, [f"Imported {len(prepared.records)} {query_id} observations atomically.", *messages]


def main() -> int:
    parser = argparse.ArgumentParser(description="Preview or atomically import one six-platform normalized query batch.")
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--query-id", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help=argparse.SUPPRESS)
    parser.add_argument("--audit-output-dir", type=Path, default=OUTPUT_DIR, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.dry_run and args.write:
        parser.error("--dry-run and --write cannot be used together")
    success, messages = import_observations(
        args.input_dir,
        query_id=args.query_id,
        write=args.write,
        data_dir=args.data_dir,
        audit_output_dir=args.audit_output_dir,
    )
    print("\n".join(messages))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
