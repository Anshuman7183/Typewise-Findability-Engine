"""Report collection completeness without calculating visibility metrics."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import asdict

from .platforms import ALL_PLATFORMS, EXTENDED_PLATFORMS, PRIMARY_PLATFORMS
from .validate_data import validate_all_datasets


def build_collection_status(data_dir=None) -> dict[str, object]:
    """Return deterministic counts and missing query-platform combinations."""
    results = validate_all_datasets(data_dir) if data_dir else validate_all_datasets()
    queries = results["queries"].records
    observations = results["observations"].records
    primary_expected = {(query.query_id, platform) for query in queries for platform in PRIMARY_PLATFORMS}
    extended_expected = {(query.query_id, platform) for query in queries for platform in EXTENDED_PLATFORMS}
    all_expected = primary_expected | extended_expected
    collected_pairs = [(record.query_id, record.platform) for record in observations]
    collected = set(collected_pairs)
    duplicate_pairs = sorted(pair for pair, count in Counter(collected_pairs).items() if count > 1)
    category_by_query = {query.query_id: query.category for query in queries}
    primary_collected = collected & primary_expected
    extended_collected = collected & extended_expected
    return {
        "primary_expected": len(primary_expected),
        "primary_collected": len(primary_collected),
        "primary_remaining": len(primary_expected - primary_collected),
        "primary_completion_percentage": round((len(primary_collected) / len(primary_expected) * 100) if primary_expected else 0.0, 2),
        "extended_expected": len(extended_expected),
        "extended_collected": len(extended_collected),
        "extended_remaining": len(extended_expected - extended_collected),
        "extended_completion_percentage": round((len(extended_collected) / len(extended_expected) * 100) if extended_expected else 0.0, 2),
        "all_platform_expected": len(all_expected),
        "total_observations": len(observations),
        "observations_by_platform": dict(sorted(Counter(record.platform for record in observations).items())),
        "observations_by_category": dict(sorted(Counter(category_by_query.get(record.query_id, "unknown") for record in observations).items())),
        "primary_missing_combinations": [{"query_id": query_id, "platform": platform} for query_id, platform in sorted(primary_expected - collected)],
        "extended_missing_combinations": [{"query_id": query_id, "platform": platform} for query_id, platform in sorted(extended_expected - collected)],
        "duplicate_combinations": [{"query_id": query_id, "platform": platform} for query_id, platform in duplicate_pairs],
        "invalid_records": [asdict(issue) for result in results.values() for issue in result.errors],
    }


def main() -> int:
    """Print human-readable or JSON collection status."""
    parser = argparse.ArgumentParser(description="Report observation collection progress.")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()
    status = build_collection_status()
    if args.as_json:
        print(json.dumps(status, indent=2))
    else:
        print(
            f"Primary: {status['primary_collected']}/{status['primary_expected']} collected; "
            f"{status['primary_remaining']} remaining; {status['primary_completion_percentage']}%"
        )
        print(
            f"Extended: {status['extended_collected']}/{status['extended_expected']} collected; "
            f"{status['extended_remaining']} remaining; {status['extended_completion_percentage']}%"
        )
        print(f"All-platform maximum: {status['all_platform_expected']}")
        print(f"Total observations: {status['total_observations']}")
        print(f"By platform: {status['observations_by_platform']}")
        print(f"By category: {status['observations_by_category']}")
        print(f"Primary missing combinations: {len(status['primary_missing_combinations'])}")
        print(f"Extended missing combinations: {len(status['extended_missing_combinations'])}")
        print(f"Duplicate combinations: {status['duplicate_combinations']}")
        print(f"Invalid records: {len(status['invalid_records'])}")
    return 0 if not status["invalid_records"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
