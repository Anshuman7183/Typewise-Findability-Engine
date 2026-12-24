"""Reusable six-platform Q001 normalization and consistency audit."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from .capture_quality import CaptureQuality, assess_capture_quality, capture_body, parse_capture_metadata
from .extract_vendors import contains_typewise_citation, extract_vendor_order, extract_vendors, find_vendor_position
from .normalize_observation import build_observation_record, extract_cited_domains, extract_urls, normalize_platform
from .platforms import ALL_PLATFORMS
from .reviewed_vendor_orders import REVIEW_REGISTRY_PATH, load_review_registry, review_status
from .schemas import ObservationRecord
from .validate_data import DATA_DIR, ROOT, validate_all_datasets

OUTPUT_DIR = ROOT / "outputs"
NORMALIZED_FILENAME = re.compile(
    r"^(Q\d{3})_(google|chatgpt|gemini|perplexity|claude|copilot)\.txt$",
    re.IGNORECASE,
)

# Compatibility exports for callers that imported the former constants. The
# audit itself reads the JSON registry per invocation, so expectations are no
# longer hardcoded in Python.
_REVIEWED_REGISTRY = load_review_registry()
Q001_EXPECTED_VENDOR_ORDER = _REVIEWED_REGISTRY.get("Q001", {}).get("platforms", {})
Q002_EXPECTED_VENDOR_ORDER = _REVIEWED_REGISTRY.get("Q002", {}).get("platforms", {})
Q003_EXPECTED_VENDOR_ORDER = _REVIEWED_REGISTRY.get("Q003", {}).get("platforms", {})
Q004_EXPECTED_VENDOR_ORDER = _REVIEWED_REGISTRY.get("Q004", {}).get("platforms", {})
EXPECTED_VENDOR_ORDERS = {
    query_id: entry.get("platforms", {})
    for query_id, entry in _REVIEWED_REGISTRY.items()
    if isinstance(entry, dict) and entry.get("status") == "approved"
}


@dataclass
class PreparedBatch:
    """Audit output and fully normalized records for one atomic selection."""

    audit: dict[str, object]
    records: list[ObservationRecord]


def _next_ids(existing_ids: set[str], count: int) -> list[str]:
    numbers = [int(value[3:]) for value in existing_ids if value.startswith("OBS") and value[3:].isdigit()]
    start = max(numbers, default=0) + 1
    return [f"OBS{number:03d}" for number in range(start, start + count)]


def _domains_from_urls(urls: list[str]) -> list[str]:
    domains: list[str] = []
    for url in urls:
        host = urlparse(url).hostname
        if host:
            canonical = host.casefold().removeprefix("www.")
            if canonical not in domains:
                domains.append(canonical)
    return domains


def _substantive_urls(urls: list[str]) -> list[str]:
    """Exclude browser chrome, search navigation, and sponsored redirect URLs."""
    substantive: list[str] = []
    for url in urls:
        parsed = urlparse(url)
        host = (parsed.hostname or "").casefold().removeprefix("www.")
        if host in {"support.google.com", "policies.google.com"}:
            continue
        if host == "google.com" and parsed.path in {"/webhp", "/search"}:
            continue
        if host == "bing.com" and parsed.path == "/aclick":
            continue
        substantive.append(url)
    return substantive


def _audit_candidate(
    path: Path,
    *,
    observation_id: str,
    expected_query_id: str,
    expected_query_text: str,
    expected_order: list[str],
    review_state: str,
) -> tuple[dict[str, object], ObservationRecord | None]:
    errors: list[str] = []
    warnings: list[str] = []
    match = NORMALIZED_FILENAME.fullmatch(path.name)
    if match is None:
        raise ValueError(f"Unsupported normalized filename: {path.name}")
    filename_query, filename_platform = match.group(1).upper(), match.group(2).casefold()
    try:
        raw_result = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raw_result = ""
        errors.append(f"Could not read UTF-8 capture: {exc}")

    metadata = parse_capture_metadata(raw_result)
    query_text = metadata.get("Query", "")
    if filename_query != expected_query_id:
        errors.append(f"Filename query ID is {filename_query}, expected {expected_query_id}.")
    if metadata.get("Query ID") != expected_query_id:
        errors.append(f"Capture Query ID is {metadata.get('Query ID', 'missing')}, expected {expected_query_id}.")
    if query_text != expected_query_text:
        errors.append("Capture query text does not exactly match data/queries.csv.")

    raw_platform = metadata.get("Platform", "")
    try:
        metadata_platform = normalize_platform(raw_platform)
    except ValueError as exc:
        metadata_platform = ""
        errors.append(str(exc))
    if metadata_platform and metadata_platform != filename_platform:
        errors.append(
            f"Capture platform {metadata_platform} does not match filename platform {filename_platform}."
        )

    try:
        collected_date = date.fromisoformat(metadata.get("Collection date", ""))
    except ValueError:
        collected_date = date.min
        errors.append("Collection date is missing or invalid.")

    quality: CaptureQuality = assess_capture_quality(raw_result, filename_platform)  # type: ignore[arg-type]
    if not quality.capture_usable:
        errors.append("Raw file is blocked, verification-only, CAPTCHA, blank, or otherwise unusable.")
    if quality.url_completeness != "complete":
        warnings.append(
            f"Citation URL completeness is {quality.url_completeness}; unavailable URLs remain Unknown."
        )
    if quality.metadata_completeness != "complete":
        warnings.append(
            f"Capture metadata completeness is {quality.metadata_completeness}; unknown values were retained."
        )

    record: ObservationRecord | None = None
    if raw_result.strip() and collected_date != date.min and metadata_platform:
        try:
            record = build_observation_record(
                observation_id=observation_id,
                query_id=expected_query_id,
                platform=filename_platform,
                raw_result=raw_result,
                collected_date=collected_date,
                notes=metadata.get("Notes", ""),
            )
        except ValueError as exc:
            errors.append(str(exc))

    vendors = extract_vendors(raw_result)
    vendor_order = extract_vendor_order(raw_result)
    comparison_vendors = [vendor for vendor in vendors if not (expected_query_id == "Q002" and vendor == "NICE")]
    comparison_order = [vendor for vendor in vendor_order if not (expected_query_id == "Q002" and vendor == "NICE")]
    if review_state == "approved":
        missed = [vendor for vendor in expected_order if vendor not in comparison_vendors]
        false_positives = [vendor for vendor in comparison_vendors if vendor not in expected_order]
        if missed:
            errors.append(f"Visible canonical vendor(s) missed: {', '.join(missed)}.")
        if false_positives:
            errors.append(f"False-positive canonical vendor(s): {', '.join(false_positives)}.")
        if comparison_order != expected_order:
            errors.append("Canonical vendor order differs from the reviewed first-appearance order.")
    else:
        missed = []
        false_positives = []

    urls = _substantive_urls(extract_urls(raw_result))
    domains = extract_cited_domains(raw_result)
    if domains != _domains_from_urls(urls):
        errors.append("Captured URLs do not match the derived canonical domains.")
    if any(domain.casefold() == "unknown" for domain in domains):
        errors.append("Unsupported Unknown URL value was treated as a cited domain.")

    typewise_mentioned = "Typewise" in vendors
    typewise_position = find_vendor_position(raw_result, "Typewise") if typewise_mentioned else None
    typewise_cited = contains_typewise_citation(domains)
    if record and (
        record.vendor_order != vendor_order
        or record.typewise_mentioned != typewise_mentioned
        or record.typewise_position != typewise_position
        or record.typewise_cited != typewise_cited
        or record.cited_domains != domains
    ):
        errors.append("Normalized observation fields do not match deterministic raw-content derivation.")

    body = capture_body(raw_result)
    follow_up_retained = bool(
        re.search(r"\b(?:could you share|tell me your team size)\b", body, re.IGNORECASE)
    )
    if follow_up_retained:
        warnings.append("Follow-up questions are retained as answer content; only the header Query is audited as user input.")

    result: dict[str, object] = {
        "filename": path.name,
        "observation_id": observation_id,
        "query_id": expected_query_id,
        "query_text": query_text,
        "platform": filename_platform,
        "review_status": review_state,
        "review_required": review_state != "approved",
        "collection_date": metadata.get("Collection date", ""),
        "vendors_detected": vendors,
        "vendor_order": vendor_order,
        "typewise_mentioned": typewise_mentioned,
        "typewise_position": typewise_position,
        "typewise_cited": typewise_cited,
        "captured_urls": urls,
        "cited_domains": domains,
        **quality.model_dump(),
        "missed_visible_vendors": missed,
        "false_positive_vendors": false_positives,
        "follow_up_questions_retained": follow_up_retained,
        "validation_errors": errors,
        "audit_warnings": warnings,
    }
    return result, record


def prepare_query_batch(
    input_dir: Path,
    *,
    query_id: str,
    data_dir: Path = DATA_DIR,
    verify_imported: bool = False,
    registry_path: Path = REVIEW_REGISTRY_PATH,
) -> PreparedBatch:
    """Audit one selected six-platform query batch before import or after import."""
    query_id = query_id.upper()
    results = validate_all_datasets(data_dir)
    batch_errors = [
        str(issue)
        for result in results.values()
        for issue in result.errors
    ]
    query = next((item for item in results["queries"].records if item.query_id == query_id), None)
    if query is None:
        batch_errors.append(f"{query_id} does not exist in the validated query dataset.")
        query_text = ""
    else:
        query_text = query.query_text

    candidates_by_platform: dict[str, Path] = {}
    for path in input_dir.glob("*.txt") if input_dir.exists() else []:
        match = NORMALIZED_FILENAME.fullmatch(path.name)
        if match and match.group(1).upper() == query_id:
            platform = match.group(2).casefold()
            if platform in candidates_by_platform:
                batch_errors.append(f"{query_id}/{platform} appears more than once.")
            candidates_by_platform[platform] = path
    missing = [platform for platform in ALL_PLATFORMS if platform not in candidates_by_platform]
    if missing:
        batch_errors.append(f"Missing normalized {query_id} capture(s): {', '.join(missing)}.")

    existing_by_platform = {
        item.platform: item
        for item in results["observations"].records
        if item.query_id == query_id
    }
    existing_pairs = {(query_id, platform) for platform in existing_by_platform}
    duplicate_platforms = [
        platform for platform in ALL_PLATFORMS
        if (query_id, platform) in existing_pairs
    ]
    if duplicate_platforms and not verify_imported:
        batch_errors.append(
            f"Duplicate existing {query_id} observation(s): {', '.join(duplicate_platforms)}."
        )
    if verify_imported:
        missing_imported = [
            platform for platform in ALL_PLATFORMS
            if platform not in existing_by_platform
        ]
        if missing_imported:
            batch_errors.append(
                f"Missing imported {query_id} observation(s): {', '.join(missing_imported)}."
            )

    ids = _next_ids(
        {item.observation_id for item in results["observations"].records},
        len(ALL_PLATFORMS),
    )
    registry = load_review_registry(registry_path)
    observation_audits: list[dict[str, object]] = []
    records: list[ObservationRecord] = []
    for platform, generated_id in zip(ALL_PLATFORMS, ids, strict=True):
        path = candidates_by_platform.get(platform)
        if path is None:
            continue
        existing = existing_by_platform.get(platform)
        observation_id = existing.observation_id if verify_imported and existing else generated_id
        review_state, expected_order = review_status(registry, query_id, platform)
        if review_state != "approved":
            batch_errors.append(
                f"{query_id}/{platform} review status is {review_state}; review_required before import."
            )
        candidate_audit, record = _audit_candidate(
            path,
            observation_id=observation_id,
            expected_query_id=query_id,
            expected_query_text=query_text,
            expected_order=expected_order,
            review_state=review_state,
        )
        # Vendor aliases evolve over time. Preserve historical imported rows while
        # still checking that the retained capture, identity, Typewise flags, and
        # citation domains have not drifted.
        stored_capture_matches = bool(
            existing
            and record
            and existing.observation_id == record.observation_id
            and existing.query_id == record.query_id
            and existing.platform == record.platform
            and existing.raw_result == record.raw_result
            and existing.typewise_mentioned == record.typewise_mentioned
            and existing.typewise_position == record.typewise_position
            and existing.typewise_cited == record.typewise_cited
            and existing.cited_domains == record.cited_domains
            and existing.collected_date == record.collected_date
        )
        if verify_imported and existing and record and not stored_capture_matches:
            candidate_audit["validation_errors"].append(
                "Stored observation identity, raw capture, Typewise fields, or cited domains differ from the retained capture."
            )
        observation_audits.append(candidate_audit)
        if record is not None:
            records.append(record)

    candidate_errors = [
        error
        for item in observation_audits
        for error in item["validation_errors"]  # type: ignore[index]
    ]
    safe = (
        not batch_errors
        and not candidate_errors
        and len(records) == len(ALL_PLATFORMS)
        and all(item["capture_usable"] for item in observation_audits)
    )
    audit: dict[str, object] = {
        "audit_name": f"{query_id} cross-platform import audit",
        "audit_mode": "post_import" if verify_imported else "pre_import",
        "query_id": query_id,
        "expected_query_text": query_text,
        "required_platforms": list(ALL_PLATFORMS),
        "selected_file_count": len(candidates_by_platform),
        "safe_to_import": safe,
        "stored_observations_verified": verify_imported and safe,
        "production_observations_unchanged": True,
        "batch_errors": batch_errors,
        "observations": observation_audits,
    }
    return PreparedBatch(audit=audit, records=records)


def prepare_q001_batch(
    input_dir: Path,
    *,
    data_dir: Path = DATA_DIR,
    verify_imported: bool = False,
) -> PreparedBatch:
    """Backward-compatible Q001 wrapper for the reusable audit."""
    return prepare_query_batch(
        input_dir,
        query_id="Q001",
        data_dir=data_dir,
        verify_imported=verify_imported,
    )


def render_query_audit_markdown(audit: dict[str, object]) -> str:
    """Render the JSON audit into a concise human-reviewable Markdown report."""
    observations = audit["observations"]
    assert isinstance(observations, list)
    lines = [
        f"# {audit['query_id']} Cross-Platform Audit",
        "",
        f"- Exact query: `{audit['expected_query_text']}`",
        f"- Selected normalized files: {audit['selected_file_count']}/6",
        f"- Audit mode: `{audit.get('audit_mode', 'pre_import')}`",
        f"- Audit passed: **{str(audit['safe_to_import']).lower()}**",
        "- Production observations changed: **no**",
        "",
        "| Platform | Review | Vendors in first-appearance order | Typewise | Cited | Citation completeness | URL completeness | Usable |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in observations:
        assert isinstance(item, dict)
        lines.append(
            f"| {item['platform']} | {item['review_status']} | {', '.join(item['vendor_order']) or 'none'} | "
            f"{str(item['typewise_mentioned']).lower()} "
            f"(position {item['typewise_position'] or 'none'}) | "
            f"{str(item['typewise_cited']).lower()} | {item['citation_completeness']} | "
            f"{item['url_completeness']} | {str(item['capture_usable']).lower()} |"
        )
    lines.extend(["", "## Per-platform findings", ""])
    for item in observations:
        assert isinstance(item, dict)
        lines.extend([
            f"### {str(item['platform']).title()}",
            "",
            f"- Cited domains: {', '.join(item['cited_domains']) or 'none captured'}",
            f"- Review status: {item['review_status']}",
            f"- Missed visible canonical vendors: {', '.join(item['missed_visible_vendors']) or 'none'}",
            f"- False-positive canonical vendors: {', '.join(item['false_positive_vendors']) or 'none'}",
            f"- Validation errors: {'; '.join(item['validation_errors']) or 'none'}",
            f"- Audit warnings: {'; '.join(item['audit_warnings']) or 'none'}",
            "",
        ])
    batch_errors = audit["batch_errors"]
    assert isinstance(batch_errors, list)
    lines.extend(["## Batch errors", "", "; ".join(batch_errors) if batch_errors else "None.", ""])
    return "\n".join(lines)


def write_query_audit_outputs(
    audit: dict[str, object],
    output_dir: Path = OUTPUT_DIR,
) -> tuple[Path, Path]:
    """Write deterministic Markdown and JSON audit artifacts."""
    output_dir.mkdir(parents=True, exist_ok=True)
    query_id = str(audit["query_id"])
    json_path = output_dir / f"{query_id}_cross_platform_audit.json"
    markdown_path = output_dir / f"{query_id}_cross_platform_audit.md"
    json_path.write_text(json.dumps(audit, indent=2, sort_keys=True), encoding="utf-8")
    markdown_path.write_text(render_query_audit_markdown(audit), encoding="utf-8")
    return markdown_path, json_path


render_q001_audit_markdown = render_query_audit_markdown
write_q001_audit_outputs = write_query_audit_outputs


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit the normalized six-platform Q001 batch.")
    parser.add_argument("--input-dir", type=Path, default=ROOT / "research" / "raw")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--post-import", action="store_true", help="Verify the six stored Q001 observations against their retained captures.")
    args = parser.parse_args()
    prepared = prepare_q001_batch(args.input_dir, verify_imported=args.post_import)
    write_q001_audit_outputs(prepared.audit, args.output_dir)
    print(json.dumps(prepared.audit, indent=2))
    return 0 if prepared.audit["safe_to_import"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
