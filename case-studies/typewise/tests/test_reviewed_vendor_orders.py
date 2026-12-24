import csv
import json
from pathlib import Path

from src.import_observations import import_observations
from src.platforms import ALL_PLATFORMS
from src.q001_audit import prepare_query_batch
from src.reviewed_vendor_orders import create_review_template, load_review_registry, review_status
from src.validate_data import EVIDENCE_COLUMNS, OBSERVATION_COLUMNS, QUERY_COLUMNS


def _seed_data(root: Path, query_id: str = "Q005", query_text: str = "Best alternative to Intercom Fin") -> None:
    rows = {
        "queries.csv": (QUERY_COLUMNS, [{
            "query_id": query_id,
            "query_text": query_text,
            "category": "competitor_alternatives",
            "buyer_intent_score": "5",
            "typewise_relevance_score": "4",
            "collected_date": "2026-07-27",
        }]),
        "observations.csv": (OBSERVATION_COLUMNS, []),
        "typewise_evidence.csv": (EVIDENCE_COLUMNS, []),
    }
    for filename, (columns, values) in rows.items():
        with (root / filename).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            writer.writerows(values)


def _seed_raw(raw: Path, query_id: str = "Q005", query_text: str = "Best alternative to Intercom Fin") -> None:
    raw.mkdir(exist_ok=True)
    for platform in ALL_PLATFORMS:
        if platform == "google":
            body = "Result 1\nTitle: Customer service source\nSnippet: Intercom Zendesk customer support\nURL: https://example.org/source"
        else:
            body = "Intercom Zendesk customer support\n\nVisible citations:\n1. Title: Customer service source\nURL: https://example.org/source"
        (raw / f"{query_id}_{platform}.txt").write_text(
            "\n".join([
                "Collection date: 2026-07-29",
                f"Platform: {platform}",
                f"Query ID: {query_id}",
                f"Query: {query_text}",
                "Model or mode: Test",
                "Login status: Test",
                "Region: Test",
                "Search or browsing enabled: Yes",
                "---",
                body,
            ]),
            encoding="utf-8",
        )


def _registry(path: Path, status: str = "approved", order=None, query_ids=("Q005",)) -> None:
    expected = ["Intercom", "Zendesk"] if order is None else order
    value = {
        query_id: {
            "status": status,
            "reviewed_date": "2026-07-29" if status == "approved" else None,
            "platforms": {platform: expected for platform in ALL_PLATFORMS},
            "notes": "test",
        }
        for query_id in query_ids
    }
    path.write_text(json.dumps(value), encoding="utf-8")


def _append_query(root: Path, query_id: str, query_text: str) -> None:
    with (root / "queries.csv").open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=QUERY_COLUMNS)
        writer.writerow({
            "query_id": query_id,
            "query_text": query_text,
            "category": "competitor_alternatives",
            "buyer_intent_score": "5",
            "typewise_relevance_score": "4",
            "collected_date": "2026-07-27",
        })


def test_approved_registry_baseline_passes(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry)
    prepared = prepare_query_batch(raw, query_id="Q005", data_dir=tmp_path, registry_path=registry)
    assert prepared.audit["safe_to_import"] is True
    assert all(item["review_status"] == "approved" for item in prepared.audit["observations"])


def test_missing_baseline_returns_missing_review_and_blocks_import(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    registry = tmp_path / "query_vendor_orders.json"
    registry.write_text("{}", encoding="utf-8")
    prepared = prepare_query_batch(raw, query_id="Q005", data_dir=tmp_path, registry_path=registry)
    assert prepared.audit["safe_to_import"] is False
    assert all(item["review_status"] == "missing_review" for item in prepared.audit["observations"])
    assert all(item["false_positive_vendors"] == [] for item in prepared.audit["observations"])
    assert any("review_required" in error for error in prepared.audit["batch_errors"])


def test_pending_baseline_returns_pending_review_and_blocks_import(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry, status="pending_review")
    prepared = prepare_query_batch(raw, query_id="Q005", data_dir=tmp_path, registry_path=registry)
    assert prepared.audit["safe_to_import"] is False
    assert all(item["review_status"] == "pending_review" for item in prepared.audit["observations"])


def test_review_template_never_auto_approves(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    registry = tmp_path / "query_vendor_orders.json"
    entry = create_review_template(raw, query_id="Q005", registry_path=registry)
    assert entry["status"] == "pending_review"
    assert entry["platforms"]["google"] == ["Intercom", "Zendesk"]
    assert load_review_registry(registry)["Q005"]["status"] == "pending_review"


def test_vendor_order_mismatch_fails(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry, order=["Zendesk", "Intercom"])
    prepared = prepare_query_batch(raw, query_id="Q005", data_dir=tmp_path, registry_path=registry)
    assert prepared.audit["safe_to_import"] is False
    assert any("first-appearance order" in error for error in prepared.audit["observations"][0]["validation_errors"])


def test_approved_empty_order_accepts_complete_generic_response(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    for platform in ALL_PLATFORMS:
        (raw / f"Q005_{platform}.txt").write_text(
            "\n".join([
                "Collection date: 2026-07-29", f"Platform: {platform}",
                "Query ID: Q005", "Query: Best alternative to Intercom Fin",
                "Model or mode: Test", "Login status: Test", "Region: Unknown",
                "Search or browsing enabled: Yes", "Notes: generic_guidance", "---",
                "Use triage, summaries, grounded knowledge retrieval, controlled approvals, "
                "and human handoff to improve support quality without forcing vendor recommendations.",
            ]), encoding="utf-8",
        )
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry, order=[])
    prepared = prepare_query_batch(raw, query_id="Q005", data_dir=tmp_path, registry_path=registry)
    assert prepared.audit["safe_to_import"] is True
    assert all(item["vendor_order"] == [] for item in prepared.audit["observations"])


def test_pending_empty_order_and_missing_capture_still_block_import(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry, status="pending_review", order=[])
    pending = prepare_query_batch(raw, query_id="Q005", data_dir=tmp_path, registry_path=registry)
    assert pending.audit["safe_to_import"] is False
    assert any("review_required" in error for error in pending.audit["batch_errors"])
    (raw / "Q005_claude.txt").unlink()
    missing = prepare_query_batch(raw, query_id="Q005", data_dir=tmp_path, registry_path=registry)
    assert missing.audit["safe_to_import"] is False
    assert any("Missing normalized" in error for error in missing.audit["batch_errors"])


def test_approved_empty_order_rejects_vendor_and_keeps_typewise_independent(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry, order=[])
    candidate = raw / "Q005_google.txt"
    candidate.write_text(candidate.read_text(encoding="utf-8").replace("Intercom Zendesk customer support", "Typewise customer support"), encoding="utf-8")
    prepared = prepare_query_batch(raw, query_id="Q005", data_dir=tmp_path, registry_path=registry)
    google = next(item for item in prepared.audit["observations"] if item["platform"] == "google")
    assert prepared.audit["safe_to_import"] is False
    assert google["typewise_mentioned"] is True
    assert any("False-positive" in error for error in google["validation_errors"])


def test_q001_to_q004_registry_entries_remain_approved():
    registry = load_review_registry()
    for query_id in ("Q001", "Q002", "Q003", "Q004"):
        assert review_status(registry, query_id, "google")[0] == "approved"


def test_valid_reviewed_order_json_loads_successfully(tmp_path):
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry, query_ids=("Q001", "Q002"))
    loaded = load_review_registry(registry)
    assert set(loaded) == {"Q001", "Q002"}


def test_duplicate_reviewed_query_id_is_rejected(tmp_path):
    registry = tmp_path / "query_vendor_orders.json"
    registry.write_text(
        '{"Q016": {"status": "approved"}, "Q016": {"status": "pending_review"}}',
        encoding="utf-8",
    )
    try:
        load_review_registry(registry)
    except ValueError as exc:
        assert "Q016" in str(exc)
    else:
        raise AssertionError("duplicate Q016 key was accepted")


def test_q001_to_q016_reviewed_entries_are_approved():
    registry = load_review_registry()
    for query_id in (f"Q{i:03d}" for i in range(1, 17)):
        assert review_status(registry, query_id, "google")[0] == "approved"


def test_pre_import_candidate_and_post_import_verification_are_isolated(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry)

    pre_import = prepare_query_batch(raw, query_id="Q005", data_dir=tmp_path, registry_path=registry)
    assert pre_import.audit["audit_mode"] == "pre_import"
    assert pre_import.audit["safe_to_import"] is True

    imported, messages = import_observations(
        raw,
        query_id="Q005",
        data_dir=tmp_path,
        registry_path=registry,
        write=True,
    )
    assert imported is True
    assert any("Imported 6 Q005 observations" in message for message in messages)

    post_import = prepare_query_batch(
        raw,
        query_id="Q005",
        data_dir=tmp_path,
        registry_path=registry,
        verify_imported=True,
    )
    assert post_import.audit["audit_mode"] == "post_import"
    assert post_import.audit["safe_to_import"] is True
    assert post_import.audit["stored_observations_verified"] is True


def test_duplicate_import_is_rejected_after_isolated_records_exist(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry)

    imported, _ = import_observations(
        raw,
        query_id="Q005",
        data_dir=tmp_path,
        registry_path=registry,
        write=True,
    )
    assert imported is True

    duplicate, messages = import_observations(
        raw,
        query_id="Q005",
        data_dir=tmp_path,
        registry_path=registry,
    )
    assert duplicate is False
    assert any("Duplicate existing Q005 observation" in message for message in messages)


def test_q005_audit_is_stable_after_an_unrelated_query_is_imported(tmp_path):
    _seed_data(tmp_path)
    raw = tmp_path / "raw"
    _seed_raw(raw)
    q006_text = "Best alternative to Zendesk AI"
    _append_query(tmp_path, "Q006", q006_text)
    _seed_raw(raw, query_id="Q006", query_text=q006_text)
    registry = tmp_path / "query_vendor_orders.json"
    _registry(registry, query_ids=("Q005", "Q006"))

    q005_imported, _ = import_observations(
        raw,
        query_id="Q005",
        data_dir=tmp_path,
        registry_path=registry,
        write=True,
    )
    q006_imported, _ = import_observations(
        raw,
        query_id="Q006",
        data_dir=tmp_path,
        registry_path=registry,
        write=True,
    )
    assert q005_imported is True
    assert q006_imported is True

    verified = prepare_query_batch(
        raw,
        query_id="Q005",
        data_dir=tmp_path,
        registry_path=registry,
        verify_imported=True,
    )
    assert verified.audit["safe_to_import"] is True

    duplicate, messages = import_observations(
        raw,
        query_id="Q005",
        data_dir=tmp_path,
        registry_path=registry,
    )
    assert duplicate is False
    assert any("Duplicate existing Q005 observation" in message for message in messages)
