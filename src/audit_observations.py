"""Non-mutating observation quality audit and raw-file integrity manifest."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path

from .capture_quality import assess_capture_quality
from .collection_queue import build_collection_queue
from .normalize_observation import extract_cited_domains, extract_urls
from .platforms import EXTENDED_PLATFORMS, PRIMARY_PLATFORMS
from .validate_data import DATA_DIR, ROOT, validate_all_datasets

OUTPUT_DIR = ROOT / "outputs"
AUDIT_COLUMNS = ["observation_id", "query_id", "platform", "severity", "check", "message"]
MANIFEST_COLUMNS = ["filename", "query_id", "platform", "sha256", "size_bytes", "modified_time", "import_status"]


def sha256_file(path: Path) -> str:
    """Return a deterministic SHA-256 digest for one retained raw file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_observations(data_dir: Path = DATA_DIR, raw_dir: Path | None = None) -> list[dict[str, str]]:
    """Return error, warning, and info findings without changing any observation."""
    results = validate_all_datasets(data_dir)
    findings = [{"observation_id": "", "query_id": "", "platform": "", "severity": "error", "check": "validation", "message": str(issue)} for result in results.values() for issue in result.errors]
    raw_dir = raw_dir or ROOT / "research" / "raw"
    for record in results["observations"].records:
        expected = raw_dir / f"{record.query_id}_{record.platform}.txt"
        if raw_dir.exists() and not expected.exists():
            findings.append({"observation_id": record.observation_id, "query_id": record.query_id, "platform": record.platform, "severity": "info", "check": "raw_file", "message": "Expected raw file is not retained."})
        if len(record.raw_result.strip()) < 40:
            findings.append({"observation_id": record.observation_id, "query_id": record.query_id, "platform": record.platform, "severity": "warning", "check": "raw_length", "message": "Raw result is suspiciously short."})
        if not record.vendors_mentioned:
            findings.append({"observation_id": record.observation_id, "query_id": record.query_id, "platform": record.platform, "severity": "warning", "check": "vendors", "message": "No vendors were extracted."})
        if extract_urls(record.raw_result) and not record.cited_domains:
            findings.append({"observation_id": record.observation_id, "query_id": record.query_id, "platform": record.platform, "severity": "warning", "check": "citation_domains", "message": "Raw text contains URLs but no cited domains."})
        expected_domains = extract_cited_domains(record.raw_result)
        if record.cited_domains != expected_domains:
            findings.append({"observation_id": record.observation_id, "query_id": record.query_id, "platform": record.platform, "severity": "error", "check": "cited_domains", "message": "Cited domains differ from deterministic extraction."})
        quality = assess_capture_quality(record.raw_result, record.platform)
        if not quality.capture_usable:
            findings.append({"observation_id": record.observation_id, "query_id": record.query_id, "platform": record.platform, "severity": "error", "check": "capture_usable", "message": "Raw result is blocked, verification-only, CAPTCHA, or otherwise unusable."})
        elif quality.url_completeness != "complete":
            findings.append({"observation_id": record.observation_id, "query_id": record.query_id, "platform": record.platform, "severity": "warning", "check": "url_completeness", "message": f"Source URL completeness is {quality.url_completeness}; a genuine response remains usable."})
    return findings


def raw_manifest(raw_dir: Path) -> list[dict[str, str]]:
    """Build integrity rows only for raw files actually present."""
    rows = []
    for path in sorted(raw_dir.glob("*.txt"), key=lambda item: item.name.casefold()) if raw_dir.exists() else []:
        parts = path.stem.split("_", 1)
        query_id, platform = (parts + [""])[:2] if len(parts) == 2 else ("", "")
        stat = path.stat()
        rows.append({"filename": path.name, "query_id": query_id, "platform": platform, "sha256": sha256_file(path), "size_bytes": str(stat.st_size), "modified_time": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"), "import_status": "retained"})
    return rows


def write_audit_outputs(raw_dir: Path = ROOT / "research" / "raw", output_dir: Path = OUTPUT_DIR) -> list[dict[str, str]]:
    """Write audit CSV/JSON, manifest, and collection summary Markdown."""
    output_dir.mkdir(parents=True, exist_ok=True)
    findings = audit_observations(raw_dir=raw_dir)
    manifest = raw_manifest(raw_dir)
    with (output_dir / "observation_quality_audit.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=AUDIT_COLUMNS); writer.writeheader(); writer.writerows(findings)
    summary = {"errors": sum(row["severity"] == "error" for row in findings), "warnings": sum(row["severity"] == "warning" for row in findings), "info": sum(row["severity"] == "info" for row in findings), "raw_files": len(manifest)}
    (output_dir / "observation_quality_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (output_dir / "raw_file_manifest.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_COLUMNS); writer.writeheader(); writer.writerows(manifest)
    queue = build_collection_queue()
    primary_rows = [row for row in queue if row["platform"] in PRIMARY_PLATFORMS]
    extended_rows = [row for row in queue if row["platform"] in EXTENDED_PLATFORMS]
    primary_collected = sum(row["collection_status"] == "collected" for row in primary_rows)
    extended_collected = sum(row["collection_status"] == "collected" for row in extended_rows)
    total_collected = primary_collected + extended_collected
    lines = ["# Collection Audit Report", "", f"- Primary completion: {primary_collected}/{len(primary_rows)}", f"- Extended completion: {extended_collected}/{len(extended_rows)}", f"- Total observations: {total_collected}", f"- Validation errors: {summary['errors']}", f"- Quality warnings: {summary['warnings']}", f"- Retained raw files: {len(manifest)}", ""]
    if not total_collected:
        lines.extend(["## Collection status", "", "Collection has not started. No visibility or opportunity conclusion can be drawn.", ""])
    lines.extend(["## Snapshot limitations", "", "Manual results are session-specific snapshots and may vary by time, geography, account, model, and product changes.", ""])
    next_row = next((row for row in primary_rows if row["collection_status"] == "not_collected"), None)
    if next_row:
        lines.extend(["## Recommended next task", "", f"{next_row['query_id']} on {next_row['platform']}: `{next_row['expected_filename']}`", ""])
    (output_dir / "collection_audit_report.md").write_text("\n".join(lines), encoding="utf-8")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit observations without modifying them.")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()
    findings = write_audit_outputs()
    if args.as_json:
        print(json.dumps(findings, indent=2))
    else:
        print(f"Audit findings: {len(findings)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
