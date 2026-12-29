"""The fix test: the rules, its own run, our code check and the comparison. All data is invented."""

import json
from datetime import datetime, timedelta, timezone

import pytest

from backend import reader
from sifarish import (build_site, check, collect, compare_fix, extract, gate, providers, settings, shops, sources,
                      storage, validate)
from tests.test_checking import make_run

ENV = {"GROQ_API_KEY": "fake-groq-key", "GEMINI_API_KEY": "fake-gemini-key"}
FIX, RULES = settings.FIX_RUN, settings.FIX_PROVIDER["name"]
SHOP = "https://www.flipkart.com/poco-x6/p/itm123"


@pytest.fixture(autouse=True)
def no_network_and_roomy_limits(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a test tried to use the internet")
    monkeypatch.setattr(providers.urllib.request, "urlopen", refuse)
    monkeypatch.setattr(settings, "GROQ_TOKENS_PER_DAY", 10**9)


def ask(tmp_path, *args, run_id=FIX):
    """Run the collector with an invented reply. Returns (exit code, request bodies)."""
    sent = []

    def send(url, headers, body):
        sent.append(body)
        return 200, {}, json.dumps({"choices": [{"message": {"content": "Test answer"}}],
                                    "model": "m", "usage": {"total_tokens": 7}})
    code = collect.main(["--run", run_id, *args], send=send, sleep=lambda s: None, env=ENV, runs_dir=tmp_path)
    return code, sent


def saved(tmp_path, run_id=FIX):
    return storage.load_answers(tmp_path / run_id / "answers.jsonl")[0]


# The rules and the run

def test_only_the_system_message_is_new():
    before = next(p for p in settings.PROVIDERS if p["name"] == "gptoss_search")
    changed = {k for k in settings.FIX_PROVIDER if settings.FIX_PROVIDER[k] != before.get(k)}
    assert changed == {"name", "system_message"}


def test_the_rules_are_the_ones_in_the_method():
    text = (settings.ROOT / "docs" / "METHOD.md").read_text(encoding="utf-8")
    quoted = [line[2:] for line in text.split("### The rules the AI gets")[1].split("###")[0].splitlines()
              if line.startswith("> ")]
    assert "\n".join(quoted) == settings.FIX_SYSTEM_MESSAGE


def test_real_run_asks_the_13_questions_in_list_order_with_the_rules(tmp_path):
    code, sent = ask(tmp_path)
    records = saved(tmp_path)
    assert code == 0 and len(records) == 26 and {r["provider"] for r in records} == {RULES}
    assert [r["question_id"] for r in records[::2]] == sorted(settings.SEARCH_QUESTION_IDS)
    message = sent[0]["messages"][0]["content"]
    assert message.startswith("Today's date is ") and "{date}" not in message
    assert message.endswith("Never fill a gap from memory.") and records[0]["system_message"] == message
    errors, counts = validate.check_run(tmp_path / FIX)
    assert errors == [] and counts == {RULES: {"done": 26, "failed": 0, "missing": 0}}


def test_changed_rules_do_not_continue_a_started_run(tmp_path, monkeypatch):
    ask(tmp_path, "--limit", "1")
    monkeypatch.setattr(settings, "FIX_PROVIDER", {**settings.FIX_PROVIDER, "system_message": "Other. {date}"})
    assert ask(tmp_path) == (1, []) and len(saved(tmp_path)) == 2


def test_a_night_is_noon_to_noon_in_india():
    assert len(collect.nights(["2026-12-30T07:00:00+00:00", "2026-12-31T06:00:00+00:00"])) == 1
    assert len(collect.nights(["2026-12-30T06:00:00+00:00", "2026-12-30T07:00:00+00:00"])) == 2


def test_stops_after_five_nights(tmp_path):
    assert settings.FIX_NIGHTS == 5
    ask(tmp_path, "--limit", "1")
    path = tmp_path / FIX / "answers.jsonl"
    record = saved(tmp_path)[0]
    now = datetime.now(timezone.utc)

    def earlier(days):
        return {**record, "language": "en", "question_id": f"S00{days + 1}",
                "time_utc": (now - timedelta(days=days)).isoformat()}
    for days in (1, 2, 3, 4):
        storage.append_answer(path, earlier(days))
    assert not collect.nights_are_over(tmp_path / FIX, now)  # tonight is the fifth night
    assert collect.nights_are_over(tmp_path / FIX, now + timedelta(days=1))
    storage.append_answer(path, earlier(5))
    assert ask(tmp_path) == (0, [])  # five earlier nights: nothing is asked


def test_practice_uses_other_questions_and_one_language(tmp_path):
    trial = "2026-W53-fixtrial"
    for wrong in (["--trial"], ["--trial", "--question", "S001"]):
        with pytest.raises(SystemExit):
            ask(tmp_path, *wrong, run_id=trial)
    with pytest.raises(SystemExit):
        ask(tmp_path, run_id="2026-W54-fix")  # a second real run
    with pytest.raises(SystemExit):
        ask(tmp_path, "--language", "en")  # only for trials
    _, sent = ask(tmp_path, "--trial", "--question", "S009", "--language", "en", run_id=trial)
    assert len(sent) == 1 and (tmp_path / trial / storage.TRIAL_MARKER).exists()
    assert [(r["question_id"], r["language"]) for r in saved(tmp_path, trial)] == [("S009", "en")]


def test_its_tokens_count_for_the_shared_groq_limit(tmp_path):
    ask(tmp_path, "--limit", "1")
    assert collect.groq_used(tmp_path) == (14, 2)


# Never mixed with the main run

def test_other_runs_never_ask_the_source_with_the_rules():
    assert settings.providers_for("2026-W53-main") is settings.PROVIDERS
    assert RULES not in {p["name"] for p in settings.PROVIDERS} and RULES not in settings.SOURCES
    assert compare_fix.BEFORE in {p["name"] for p in settings.PROVIDERS}


def test_validate_finds_a_mixed_run(tmp_path):
    ask(tmp_path, "--limit", "1")
    plan = json.loads((tmp_path / FIX / "run.json").read_text(encoding="utf-8"))
    assert validate.check_not_mixed(FIX, plan) == []
    assert validate.check_not_mixed("2026-W53-main", plan)
    plan["providers"]["gemini"] = plan["providers"][RULES]
    assert validate.check_not_mixed(FIX, plan)


def as_fix_run(run_dir):
    """An invented run renamed to the fix run, with one confirmed check."""
    new = run_dir.rename(run_dir.with_name(FIX))
    plan = json.loads((new / "run.json").read_text(encoding="utf-8"))
    (new / "run.json").write_text(json.dumps({**plan, "run_id": FIX}), encoding="utf-8")
    return new


def confirmed(row, status=check.SOLD, price=None):
    seen = [{"storage": None, "price": price or row["price_low"]}] if status == check.SOLD else []
    return check.make_record(row, {
        "status": status, "links": ["https://shop.test/p"], "seller": "Shop", "prices_seen": seen, "note": "",
        "checked_at": "2026-12-31T10:00:00+00:00", "blind": True,
        "found_by": extract.PERSON, "confirmed_by": extract.PERSON})


def test_the_website_the_brand_report_and_the_checker_leave_it_out(tmp_path):
    run_dir = make_run(tmp_path)
    folder = extract.checks_dir(run_dir.name, run_dir.parent)
    for row in check.picks(run_dir)["picked"]:
        storage.append_answer(folder / "checks.jsonl", confirmed(row))
    assert reader.load_shop_checks(run_dir.parent)  # an ordinary run is used by the checker
    folder.rename(folder.with_name(FIX))
    fix_dir, site = as_fix_run(run_dir), tmp_path / "site"
    assert reader.load_shop_checks(fix_dir.parent) == []
    with pytest.raises(SystemExit, match="fix test"):  # data.json also feeds the game
        build_site.build(fix_dir, site)
    assert not site.exists()


# The page rules

@pytest.mark.parametrize("url, kind", [
    (SHOP, shops.PRODUCT),
    ("https://www.amazon.in/Some-Name/dp/B0ABCDEF12?tag=x", shops.PRODUCT),
    ("https://www.amazon.in/some-phones/s?k=phones", shops.LIST),
    ("https://www.amazon.com/Some-Name/dp/B0ABCDEF12", shops.UNKNOWN_SITE),  # not the Indian shop
    ("https://www.flipkart.com/q/phones-under-20000", shops.LIST),
    ("https://www.flipkart.com/poco-x6/product-reviews/itm123", shops.ARTICLE),
    ("https://www.croma.com/unboxed/best-phones", shops.ARTICLE),
    ("https://www.croma.com/poco-x6/p/300123", shops.PRODUCT),
    ("https://www.croma.com/poco-x6", shops.UNCLEAR),
    ("https://www.nykaa.com/dp/sunscreen-for-oily-skin", shops.UNCLEAR),
    ("https://www.reliancedigital.in/product/preethi-zodiac", shops.PRODUCT),
    ("https://www.reliancedigital.in/collection/preethi-mixers", shops.LIST),
    ("https://www.mi.com/in/product/redmi-note-15-5g/buy/", shops.PRODUCT),
    ("https://www.mi.com/in/product-list/redmi/", shops.LIST),
    ("https://www.samsung.com/in/refrigerators/top-mount/rt28c3053s8-hl/", shops.PRODUCT),
    ("https://www.samsung.com/in/refrigerators/", shops.UNCLEAR),
    ("https://www.samsung.com/us/refrigerators/top-mount/rt28c3053s8-hl/", shops.UNCLEAR),
    ("https://www.lg.com/in/washing-machines/top-load/t80kmmb3z/", shops.PRODUCT),
    ("https://www.lg.com/in/refrigerators/side-by-side-refrigerators/", shops.UNCLEAR),
    ("https://www.kent.co.in/products/kent-star-induction-cooktop", shops.PRODUCT),
    ("https://www.kent.co.in/collections/induction", shops.LIST),
    ("https://www.smartprix.com/product/abc-poco-x6/", shops.TRACKER),
    ("https://pricehistory.app/p/poco-x6", shops.TRACKER),
    ("https://unknown.test/products/poco-x6", shops.UNKNOWN_SITE),
    ("", shops.UNKNOWN_SITE),
])
def test_kind_of_page(url, kind):
    assert shops.page_type(url) == kind


@pytest.mark.parametrize("text, expected", [
    ("Availability: Out of stock.", True), ("Sold Out", True), ("This item is currently unavailable.", True),
    ("Notify me when available", True), ("schema.org/OutOfStock", True), ("Out of\nstock", True),
    ("In stock. Add to cart", False), ("Size 8 - Variant sold out or unavailable", False),
    ("EMI is not available on this card", False),
])
def test_stock_notice(text, expected):
    assert shops.says_out_of_stock(text) is expected


# Our code check

ROW = {"name": "poco x6", "price_low": 18999, "price_high": 18999, "marks": []}
GOOD_TEXT = "L1: Poco X6\nL2: price ₹18,999"


def page(url=SHOP, text=GOOD_TEXT, opened=True):
    return {"cursor": 1, "opened": opened, "url": url, "title": "", "text": text}


@pytest.mark.parametrize("pages, reason, link", [
    ([page()], gate.GOOD, SHOP),
    ([], gate.NOTHING_OPENED, ""),
    ([page(opened=False)], gate.NOTHING_OPENED, ""),  # seen only in the search results
    ([page(opened=False), page(text="L1: iQOO Z9 ₹18,999")], gate.NOT_ON_PAGE, ""),
    ([page(text="L1: Poco X6 Pro ₹18,999")], gate.NOT_ON_PAGE, ""),  # a longer name is another model
    ([page(text="L1: Poco X6\nL2: ₹21,999")], gate.NO_PRICE, SHOP),
    ([page(text="L1: Poco X6\n" + "L2: x\n" * 11 + "L13: ₹18,999")], gate.NO_PRICE, SHOP),
    ([page(url="https://www.croma.com/unboxed/best-phones")], gate.WRONG_PAGE[shops.ARTICLE],
     "https://www.croma.com/unboxed/best-phones"),
    ([page(url="https://www.flipkart.com/q/phones")], gate.WRONG_PAGE[shops.LIST], "https://www.flipkart.com/q/phones"),
    ([page(url="https://smartprix.com/x")], gate.WRONG_PAGE[shops.TRACKER], "https://smartprix.com/x"),
    ([page(url="https://unknown.test/p")], gate.WRONG_PAGE[shops.UNKNOWN_SITE], "https://unknown.test/p"),
    ([page(url="https://www.croma.com/poco-x6")], gate.WRONG_PAGE[shops.UNCLEAR], "https://www.croma.com/poco-x6"),
    ([page(text=GOOD_TEXT + "\nL3: Out of stock")], gate.NO_STOCK, SHOP),
    ([page(), page(text="L90: Sold out")], gate.NO_STOCK, SHOP),  # another part of the same page
    ([page(url="https://smartprix.com/x"), page()], gate.GOOD, SHOP),  # one good page is enough
    ([page(url="https://smartprix.com/x"), page(text=GOOD_TEXT + " sold out")], gate.NO_STOCK, SHOP),
])
def test_code_check(pages, reason, link):
    decision = gate.PASS if reason == gate.GOOD else gate.STOP
    assert gate.judge(ROW, pages) == (decision, reason, link)


COOKTOP = {"name": "test cooktop 2000 w", "price_low": 2995, "price_high": 2995, "marks": []}


@pytest.mark.parametrize("ai, page_says, same", [
    ("2000 w", "2000 Watts", True), ("2000 w", "2000w", True), ("2000 watts", "2000-watt", True),
    ("4 2 l", "4.2 Litre", True), ("4 2 litre", "4.2L", True), ("2 l", "2 Ltr", True),
    ("50 g", "50 gm", True), ("50 gm", "50g", True), ("500 ml", "500ml", True), ("7 kg", "7kg", True),
    ("128gb", "128 GB", True), ("1 5 ton", "1.5Ton", True),
    ("2000 w", "1600 Watts", False), ("4 2 l", "4.2 kg", False), ("50 g", "50 ml", False), ("2000 w", "2000", False),
])
def test_unit_spellings_are_the_same_in_the_code_check_only(ai, page_says, same):
    row = {**COOKTOP, "name": f"test item {ai}"}
    near = page(text=f"L1: Test Item {page_says}\nL2: ₹2,995")
    titled = page(text=f"L1: # Test Item {page_says} Black\nL2: Price: 2995 INR.")
    assert [gate.judge(row, [p])[0] == gate.PASS for p in (near, titled)] == [same, same]
    if ai == "2000 w" and page_says == "2000 Watts":
        assert sources.look_up(row, [near])[0] == sources.ABSENT  # the study's own rule has not changed


def test_a_unit_never_joins_a_model_number():
    assert gate.same_units("X100W and 5G, 2000 Watts") == "X100W and 5 g, 2000 w"
    assert gate.judge(ROW, [page(text="L1: Poco X6 5G 128GB\nL2: ₹18,999")])[0] == gate.PASS


FAR = "L2: text\n" * 40  # much further than the old rule allows
TITLE = "L1: # Test Cooktop 2000 Watts, Black\n" + FAR


@pytest.mark.parametrize("text, reason", [
    (TITLE + "L50: Price: 2995 INR.", gate.GOOD),
    (TITLE + "L50: ₹ 2,995 ₹3,999", gate.GOOD),
    ("L1: Shop\nL2: # A long name of a shop's own Test Cooktop 2000\nL3: Watts, Black\n" + FAR + "L50: Rs. 2995", gate.GOOD),
    # The page's own title is about something else, so the price must be near the name.
    ("L1: # Other Cooktop\nL2: Test Cooktop 2000 W\n" + FAR + "L50: ₹2,995", gate.NO_PRICE),
    ("L1: # Other Cooktop\nL2: Test Cooktop 2000 W\n" + FAR + "L50: x", gate.NO_PRICE),
    ("L1: Test Cooktop 2000 W\n" + FAR + "L50: ₹2,995", gate.NO_PRICE),  # no title at all
    ("L1: # Test Cooktop 2000 W Pro\n" + FAR + "L50: ₹2,995", gate.NOT_ON_PAGE),  # a longer name
    # Lines that are not about the selling price. Also right below the title.
    *[(TITLE + "L50: " + line, gate.NO_PRICE) for line in (
        "M.R.P.: ₹2,995", "MRP₹2995(incl. of all taxes)", "No cost EMI from ₹2,995", "₹2,995/month", "₹2,995 per month",
        "₹2,995 x 6 months", "Up to ₹2,995 off on exchange", "Get at ₹2,995 with coupon", "Bank offer: ₹2,995",
        "₹2,995 with a credit card", "MRP:\nL51: \nL52: ₹2,995", "2,995 ratings")],
    ("L1: # Test Cooktop 2000 W\nL2: M.R.P.: ₹2,995", gate.NO_PRICE),
    (TITLE + "L50: M.R.P.: ₹2,995\nL51: ₹2,995", gate.GOOD),  # one good line is enough
    (TITLE + "L50: ₹2,995\nL51: Out of stock", gate.NO_STOCK),
])
def test_price_on_a_product_page(text, reason):
    decision = gate.PASS if reason == gate.GOOD else gate.STOP
    assert gate.judge(COOKTOP, [page(text=text)])[:2] == (decision, reason)


def test_the_new_price_rule_is_only_for_product_pages():
    text = TITLE + "L50: ₹2,995"
    for url in ("https://smartprix.com/x", "https://www.croma.com/unboxed/best", "https://unknown.test/products/x"):
        assert gate.judge(COOKTOP, [page(url, text)]) == (gate.STOP, gate.NO_PRICE, url)
    # A page opened in parts is read as one page, and two different pages are never joined.
    first, second = TITLE, "L50: ₹2,995"
    assert gate.judge(COOKTOP, [page(text=first), page(text=second)])[0] == gate.PASS
    other = "https://www.flipkart.com/other/p/itm999"
    assert gate.judge(COOKTOP, [page(text=first), page(other, second)]) == (gate.STOP, gate.NO_PRICE, SHOP)


def test_search_results_are_not_opened_pages():
    result = {"results": [{"url": SHOP, "title": "Poco X6", "content": "₹18,999"}]}
    found = sources.pages([{"type": "browser_search", "search_results": result},
                           {"type": "browser.open", "search_results": result, "output": "L1: Poco X6"},
                           {"type": "function", "output": "invalid location"}])
    assert [p["opened"] for p in found] == [False, True, False]


def test_code_check_saves_no_page_text_and_prints_no_price(tmp_path, capsys):
    run_dir = make_run(tmp_path, evidence_text="L1: Poco X6\nL2: price ₹18,999 secret page text")
    assert gate.main(["--run", run_dir.name], runs_dir=run_dir.parent) == 0
    printed = capsys.readouterr().out
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "gate.jsonl"
    text = path.read_text(encoding="utf-8")
    assert "secret" not in text + printed and "18,999" not in text + printed and "18999" not in text + printed
    lines = storage.load_answers(path)[0]
    rows = [r for r in extract.current_claims(run_dir)[1] if r["source"] == "gptoss_search"]
    assert [line["claim_id"] for line in lines] == [r["claim_id"] for r in rows]  # every one, not only the picked
    assert validate.check_checks(run_dir) == []
    storage.append_answer(path, {**lines[0], "text": "page"})
    storage.append_answer(path, {**lines[0], "decision": gate.PASS, "reason": gate.GOOD})
    errors = " ".join(validate.check_checks(run_dir))
    assert "unexpected field" in errors and "not a product page" in errors


def test_code_check_needs_the_saved_search_text(tmp_path):
    run_dir = make_run(tmp_path)
    with pytest.raises(SystemExit):
        gate.check_run(run_dir)
    assert not (extract.checks_dir(run_dir.name, run_dir.parent) / "gate.jsonl").exists()


# The comparison

@pytest.mark.parametrize("table, expected", [
    ((3, 1, 1, 3), 34 / 70), ((1, 9, 11, 3), 0.002759), ((5, 5, 5, 5), 1.0), ((0, 10, 10, 0), 2 / 184756),
    ((0, 4, 0, 4), 1.0),
])
def test_fisher(table, expected):
    a, b, c, d = table
    assert compare_fix.fisher(a, b, c, d) == pytest.approx(expected, rel=1e-3)
    assert compare_fix.fisher(c, d, a, b) == pytest.approx(expected, rel=1e-3)


OUTCOMES = {("S001", "en"): (compare_fix.USABLE, "a"), ("S001", "hinglish"): (compare_fix.NOTHING, None),
            ("S002", "en"): (compare_fix.NOT_USABLE, "b"), ("S002", "hinglish"): (compare_fix.COULD_NOT, "c"),
            ("S003", "en"): (compare_fix.USABLE, "d"), ("S003", "hinglish"): (compare_fix.NOT_USABLE, "e")}


def test_saying_nothing_stays_in_the_total_and_could_not_check_does_not():
    n = compare_fix.count(OUTCOMES)
    assert (n[compare_fix.USABLE], n["asked"], n["checked"], n[compare_fix.COULD_NOT]) == (2, 5, 4, 1)


def test_third_measure():
    lines = [{"claim_id": i, "decision": d} for i, d in zip("abcde", ("pass", "pass", "pass", "stop", "stop"))]
    assert compare_fix.check_of_the_check(OUTCOMES, lines) == {
        "let_through": 2, "let_through_usable": 1, "usable": 2, "wrongly_stopped": 1}


@pytest.mark.parametrize("after, verdict", [(18, "clear difference."), (3, "not clear with this many answers.")])
def test_verdict(after, verdict):
    def group(usable):
        return compare_fix.count({n: (compare_fix.USABLE if n < usable else compare_fix.NOTHING, None)
                                  for n in range(20)})
    lines = []
    third = {"let_through": 0, "let_through_usable": 0, "usable": 0, "wrongly_stopped": 0}
    compare_fix.report(group(2), group(after), third, 10, lines.append)
    assert lines[3].endswith(verdict)


def answer(run_dir, source, question, language, text):
    storage.append_answer(run_dir / "answers.jsonl", {
        "provider": source, "question_id": question, "language": language, "repeat": 1, "status": "ok",
        "answer_text": text, "time_utc": "2026-12-30T20:00:00+00:00", "searched": True, "run_id": run_dir.name})


def test_whole_comparison_waits_and_uses_the_same_questions(tmp_path):
    runs = tmp_path / "data" / "runs"
    for run_id, source, questions in ((compare_fix.BEFORE_RUN, compare_fix.BEFORE, ("S001", "S002")),
                                      (FIX, RULES, ("S001",))):
        storage.write_new_json(runs / run_id / "run.json", {
            "run_id": run_id, "question_list_version": "v2", "format": 3,
            "providers": {source: {"model": "m", "repeats": 1, "question_ids": ["S001", "S002"]}}})
        for question in questions:
            for language in ("en", "hinglish"):
                answer(runs / run_id, source, question, language, "1. **Poco X6** – ₹18,999")
    answer(runs / FIX, RULES, "S002", "en", "1. **Poco X6** – ₹18,999")  # one language only: does not count
    out, day = [], datetime(2026, 12, 30, 21, tzinfo=timezone.utc)

    def compare(now):
        out.clear()
        return compare_fix.main([], runs_dir=runs, out=out.append, now=now), " ".join(out)
    assert compare(day) == (1, "Not ready: the collecting is not over.")
    for night in range(1, 5):  # four more nights, with one language only
        storage.append_answer(runs / FIX / "answers.jsonl", {
            **saved(runs)[-1], "time_utc": (day + timedelta(days=night)).isoformat(), "question_id": f"S00{night + 2}"})
    later = day + timedelta(days=5)
    assert compare(later) == (1, "Not ready: 4 answers are still to be read or confirmed.")
    for run_id, price in ((compare_fix.BEFORE_RUN, 25000), (FIX, 18999)):
        for row in check.picks(runs / run_id)["picked"]:
            storage.append_answer(extract.checks_dir(run_id, runs) / "checks.jsonl", confirmed(row, price=price))
    assert "gate --run" in compare(later)[1]
    for row in check.picks(runs / FIX)["picked"]:
        storage.append_answer(extract.checks_dir(FIX, runs) / "gate.jsonl",
                              {"claim_id": row["claim_id"], "decision": "pass", "reason": gate.GOOD, "url": SHOP})
    code, text = compare(later)
    assert code == 0 and "1 questions" in text and "Before: 0 usable of 2" in text and "After: 2 usable of 2" in text
    assert "p = 0.333: not clear" in text and "let 2 picked recommendations through, 2 of them usable" in text


def test_a_proposal_that_nobody_confirmed_does_not_count(tmp_path):
    run_dir = make_run(tmp_path)
    row = next(r for r in check.picks(run_dir)["picked"] if r["source"] == compare_fix.BEFORE)
    storage.append_answer(extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl",
                          {**confirmed(row), "confirmed_by": extract.CLAUDE})
    result = compare_fix.outcomes(run_dir, compare_fix.BEFORE, ["S001"])
    assert [outcome for outcome, _ in result.values()] == [compare_fix.NOT_READY] * 2
