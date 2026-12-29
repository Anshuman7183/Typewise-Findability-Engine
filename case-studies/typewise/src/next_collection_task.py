"""Print the next deterministic manual collection task."""

from __future__ import annotations

import argparse

from pathlib import Path

from .collection_queue import build_collection_queue


def next_task(
    platform: str | None = None,
    category: str | None = None,
    data_dir: Path | None = None,
    *,
    include_extended: bool = False,
) -> dict[str, str] | None:
    """Return the first uncollected task matching optional filters."""
    queue = (
        build_collection_queue(data_dir, include_extended=include_extended)
        if data_dir
        else build_collection_queue(include_extended=include_extended)
    )
    for row in queue:
        if row["collection_status"] != "not_collected":
            continue
        if platform and row["platform"] != platform:
            continue
        if category and row["category"] != category:
            continue
        return row
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Show the next manual collection task.")
    parser.add_argument("--platform")
    parser.add_argument("--category")
    parser.add_argument("--include-extended", action="store_true", help="Include supplementary Claude and Copilot tasks.")
    args = parser.parse_args()
    task = next_task(args.platform, args.category, include_extended=args.include_extended)
    if task is None:
        print("All matching collection tasks are complete.")
        return 0
    print(f"{task['query_id']} | {task['platform']} | {task['query_text']}")
    print(f"Raw file: research/raw/{task['expected_filename']}")
    print(f"Preview: python -m src.record_observation --query-id {task['query_id']} --platform {task['platform']} --input-file research/raw/{task['expected_filename']} --dry-run")
    print(f"Write: python -m src.record_observation --query-id {task['query_id']} --platform {task['platform']} --input-file research/raw/{task['expected_filename']} --write")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
