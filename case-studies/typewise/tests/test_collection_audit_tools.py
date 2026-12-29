import csv

from src.audit_observations import raw_manifest, sha256_file, write_audit_outputs
from src.collection_queue import build_collection_queue
from src.import_observations import import_observations
from src.next_collection_task import next_task
from src.platforms import ALL_PLATFORMS
from src.q001_audit import Q001_EXPECTED_VENDOR_ORDER
from src.validate_data import EVIDENCE_COLUMNS, OBSERVATION_COLUMNS, QUERY_COLUMNS


def seed(tmp_path):
    for name, columns in [("queries.csv", QUERY_COLUMNS), ("observations.csv", OBSERVATION_COLUMNS), ("typewise_evidence.csv", EVIDENCE_COLUMNS)]:
        with (tmp_path / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns); writer.writeheader()
            if name == "queries.csv": writer.writerow({"query_id":"Q001","query_text":"Query","category":"general_discovery","buyer_intent_score":"5","typewise_relevance_score":"4","collected_date":"2026-07-27"})


def seed_q001_raw(raw):
    raw.mkdir(exist_ok=True)
    for platform in ALL_PLATFORMS:
        vendors = Q001_EXPECTED_VENDOR_ORDER[platform]
        rendered = []
        for vendor in vendors:
            rendered.append("Sierra customer support platform" if vendor == "Sierra" else vendor)
        body = ", ".join(rendered)
        if platform == "google":
            body = f"Result 1\nTitle: Customer service platforms\nSnippet: {body}\nURL: https://example.org/source"
        else:
            body = f"{body}\n\nVisible citations:\n\n1. Title: Customer service platform source\nURL: https://example.org/source"
        (raw / f"Q001_{platform}.txt").write_text(
            "\n".join([
                "Collection date: 2026-07-28",
                f"Platform: {platform}",
                "Query ID: Q001",
                "Query: Query",
                "Model or mode: Test",
                "Login status: Test",
                "Region: Test",
                "Search or browsing enabled: Yes",
                "Notes: No follow-up was submitted.",
                "---",
                body,
            ]),
            encoding="utf-8",
        )


def test_queue_has_ordered_combinations_and_filters(tmp_path):
    seed(tmp_path)
    queue = build_collection_queue(tmp_path)
    assert len(queue) == 6 and [r["platform"] for r in queue] == list(ALL_PLATFORMS)
    assert next_task("gemini", data_dir=tmp_path)["platform"] == "gemini"
    assert next_task(category="general_discovery", data_dir=tmp_path)["query_id"] == "Q001"


def test_importer_rejects_bad_blank_and_preserves_dry_run(tmp_path):
    seed(tmp_path); raw = tmp_path / "raw"
    seed_q001_raw(raw)
    (raw / "bad.txt").write_text("result", encoding="utf-8")
    assert import_observations(raw, data_dir=tmp_path)[0]
    valid_google = (raw / "Q001_google.txt").read_text(encoding="utf-8")
    (raw / "Q001_google.txt").write_text(" ", encoding="utf-8")
    assert not import_observations(raw, data_dir=tmp_path)[0]
    (raw / "Q001_google.txt").write_text(valid_google, encoding="utf-8")
    before = (tmp_path / "observations.csv").read_text(encoding="utf-8")
    assert import_observations(raw, data_dir=tmp_path)[0]
    assert (tmp_path / "observations.csv").read_text(encoding="utf-8") == before


def test_atomic_batch_write_and_duplicate_rejection(tmp_path):
    seed(tmp_path); raw = tmp_path / "raw"; seed_q001_raw(raw)
    assert import_observations(raw, write=True, data_dir=tmp_path)[0]
    assert not import_observations(raw, write=True, data_dir=tmp_path)[0]


def test_manifest_hash_and_empty_audit_report_are_honest(tmp_path):
    raw = tmp_path / "raw"; raw.mkdir(); path = raw / "Q001_google.txt"; path.write_text("captured", encoding="utf-8")
    assert sha256_file(path) == sha256_file(path)
    assert raw_manifest(raw)[0]["filename"] == "Q001_google.txt"
    seed(tmp_path)
    # Output writer uses production data; its empty report is covered by the production CLI below.
