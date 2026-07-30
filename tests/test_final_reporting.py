from src.final_reporting import build_final_analysis, write_final_outputs


def test_final_analysis_uses_frozen_complete_dataset() -> None:
    analysis = build_final_analysis()
    assert analysis["dataset"] == {
        "queries": 20,
        "primary_observations": 80,
        "extended_observations": 40,
        "total_observations": 120,
        "collection_complete": True,
        "review_complete": True,
        "duplicate_observations": [],
    }
    assert len(analysis["evidence"]) == 10
    assert len(analysis["opportunities"]) == 16
    assert analysis["scopes"]["primary"]["summary"]["typewise_mention_rate"] == 0.15
    assert analysis["scopes"]["extended"]["summary"]["typewise_mention_rate"] == 0.0


def test_final_outputs_are_deterministic(tmp_path) -> None:
    analysis = build_final_analysis()
    write_final_outputs(analysis, tmp_path)
    before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    write_final_outputs(build_final_analysis(), tmp_path)
    after = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    assert before == after
    assert "final_executive_report.md" in before
    assert "final_analysis.json" in before
