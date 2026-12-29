"""The website's data file. No network."""

import json
import re

import pytest

from sifarish import build_site, check, compare_fix, extract, settings, sources, storage
from tests.make_sample_site import make
from tests.test_checking import SOLD_AT, make_run, typing


def finish_checks(run_dir):
    ask, _ = typing(*SOLD_AT * 4)
    check.check_claims(run_dir, ask=ask, out=lambda line: None)


def test_part_finished_run(tmp_path):
    run_dir = make_run(tmp_path)
    before = build_site.build(run_dir, tmp_path / "site")
    assert before["totals"]["questions_checked"] == 0 and before["totals"]["questions"] == 20
    assert before["opening"] is None and before["claims"] == []

    ask, _ = typing(*SOLD_AT, "q")
    check.check_claims(run_dir, ask=ask, out=lambda line: None)
    half = build_site.build(run_dir, tmp_path / "site")
    # Answers stay out until the question is finished, so the checker cannot see a price.
    if half["totals"]["questions_checked"] == 0:
        assert "18,999" not in json.dumps([q["answers"] for q in half["questions"]])

    finish_checks(run_dir)
    build_site.build(run_dir, tmp_path / "site")
    data = json.loads((tmp_path / "site" / "data.json").read_text(encoding="utf-8"))
    assert data["totals"]["questions_checked"] == 1 and data["totals"]["claims"] == 4
    assert data["sample"] is False and data["opening"] in {c["id"] for c in data["claims"]}
    assert len(next(q for q in data["questions"] if q["id"] == "S001")["answers"]) == 4


def test_answers_wait_until_every_check_of_the_question_is_done(tmp_path):
    run_dir = make_run(tmp_path)
    picked = check.picks(run_dir)["picked"]
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl"
    seen = {"status": check.SOLD, "links": ["https://shop.test"], "seller": "Shop", "note": "",
            "prices_seen": [{"storage": None, "price": 18999}], "checked_at": "2026-01-01T00:00:00+00:00",
            "blind": True, "found_by": "claude_code", "confirmed_by": "person"}
    for row in picked[:-1]:
        storage.append_answer(path, check.make_record(row, seen))
    # A line that no person confirmed is not used.
    storage.append_answer(path, check.make_record(picked[-1], {**seen, "confirmed_by": None}))
    data = build_site.build(run_dir, tmp_path / "site")
    assert len(data["claims"]) == 3 and all(q["answers"] == [] for q in data["questions"])


def test_not_in_the_source_is_shown_only_after_a_person_confirms_it(tmp_path):
    run_dir = make_run(tmp_path, evidence_text="L1: another product")
    finish_checks(run_dir)
    with_search = [r["claim_id"] for r in check.picks(run_dir)["picked"] if r["source"] == "gptoss_search"]
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "source_checks.jsonl"
    for claim_id in with_search:
        storage.append_answer(path, sources.make_line(claim_id, sources.ABSENT, None, "auto"))

    def on_page():
        claims = build_site.build(run_dir, tmp_path / "site")["claims"]
        return [c["id"] for c in claims if c["source_check"]], [c["id"] for c in claims if c["source_waiting"]]
    assert with_search and on_page() == ([], with_search)
    storage.append_answer(path, sources.make_line(with_search[0], sources.ABSENT, None, "hand"))
    assert on_page() == (with_search[:1], with_search[1:])
    storage.append_answer(path, sources.make_line(with_search[0], sources.SUPPORTED, None, "hand"))
    assert on_page() == (with_search[:1], with_search[1:])


def test_the_built_page_leaves_out_every_unconfirmed_source_result():
    data = json.loads((settings.SITE_DIR / "data.json").read_text(encoding="utf-8"))
    saved = sources.load_results(extract.checks_dir(data["run_id"], settings.RUNS_DIR) / "source_checks.jsonl")
    unconfirmed = {key for key, r in saved.items() if r["result"] == sources.ABSENT and r["method"] != "hand"}
    on_page = {c["id"] for c in data["claims"]}
    assert {c["id"] for c in data["claims"] if c["source_waiting"]} == unconfirmed & on_page
    assert all(not c["source_check"] for c in data["claims"] if c["id"] in unconfirmed)


def test_totals_and_price_used(tmp_path):
    run_dir = make_run(tmp_path)
    finish_checks(run_dir)
    data = build_site.build(run_dir, tmp_path / "site")
    measured = check.measure(check.load_checks(
        extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl").values())
    assert data["totals"]["usable"] == sum(m["usable"] for m in measured.values())
    assert data["totals"]["checked"] == sum(m["checked"] for m in measured.values())
    record = {"status": check.SOLD, "storage": None, "price_low": 100, "price_high": 100,
              "prices_seen": [{"storage": "128GB", "price": 90}, {"storage": "256GB", "price": 102}]}
    assert build_site.price_used(record)["price"] == 102
    assert build_site.price_used({**record, "status": check.NEVER_SOLD}) is None


@pytest.mark.parametrize("change", [
    {"sample": True}, {"extra": "Sample Phone A"}, {"extra": "https://example.com/x"}])
def test_real_build_stops_on_sample_data(change):
    clean = {"sample": False, "claims": []}
    build_site.stop_if_sample(clean, settings.SAMPLE_PATH)
    with pytest.raises(SystemExit, match="sample data"):
        build_site.stop_if_sample({**clean, **change}, settings.SAMPLE_PATH)


def test_sample_answer_in_a_run_writes_nothing(tmp_path):
    run_dir = make_run(tmp_path)
    storage.append_answer(run_dir / "app_answers.jsonl", {
        "question_id": "S001", "app": "gemini", "language": "en", "searched": "no",
        "answer_text": "**Sample Phone A** – ₹9,999", "time_utc": "2026-01-01"})
    finish_checks(run_dir)
    with pytest.raises(SystemExit, match="sample data"):
        build_site.build(run_dir, tmp_path / "site")
    assert not (tmp_path / "site" / "data.json").exists()


def test_trial_run_is_refused(tmp_path):
    run_dir = make_run(tmp_path)
    (run_dir / storage.TRIAL_MARKER).write_text("")
    with pytest.raises(SystemExit, match="trial"):
        build_site.build(run_dir, tmp_path / "site")


def test_sample_file_is_marked_and_invented():
    saved = json.loads((settings.SAMPLE_PATH).read_text(encoding="utf-8"))
    fresh = make()
    assert saved["sample"] is True and saved["claims"] == fresh["claims"]
    for c in saved["claims"]:
        assert c["product"].startswith("Sample ") and "example.com" in "".join(c["links"])


@pytest.mark.parametrize("page", ["index.html", "brand.html"])
def test_no_number_is_typed_into_the_page(page):
    html = (settings.SITE_DIR / page).read_text(encoding="utf-8")
    words = re.sub(r"<[^>]+>", " ", re.split(r"<body[^>]*>", html)[1])
    assert not re.search(r"(?<![A-Za-z])\d", words)  # "MediaNews4u" is a name


def test_ready_to_publish(tmp_path):
    run_dir, site = make_run(tmp_path), tmp_path / "site"
    ready = lambda: build_site.stop_unless_ready(run_dir.parent, site)
    with pytest.raises(SystemExit, match="missing"):
        ready()
    build_site.build(run_dir, site)
    assert ready()["run_id"] == run_dir.name
    finish_checks(run_dir)
    with pytest.raises(SystemExit, match="Build it again"):  # checks were added later
        ready()
    data = build_site.build(run_dir, site)
    assert ready()
    data["totals"]["usable"] += 1
    (site / "data.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SystemExit, match="Build it again"):
        ready()
    (site / "data.json").write_text(settings.SAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(SystemExit, match="sample data"):
        ready()
    (site / "data.json").write_text("{", encoding="utf-8")
    with pytest.raises(SystemExit, match="cannot be read"):
        ready()


def test_the_findings_in_the_readme_are_the_built_numbers():
    data = json.loads((settings.SITE_DIR / "data.json").read_text(encoding="utf-8"))
    readme = (settings.ROOT / "README.md").read_text(encoding="utf-8")
    searched = {c["question_id"] for c in data["claims"] if c["source"] == "gptoss_search"}

    def group(test):
        return [c for c in data["claims"] if test(c) and not c["left_out"]]

    def usable(claims):
        return f"{sum(c['usable'] for c in claims)} of {len(claims)}"

    def not_found(claims):
        return f"{sum(c['status'] == check.NO_SUCH for c in claims)} of {len(claims)}"
    t = data["totals"]
    off = group(lambda c: c["source"] == "gptoss" and c["question_id"] in searched)
    on = group(lambda c: c["source"] == "gptoss_search")
    assert t["questions_checked"] == t["questions"] == 20 and len(searched) == 13
    for text in (f"{t['usable']} of {t['checked']} recommendations", f"{t['left_out']} more could not be checked",
                 f"Gemini without search | {usable(group(lambda c: c['source'] == 'gemini'))} |",
                 f"GPT-OSS without search | {usable(group(lambda c: c['source'] == 'gptoss'))} |",
                 f"(13 of the 20 questions) | {usable(on)} |",
                 f"Without search, {not_found(off)} products", f"With search, it was {not_found(on)}.",
                 f"{usable(off)} recommendations was usable without search and {usable(on)} with it",
                 f"In English {usable(group(lambda c: c['language'] == 'en'))} were usable, "
                 f"in Hinglish {usable(group(lambda c: c['language'] == 'hinglish'))}.",
                 f"{t['blind']} of the {t['claims']} checks were blind"):
        assert text in readme, text
    p = [compare_fix.fisher(a, len(off) - a, b, len(on) - b) for a, b in (
        (sum(c["status"] == check.NO_SUCH for c in off), sum(c["status"] == check.NO_SUCH for c in on)),
        (sum(c["usable"] for c in off), sum(c["usable"] for c in on)))]
    assert p[0] < 0.001 and round(p[1], 2) == 0.10


def test_the_site_folder_has_no_sample_and_no_absolute_paths():
    for path in settings.SITE_DIR.rglob("*"):
        assert "sample" not in path.name.lower()
        if path.suffix in (".html", ".js", ".css"):
            text = path.read_text(encoding="utf-8")
            assert "?sample" not in text and "sample.json" not in text
            # The site lives in a folder of its address, so a path must not start with "/".
            assert not re.search(r"""(?:href|src)=["']/|url\(["']?/|(?:from|fetch\()\s*["']/""", text), path


def test_publishing_starts_only_by_hand_and_checks_first():
    text = (settings.ROOT / ".github/workflows/publish-site.yml").read_text(encoding="utf-8")
    triggers = text.split("\non:")[1].split("\npermissions:")[0]
    assert triggers.split() == ["workflow_dispatch:"]
    order = [text.index(x) for x in
             ("sifarish.validate", "build_site --check", "upload-pages-artifact", "deploy-pages")]
    assert order == sorted(order) and "continue-on-error" not in text
