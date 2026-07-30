"""Derive the manual collection queue from validated query and observation data."""

from __future__ import annotations

import csv
from pathlib import Path

from .platforms import ALL_PLATFORMS, PRIMARY_PLATFORMS
from .validate_data import DATA_DIR, ROOT, validate_all_datasets

OUTPUT_DIR = ROOT / "outputs"
QUEUE_COLUMNS = ["query_id", "query_text", "category", "platform", "expected_filename", "collection_status", "observation_id", "collected_date", "quality_status"]


def build_collection_queue(data_dir: Path = DATA_DIR, *, include_extended: bool = True) -> list[dict[str, str]]:
    """Return expected combinations in query/platform order."""
    results = validate_all_datasets(data_dir)
    observations = results["observations"].records
    pairs: dict[tuple[str, str], list] = {}
    for record in observations:
        pairs.setdefault((record.query_id, record.platform), []).append(record)
    rows = []
    platforms = ALL_PLATFORMS if include_extended else PRIMARY_PLATFORMS
    for query in sorted(results["queries"].records, key=lambda item: item.query_id):
        for platform in platforms:
            records = pairs.get((query.query_id, platform), [])
            record = records[0] if len(records) == 1 else None
            status = "collected" if record else "duplicate" if len(records) > 1 else "not_collected"
            rows.append({"query_id": query.query_id, "query_text": query.query_text, "category": query.category, "platform": platform, "expected_filename": f"{query.query_id}_{platform}.txt", "collection_status": status, "observation_id": record.observation_id if record else "", "collected_date": str(record.collected_date) if record else "", "quality_status": "valid" if record else "not_applicable"})
    return rows


def write_collection_queue(output_path: Path = OUTPUT_DIR / "collection_queue.csv") -> list[dict[str, str]]:
    """Write the all-platform derived queue without modifying datasets."""
    rows = build_collection_queue()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=QUEUE_COLUMNS); writer.writeheader(); writer.writerows(rows)
    return rows


def main() -> int:
    """Generate the current collection queue."""
    rows = write_collection_queue()
    primary = sum(row["platform"] in PRIMARY_PLATFORMS for row in rows)
    extended = len(rows) - primary
    print(
        f"Generated {len(rows)} collection tasks "
        f"({primary} primary, {extended} extended); "
        f"{sum(row['collection_status'] == 'collected' for row in rows)} collected."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
