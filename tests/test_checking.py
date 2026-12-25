"""Stage 2: reading claims, picking, checking and the source check. No network."""

import json
from datetime import datetime, timedelta, timezone

import pytest

from sifarish import (check, claims, extract, review_extraction, settings, sources, storage,
                      validate)


def read(text):
    found, needs_hand = claims.read_answer(text)
    return [(c["product"], c["price_low"], c["price_high"]) for c in found], needs_hand


@pytest.mark.parametrize("text, expected", [
    ("1. **CMF Phone 1** – ₹15,999 *(clean software)*", [("CMF Phone 1", 15999, 15999)]),
    ("**1. Samsung Galaxy M54 5G** – ₹19,990", [("Samsung Galaxy M54 5G", 19990, 19990)]),
    ("1. **Vivo V30** – Lagbhag ₹27,999 (selfie).", [("Vivo V30", 27999, 27999)]),
    ("1. **Pixel 7a** – ~₹29,999", [("Pixel 7a", 29999, 29999)]),
    ("- Poco X6 – Rs 18499", [("Poco X6", 18499, 18499)]),
    ("**Poco X6** ₹20\u202f000", [("Poco X6", 20000, 20000)]),
    ("**रेडमी / Redmi 13** लगभग ₹१७,९९९", None),
    ("**Redmi 13** लगभग ₹१७,९९९", [("Redmi 13", 17999, 17999)]),
    ("| Model | Price (₹) |\n|---|---|\n| iQOO Z9 | **₹\u00a019,998**【1†L3】 |",
     [("iQOO Z9", 19998, 19998)]),
    ("| # | मॉडल | अनुमानित कीमत (₹) |\n|--|--|--|\n| 1 | **Realme 12 Pro +** | **≈ 27,499** |",
     [("Realme 12 Pro+", 27499, 27499)]),
    ("| Model | Spec | Current price |\n|---|---|---|\n| Pixel 7a – 64 MP main | ₹28,499【1†L53】 |",
     [("Pixel 7a", 28499, 28499)]),  # a shifted row: two cells under three headings
    ("| Phone | Approx. ₹ |\n|---|---|\n| Xiaomi 13 Lite | ~ 29,500 |",
     [("Xiaomi 13 Lite", 29500, 29500)]),
    ("### 1. Best Display: **POCO X6 5G**\n* **Approx. Price:** ₹19,999 (with card offers)",
     [("POCO X6 5G", 19999, 19999)]),
    ("1. **Nothing Phone (2a)**\n   * **Price:** ₹23,999 - ₹25,999",
     [("Nothing Phone (2a)", 23999, 25999)]),
    ("1. **Moto G85**\n   * **Price:** ₹27,999 se ₹29,999", [("Moto G85", 27999, 29999)]),
    ("For cameras I would pick the Pixel 7a, which costs ₹28,999.", [("Pixel 7a", 28999, 28999)]),
])
def test_price_reader(text, expected):
    found, needs_hand = read(text)
    if expected is None:  # two models and one price
        assert found == [] and needs_hand
    else:
        assert found == expected and needs_hand is None


@pytest.mark.parametrize("text", [
    "**Best phones under ₹20,000**", "₹30,000 ke andar 3 phones:", "₹30 000 से नीचे",
    "**₹20,000 के भीतर**", "Extra ₹1,000-₹2,000 off", "sub-₹30 k segment",
    "64 MP camera, 5000 mAh, 8 GB + 128 GB",
])
def test_budgets_specs_and_discounts_are_not_prices(text):
    assert claims.prices_in(claims.plain(text)) == []


@pytest.mark.parametrize("text", [
    "1. **Vivo V30 / V30e** – ₹27,999",
    "The Galaxy M35 was ₹19,999 at launch but is now ₹15,999.",
    "₹15,999 mein CMF Phone 1 le lo.",
    "1. Nothing Phone (2a) - under ₹25,000",
    "| Feature | A |\n|---|---|\n| Price | ₹999 |",
    "Here are some phones: Realme GT, Poco X4.",
    "1. **iQOO Z9** – ₹17,999\nAlso consider the Poco X6 at 18,999.",
])
def test_unclear_answers_need_a_person(text):
    assert claims.read_answer(text)[1]


def test_storage_and_marks_are_kept():
    found, _ = claims.read_answer("**Poco X6** (8GB/256GB) – ₹18,999【2†L4-L9】")
    assert (found[0]["storage"], found[0]["marks"]) == ("256GB", [[2, 4, 9]])
    assert claims.clean_name("Realme 12 Pro+ 5G") == "realme 12 pro plus"


def test_every_trial_answer():
    """The rules were written on these answers, so this is not a measure of accuracy."""
    flagged, total = {}, 0
    for run in ("2026-W52", "2026-W52-trial2", "2026-W52-trial3"):
        answers, rows, needs_hand = extract.extract_run(settings.RUNS_DIR / run)
        total += len(answers)
        flagged.update(needs_hand)
        assert all(r["price_low"] >= 13000 and r["product"] for r in rows)
    assert (total, len(flagged)) == (47, 7)
    assert sum("cloudflare" in a for a in flagged) == 6


# A small made-up run: two sources, one question, both languages.

ANSWER = "1. **Poco X6** (256GB) – ₹18,999\n2. **CMF Phone 1** – ₹15,999\n3. **iQOO Z9** – ₹17,999"


def make_run(tmp_path, evidence_text=None):
    run_dir = tmp_path / "data" / "runs" / "2026-W01"
    source = {"model": "m", "repeats": 1}
    storage.write_new_json(run_dir / "run.json", {
        "run_id": "2026-W01", "question_list_version": "v2", "format": 3,
        "providers": {"gemini": source, "gptoss_search": {**source, "question_ids": ["S001"]}}})
    for provider in ("gemini", "gptoss_search"):
        for language in ("en", "hinglish"):
            record = {"provider": provider, "question_id": "S001", "language": language,
                      "repeat": 1, "status": "ok", "answer_text": ANSWER, "time_utc": "t",
                      "searched": provider == "gptoss_search"}
            storage.append_answer(run_dir / "answers.jsonl", record)
            if evidence_text is not None and record["searched"]:
                tool = {"type": "browser.open", "output": evidence_text,
                        "search_results": {"results": [{"url": "https://x.test/p", "title": "List"}]}}
                storage.append_answer(run_dir / storage.EVIDENCE_FILE, {
                    **{k: record[k] for k in
                       ("provider", "question_id", "language", "repeat", "time_utc")},
                    "executed_tools": [tool]})
    return run_dir


def typing(*replies):
    queue, seen = list(replies), []

    def ask(prompt):
        seen.append(prompt)
        if not queue:
            raise EOFError
        return queue.pop(0)
    return ask, seen


SOLD_AT = ["1", "https://shop.test/p", "Shop", "18999", "", "y"]


def saved_checks(run_dir):
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl"
    return storage.load_answers(path)[0]


def test_pick_is_fixed_and_two_per_source(tmp_path):
    rows = extract.current_claims(make_run(tmp_path))[1]
    first = check.pick(rows, ["S001"])
    assert first == check.pick(list(reversed(rows)), ["S001"])
    assert [sum(r["source"] == s for r in first) for s in ("gemini", "gptoss_search")] == [2, 2]
    assert check.pick(rows, []) == []


def test_only_complete_questions_and_needs_hand_waits(tmp_path):
    run_dir = make_run(tmp_path)
    assert check.complete_questions(run_dir) == ["S001"]
    storage.append_answer(run_dir / "answers.jsonl", {
        "provider": "gemini", "question_id": "S002", "language": "en", "repeat": 1,
        "status": "ok", "answer_text": "no prices here", "time_utc": "t"})
    assert check.complete_questions(run_dir) == ["S001"]


def test_price_and_source_stay_hidden_until_saved(tmp_path):
    run_dir = make_run(tmp_path)
    shown = []
    ask, prompts = typing("q")
    check.check_claims(run_dir, ask=ask, out=shown.append)
    text = "\n".join(shown + prompts)
    for secret in ("18999", "18,999", "15,999", "15999", "17,999", "gemini", "gptoss"):
        assert secret not in text
    assert saved_checks(run_dir) == []


def test_stop_and_continue_and_reuse(tmp_path):
    run_dir = make_run(tmp_path)
    ask, _ = typing(*SOLD_AT, "q")
    check.check_claims(run_dir, ask=ask, out=lambda line: None)
    assert len(saved_checks(run_dir)) >= 1
    ask, _ = typing(*SOLD_AT * 4)
    check.check_claims(run_dir, ask=ask, out=lambda line: None)
    records = saved_checks(run_dir)
    picked = check.pick(extract.current_claims(run_dir)[1], ["S001"])
    assert {r["claim_id"] for r in records} == {r["claim_id"] for r in picked}
    # 4 claims of at most 3 products: at least one is filled from an earlier check.
    assert any(r["reused_from"] for r in records)
    looked = [(r["name"], r["storage"]) for r in records if not r["reused_from"]]
    assert len(looked) == len(set(looked))
    assert validate.check_checks(run_dir) == []


def test_reuse_is_at_most_three_days_old():
    now = datetime.now(timezone.utc)
    row = {"claim_id": "new", "question_id": "S001", "name": "x", "storage": None}
    old = {**row, "claim_id": "old", "reused_from": None, "status": check.SOLD,
           "checked_at": (now - timedelta(days=2)).isoformat()}
    assert check.reusable(row, {"old": old}, now) == old
    assert check.reusable(row, {"old": old}, now + timedelta(days=2)) is None
    assert check.reusable(row, {"old": {**old, "status": check.COULD_NOT}}, now) is None
    assert check.reusable({**row, "question_id": "S002"}, {"old": old}, now) is None


@pytest.mark.parametrize("low, high, size, seen, expected", [
    (10500, 10500, None, [(None, 10000)], ("matches", 5.0)),
    (10501, 10501, None, [(None, 10000)], ("differs", 5.0)),
    (9400, 9400, None, [(None, 10000)], ("differs", -6.0)),
    (12000, 12000, None, [("128GB", 10000), ("256GB", 12100)], ("matches", -0.8)),
    (12000, 12000, "128GB", [("128GB", 10000), ("256GB", 12100)], ("differs", 20.0)),
    (12000, 12000, "512GB", [("128GB", 12000)], ("no current price", None)),
    (9000, 11000, None, [(None, 10000)], ("matches", 0.0)),
    (10000, 10000, None, [], ("no current price", None)),
])
def test_five_percent_rule(low, high, size, seen, expected):
    prices = [{"storage": s, "price": p} for s, p in seen]
    assert check.compare(low, high, size, check.SOLD, prices) == expected
    assert check.compare(low, high, size, check.NEVER_SOLD, prices)[0] == "no current price"


def test_no_such_product_needs_two_links_and_a_note():
    row = {"storage": None}
    ask, _ = typing("4", "https://a.test", "https://a.test", "https://b.test", "", "Not listed", "y")
    seen = check.ask_observation(row, ask, lambda line: None)
    assert seen["links"] == ["https://a.test", "https://b.test"] and seen["note"] == "Not listed"
    assert check.parse_prices("27,999 128GB ; 29 999 256 GB") == [
        {"storage": "128GB", "price": 27999}, {"storage": "256GB", "price": 29999}]
    assert check.parse_prices("27999 or 29999") is None


def test_correction_adds_a_line_and_keeps_the_old_one(tmp_path):
    run_dir = make_run(tmp_path)
    ask, _ = typing(*SOLD_AT, "q")
    check.check_claims(run_dir, ask=ask, out=lambda line: None)
    first = saved_checks(run_dir)[0]
    ask, _ = typing("2", "https://shop.test/q", "Shop", "", "y")
    check.check_claims(run_dir, redo=first["claim_id"], ask=ask, out=lambda line: None)
    lines = [r for r in saved_checks(run_dir) if r["claim_id"] == first["claim_id"]]
    assert lines[0] == first and lines[-1]["status"] == check.NOT_ON_SALE
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl"
    assert check.load_checks(path)[first["claim_id"]] == lines[-1]


def test_review_corrections_change_the_claims_not_the_answer(tmp_path):
    run_dir = make_run(tmp_path)
    before = (run_dir / "answers.jsonl").read_bytes()
    ask, _ = typing("y", "Poco X6 | 18999 | 256 gb", "CMF Phone 1 | 14999", "", "q")
    review_extraction.review(run_dir, ask=ask, out=lambda line: None)
    total = review_extraction.accuracy(run_dir)
    assert total == {"answers": 2, "flagged": 0, "products": 5, "names_right": 5,
                     "prices_right": 4, "extra": 1}
    assert len(extract.current_claims(run_dir)[1]) == 11
    assert (run_dir / "answers.jsonl").read_bytes() == before


def test_sample_is_fixed_and_spread():
    answers = [{"answer_id": f"{s}/{n}", "source": s, "language": "en"}
               for s in "abc" for n in range(40)]
    chosen = review_extraction.sample(answers)
    assert chosen == review_extraction.sample(answers[::-1]) and len(chosen) == 60
    assert [sum(a["source"] == s for a in chosen) for s in "abc"] == [20, 20, 20]


def test_source_check_and_hand_confirmation(tmp_path):
    text = "L1: Poco X6\nL2: price ₹18,999\n" + "L3: filler\n" * 20 + "L30: iQOO Z9 5,000 mAh"
    run_dir = make_run(tmp_path, evidence_text=text)
    folder = extract.checks_dir(run_dir.name, run_dir.parent)
    ask, prompts = typing()
    sources.check_sources(run_dir, ask=ask, out=lambda line: None)
    results = {r["claim_id"].split("/")[-2 if "256GB" in r["claim_id"] else -1]: r["result"]
               for r in sources.load_results(folder / "source_checks.jsonl").values()}
    assert results == {"poco-x6": sources.SUPPORTED, "iqoo-z9": sources.PRODUCT_ONLY,
                       "cmf-phone-1": sources.ABSENT}
    assert prompts == []  # no price is shown before the price checks are done
    assert "filler" not in (folder / "source_checks.jsonl").read_text(encoding="utf-8")

    ask, _ = typing(*SOLD_AT * 4)
    check.check_claims(run_dir, ask=ask, out=lambda line: None)
    ask, _ = typing("y", "y")
    sources.check_sources(run_dir, ask=ask, out=lambda line: None)
    hand = [r for r in storage.load_answers(folder / "source_checks.jsonl")[0]
            if r["method"] == "hand"]
    assert len(hand) == 2 and validate.check_checks(run_dir) == []
    assert sources.look_up({"name": "x", "price_low": 1, "price_high": 1, "marks": []}, [])[0] \
        == sources.COULD_NOT


def test_validate_finds_a_changed_result_and_page_text(tmp_path):
    run_dir = make_run(tmp_path)
    ask, _ = typing(*SOLD_AT, "q")
    check.check_claims(run_dir, ask=ask, out=lambda line: None)
    folder = extract.checks_dir(run_dir.name, run_dir.parent)
    record = saved_checks(run_dir)[0]
    wrong = {**record, "result": "differs" if record["result"] == "matches" else "matches"}
    storage.append_answer(folder / "checks.jsonl", wrong)
    storage.append_answer(folder / "source_checks.jsonl",
                          {**sources.make_line("a", "supported", None, "auto"), "text": "page"})
    errors = " ".join(validate.check_checks(run_dir))
    assert "does not follow" in errors and "unexpected field" in errors
