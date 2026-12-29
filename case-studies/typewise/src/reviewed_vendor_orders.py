"""Human-reviewed vendor-order baselines for cross-platform audits."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .platforms import ALL_PLATFORMS
from .validate_data import ROOT

REVIEW_REGISTRY_PATH = ROOT / "research" / "reviewed" / "query_vendor_orders.json"
REVIEW_STATUSES = ("approved", "pending_review", "missing_review")


def _reject_duplicate_query_ids(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"Duplicate reviewed-order query ID: {key}")
        value[key] = item
    return value


def load_review_registry(path: Path = REVIEW_REGISTRY_PATH) -> dict[str, Any]:
    """Load the version-controlled reviewed-order registry."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_reject_duplicate_query_ids)
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load reviewed vendor-order registry: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("Reviewed vendor-order registry must contain a JSON object.")
    return value


def review_status(registry: dict[str, Any], query_id: str, platform: str) -> tuple[str, list[str]]:
    """Return one explicit review state and its expected platform order."""
    entry = registry.get(query_id)
    if not isinstance(entry, dict):
        return "missing_review", []
    status = entry.get("status")
    if status not in REVIEW_STATUSES:
        raise ValueError(f"Unsupported review status for {query_id}: {status!r}")
    platforms = entry.get("platforms", {})
    if not isinstance(platforms, dict) or platform not in platforms:
        return "missing_review", []
    expected = platforms.get(platform)
    if not isinstance(expected, list) or not all(isinstance(item, str) for item in expected):
        raise ValueError(f"Reviewed vendor order for {query_id}/{platform} must be a string array.")
    return status, list(expected)


def write_review_registry(registry: dict[str, Any], path: Path = REVIEW_REGISTRY_PATH) -> None:
    """Persist a human-readable registry without touching observations."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def create_review_template(input_dir: Path, *, query_id: str, registry_path: Path = REVIEW_REGISTRY_PATH) -> dict[str, Any]:
    """Create a pending registry entry from current deterministic extraction."""
    from .normalize_observation import extract_vendor_order

    query_id = query_id.upper()
    registry = load_review_registry(registry_path)
    existing = registry.get(query_id)
    if isinstance(existing, dict) and existing.get("status") == "approved":
        raise ValueError(f"{query_id} already has an approved reviewed baseline; refusing to overwrite it.")
    platforms: dict[str, list[str]] = {}
    for platform in ALL_PLATFORMS:
        path = input_dir / f"{query_id}_{platform}.txt"
        platforms[platform] = extract_vendor_order(path.read_text(encoding="utf-8")) if path.exists() else []
    registry[query_id] = {
        "status": "pending_review",
        "reviewed_date": None,
        "platforms": platforms,
        "notes": "Generated from current extractor output; manual capture review is required before approval.",
    }
    write_review_registry(registry, registry_path)
    return registry[query_id]
