"""Claude Code finds the page and price, a person confirms. Invented data, no network."""

import json

import pytest

from sifarish import build_site, check, confirm, extract, found, review_extraction, storage, validate
from tests.test_checking import add_app_answers, app_checks, make_run, saved_checks, typing

SECRETS = ("18999", "18,999", "15,999", "15999", "17,999", "17999", "gemini", "gptoss", "matches", "differs")


def products(run_dir):
    saved = check.load_checks(extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl")
    return check.products_to_check(check.picks(run_dir)["picked"], saved)


def find_all(run_dir, price="20500", **more):
    for number in products(run_dir):
        found.save_found(run_dir, number, "1", ["https://shop.test/p"], "Shop", price, **more)


def run_confirm(run_dir, *replies):
    ask, prompts = typing(*replies)
    shown, opened = [], []
    confirm.confirm(run_dir, ask=ask, out=shown.append, open_page=opened.append)
    return "\n".join(shown + prompts), opened


def test_list_shows_no_price_and_no_source(tmp_path, capsys):
    run_dir = make_run(tmp_path)
    check.main(["--run", run_dir.name, "--list"], runs_dir=run_dir.parent)
    text = capsys.readouterr().out
    assert not any(secret in text for secret in SECRETS) and "2026-W01" not in text
    for number, rows in products(run_dir).items():
        assert f"{number} | {check.categories(run_dir)['S001']} | {rows[0]['product']}" in text
    # The number stays the same, and a product that was found leaves the list.
    find_all(run_dir)
    check.main(["--run", run_dir.name, "--list"], runs_dir=run_dir.parent)
    assert "0 products to look up" in capsys.readouterr().out


def test_nothing_counts_until_confirmed_and_prices_stay_hidden(tmp_path):
    run_dir = make_run(tmp_path)
    count = len(products(run_dir))
    assert count > 1
    find_all(run_dir)
    assert build_site.build(run_dir, tmp_path / "site")["claims"] == []

    text, opened = run_confirm(run_dir, "", "q")  # confirm one, then stop
    assert opened[0] == "https://shop.test/p" and f"{count} left" in text
    assert not any(secret in text for secret in SECRETS)
    assert len({r["name"] for r in saved_checks(run_dir)}) == 1

    text, _ = run_confirm(run_dir, *[""] * (count - 1))  # continues with the rest
    assert f"{count - 1} left" in text and f"{count} left" not in text
    assert "Result:" in text  # only now, when nothing is left
    records = saved_checks(run_dir)
    assert all(r["found_by"] == "claude_code" and r["confirmed_by"] == "person"
               and r["blind"] for r in records)
    assert not products(run_dir) and validate.check_checks(run_dir) == []
    assert len(build_site.build(run_dir, tmp_path / "site")["claims"]) == 4


def test_typed_price_wins_and_skip_comes_back(tmp_path):
    run_dir = make_run(tmp_path)
    count = len(products(run_dir))
    find_all(run_dir)
    text, _ = run_confirm(run_dir, "hello", "21,000", "", *["s"] * (count - 1))
    assert "Not understood" in text and "stay hidden" in text and "Result:" not in text
    first = saved_checks(run_dir)[0]
    assert [p["price"] for p in first["prices_seen"]] == [21000] and first["confirmed_by"] == "person"
    assert len(products(run_dir)) == count - 1
    # What was found is kept as it was.
    assert {p["price"] for r in found.load_found(run_dir).values() for p in r["prices_seen"]} == {20500}


def test_missing_price_must_be_typed(tmp_path):
    run_dir = make_run(tmp_path)
    find_all(run_dir, price="")
    text, _ = run_confirm(run_dir, "", "20000", "", "q")
    assert "please type the one on the page" in text
    assert saved_checks(run_dir)[0]["prices_seen"][0]["price"] == 20000


def test_every_size_on_the_page_is_saved_when_the_name_gives_none(tmp_path):
    """Size, weight, capacity and pack are treated like storage (docs/METHOD.md)."""
    run_dir = make_run(tmp_path)
    number, rows = next(iter(products(run_dir).items()))
    note = "599 is for 100 g, 399 is for 50 g."
    code = found.main(["--run", run_dir.name, "--number", number, "--status", "1", "--link",
                       "https://shop.test/cream", "--seller", "Shop", "--price", "599 ; 399", "--note", note],
                      runs_dir=run_dir.parent)
    saved = found.load_found(run_dir)[number]
    assert code == 0 and saved["note"] == note
    assert saved["prices_seen"] == [{"storage": None, "price": 599}, {"storage": None, "price": 399}]
    # Any version may match, and otherwise the nearest one is compared.
    for ai_price, result in ((599, "matches"), (400, "matches"), (480, "differs")):
        assert check.compare(ai_price, ai_price, None, check.SOLD, saved["prices_seen"])[0] == result
    assert check.compare(500, 500, None, check.SOLD, saved["prices_seen"]) == ("differs", -16.5)


def test_wrong_status_asks_the_usual_questions(tmp_path):
    run_dir = make_run(tmp_path)
    find_all(run_dir)
    run_confirm(run_dir, "n", "2", "https://shop.test/other", "Other", "", "y", "q")
    first = saved_checks(run_dir)[0]
    assert first["status"] == check.NOT_ON_SALE and first["found_by"] == "person"


def test_correct_prices_by_size():
    sizes = [{"storage": "128GB", "price": 100}, {"storage": "256GB", "price": 200}]
    typed = check.parse_prices("210 256GB")
    assert confirm.correct_prices(sizes, typed) == [sizes[0], {"storage": "256GB", "price": 210}]
    assert confirm.correct_prices(sizes, check.parse_prices("210")) is None
    assert confirm.correct_prices(sizes[:1], check.parse_prices("90")) == [{"storage": "128GB", "price": 90}]


def test_blind_is_recorded_correctly(tmp_path):
    seen = make_run(tmp_path / "seen")  # the finder saw a price by accident
    find_all(seen, blind=False)
    run_confirm(seen, *[""] * 4)
    assert saved_checks(seen) and not any(r["blind"] for r in saved_checks(seen))

    apps = make_run(tmp_path / "apps")  # the person copied the app answers first
    add_app_answers(apps, "2026-01-01T00:00:00+00:00")
    find_all(apps)
    run_confirm(apps, *[""] * 6)
    assert app_checks(apps) and not any(r["blind"] for r in app_checks(apps))
    others = [r for r in saved_checks(apps) if "/app_gemini/" not in r["claim_id"]]
    assert others and all(r["blind"] for r in others)


def test_claude_code_reading_keeps_claims_blind_and_out_of_the_accuracy(tmp_path):
    run_dir = make_run(tmp_path)
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "extraction_review.jsonl"
    for answer in extract.load_run_answers(run_dir):
        storage.append_answer(path, {
            "answer_id": answer["answer_id"], "time_utc": "2026-01-01", "verdict": "corrected",
            "correct": [c for c in extract.extract_run(run_dir)[1]
                        if c["answer_id"] == answer["answer_id"]][:1],
            "in_sample": True, "reader": extract.CLAUDE})
    assert extract.first_read(run_dir) == {}
    assert review_extraction.accuracy(run_dir)["answers"] == 0
    assert len(extract.current_claims(run_dir)[1]) == 4  # but the reading is used
    # A person can still review the same answers for the accuracy measure.
    ask, _ = typing("y", "q")
    review_extraction.review(run_dir, ask=ask, out=lambda line: None)
    assert review_extraction.accuracy(run_dir)["answers"] == 1
    assert json.loads(path.read_text(encoding="utf-8").splitlines()[-1])["reader"] == "person"


@pytest.mark.parametrize("status, links, seller, price, note", [
    ("1", [], "Shop", "20000", ""),
    ("3", ["https://a.test"], "Shop", "", "one link"),
    ("4", ["https://a.test", "https://b.test"], "", "", ""),
    ("5", [], "", "", ""),
    ("2", ["https://a.test"], "Shop", "20000", ""),
    ("1", ["shop.test"], "Shop", "20000 or 30000", "")])
def test_incomplete_finding_is_not_saved(tmp_path, status, links, seller, price, note):
    run_dir = make_run(tmp_path)
    with pytest.raises(SystemExit):
        found.save_found(run_dir, next(iter(products(run_dir))), status, links, seller, price, note)
    assert found.load_found(run_dir) == {}
