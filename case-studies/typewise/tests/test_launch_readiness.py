import json

from src.final_reporting import build_final_analysis, write_final_outputs
from src.launch_readiness import ASSET_HTML, ASSET_MD, EXPERIMENT_JSON, build_launch_asset, build_rerun_plan, select_experiment, validate_launch_package


def test_launch_selection_uses_deterministic_top_rank() -> None:
    analysis = build_final_analysis()
    selected = select_experiment(analysis)
    assert (selected["opportunity_id"], selected["query_id"], selected["score"]) == ("OPP001", "Q003", 23)
    assert selected["matched_evidence_ids"] == ["E008", "E004", "E005"]


def test_launch_asset_has_verified_evidence_and_is_deterministic() -> None:
    analysis = build_final_analysis()
    selected_a, markdown_a, html_a = build_launch_asset(analysis)
    selected_b, markdown_b, html_b = build_launch_asset(analysis)
    assert selected_a == selected_b
    assert markdown_a == markdown_b and html_a == html_b
    assert all(token in markdown_a + html_a for token in ("E008", "E004", "E005"))
    assert "placeholder" not in (markdown_a + html_a).casefold()


def test_rerun_plan_is_pre_registered_and_isolated() -> None:
    analysis = build_final_analysis()
    selected, _, _ = build_launch_asset(analysis)
    plan, _ = build_rerun_plan(analysis, selected)
    assert plan["status"] == "pre_registered_not_executed"
    assert plan["query"] == {"query_id": "Q003", "query_text": "Enterprise customer service automation software"}
    assert [item["observation_id"] for item in plan["baseline_observations"]] == ["OBS013", "OBS014", "OBS015", "OBS016"]
    assert "do not overwrite" in plan["non_interference_rule"].casefold()


def test_generated_launch_package_passes_checks() -> None:
    assert ASSET_MD.exists() and ASSET_HTML.exists() and EXPERIMENT_JSON.exists()
    assert validate_launch_package() == []
    assert json.loads(EXPERIMENT_JSON.read_text(encoding="utf-8"))["opportunity_id"] == "OPP001"


def test_final_opportunities_compatibility_export(tmp_path) -> None:
    write_final_outputs(build_final_analysis(), tmp_path)
    assert (tmp_path / "final_opportunities.csv").read_bytes() == (tmp_path / "final_opportunity_backlog.csv").read_bytes()
