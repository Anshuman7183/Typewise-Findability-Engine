"""The counting rules of the brand report, with invented brands. No network."""

import json

import pytest

from sifarish import brands, build_site, check, claims, extract, settings, storage
from tests.test_checking import SOLD_AT, make_run, typing
from tests.test_site import finish_checks

INVENTED = {"Alfa": ["alfa", "al"], "Bravo": ["bravo", "bra vo"], "Charlie": ["charlie"]}
WHEN = "2026-01-01T06:00:00+00:00"


def answer(source, language, repeat, text, question="S001"):
    return {"answer_id": f"{source}/{question}/{language}/r{repeat}", "source": source, "question_id": question,
            "language": language, "repeat": repeat, "text": text, "time_utc": WHEN}


def make_report(answers, checked=(), question_ids=("S001",)):
    rows = [{"answer_id": a["answer_id"], "product": c["product"]}
            for a in answers for c in claims.read_answer(a["text"])[0]]
    questions = [{"id": q, "category": "Test", "text": {"en": "Which?", "hinglish": "Kaunsa?"}} for q in question_ids]
    return brands.report("test", questions, answers, rows, list(checked), WHEN, INVENTED)


def lines(*products):
    return "\n".join(f"- **{p}** – ₹{price:,}" for p, price in products)


ANSWERS = [
    answer("gemini", "en", 1, lines(("Alfa One", 1000), ("Alfa Two", 2000), ("Bravo X1", 3000))),
    answer("gemini", "hinglish", 1, lines(("Al One", 1100), ("Charlie Z", 900))),
    answer("gptoss", "en", 1, lines(("Bravo X1 5G", 3100), ("Delta Q", 500))),
    answer("gptoss", "hinglish", 1, lines(("Bra Vo X1", 3000), ("Bravo X1 4G", 2500))),
]


def bar(report, name, question=0):
    return next(b for b in report["questions"][question]["brands"] if b["name"] == name)


def page(report, name):
    return next(b for b in report["brands"] if b["name"] == name)


def test_a_brand_counts_once_per_answer():
    report = make_report(ANSWERS)
    alfa = bar(report, "Alfa")  # three products in two answers
    assert (alfa["total"], alfa["en"], alfa["hinglish"]) == (2, 1, 1)
    assert report["questions"][0]["answers"]["total"] == 4


def test_every_ai_and_language_is_apart():
    report = make_report(ANSWERS)
    assert bar(report, "Bravo")["sources"] == {"gemini": {"en": 1, "hinglish": 0}, "gptoss": {"en": 1, "hinglish": 1}}
    assert report["questions"][0]["answers"]["sources"]["gemini"] == {"en": 1, "hinglish": 1}


def test_order_is_by_answers_then_alphabet():
    assert [(b["name"], b["total"]) for b in make_report(ANSWERS)["questions"][0]["brands"]] == [
        ("Bravo", 3), ("Alfa", 2), ("Charlie", 1)]


def test_unknown_brand_is_listed_not_dropped():
    assert [(u["product"], u["total"]) for u in make_report(ANSWERS)["questions"][0]["unrecognised"]] == [("Delta Q", 1)]


def test_models_count_answers_and_4g_is_another_model():
    question, = page(make_report(ANSWERS), "Bravo")["questions"]
    assert {m["key"]: m["total"] for m in question["models"]} == {"bravo x1": 2, "bra vo x1": 1, "bravo x1 4g": 1}
    alfa, = page(make_report(ANSWERS), "Alfa")["questions"]
    assert {m["product"]: m["total"] for m in alfa["models"]} == {"Alfa One": 1, "Alfa Two": 1, "Al One": 1}


def test_brands_in_the_same_answers():
    question, = page(make_report(ANSWERS), "Alfa")["questions"]
    assert [(b["name"], b["total"]) for b in question["with"]] == [("Bravo", 1), ("Charlie", 1)]


def test_one_price_for_two_models_counts_for_the_brand_only():
    report = make_report([answer("gemini", "en", 1, "- **Alfa One / Alfa Two** – ₹1,000\n- **Bravo X1** – ₹3,000")])
    question, = page(report, "Alfa")["questions"]
    assert bar(report, "Alfa")["total"] == 1 and question["models"] == []
    assert question["without_own_price"] == ["Alfa One / Alfa Two"]


def test_questions_are_never_added_together():
    report = make_report([*ANSWERS, answer("gemini", "en", 1, lines(("Alfa One", 1000)), "S002")],
                         question_ids=("S001", "S002"))
    assert [bar(report, "Alfa", q)["total"] for q in (0, 1)] == [2, 1]
    assert [q["id"] for q in page(report, "Alfa")["questions"]] == ["S001", "S002"]
    assert set(page(report, "Alfa")) == {"id", "name", "questions", "joined", "checks", "checked"}  # no overall count


# ---- Names -------------------------------------------------------------------------------------

@pytest.mark.parametrize("product, brand", [
    ("Moto G85", "Motorola"), ("Motorola Edge 50", "Motorola"), ("Redmi Note 14", "Xiaomi"),
    ("Xiaomi Redmi Note 14", "Xiaomi"), ("Google Pixel 8a", "Google"), ("Pixel 8a", "Google"),
    ("Butter Fly Jet", "Butterfly"), ("Cadlec BlendCraft 750 W Mixer Grinder", "Cadlec"), ("Butterfly Jet", "Butterfly"), ("Poco X6", "POCO"), ("Xiaomi Poco X6", "POCO"),
    ("iQOO Z9", "iQOO"), ("CMF Phone 1", "CMF"), ("CMF by Nothing Phone 1", "CMF"), ("Nothing Phone (2a)", "Nothing"),
    ("Dot & Key Sunscreen", "Dot & Key"), ("Galaxy M35", "Samsung"), ("Unknown Thing 5", None), ("Motorway 5", None)])
def test_joined_names(product, brand):
    assert brands.brand_of(product) == brand


def test_the_list_covers_every_brand_the_reader_knows_and_ids_are_unique():
    for name in claims.BRANDS.split("|"):
        assert brands.brand_of(f"{name} 5"), name
    ids = [brands.brand_id(b) for b in brands.BRANDS]
    assert len(ids) == len(set(ids))
    names = [claims.clean_name(n) for own in brands.BRANDS.values() for n in own]
    assert len(names) == len(set(names))


def test_every_question_has_a_short_name():
    questions = storage.load_questions(settings.QUESTIONS_PATH)
    assert {q["question_id"] for q in questions} == set(settings.QUESTION_NAMES)
    for q in questions:  # the budget in the short name is the one in the question
        if q["language"] == "en" and "₹" in q["question_text"]:
            assert claims.amounts_in(settings.QUESTION_NAMES[q["question_id"]])[0][2] == claims.amounts_in(q["question_text"])[0][2]


# ---- Checks ------------------------------------------------------------------------------------

def checked(product, status=check.SOLD, result="matches", storage_size=None):
    return {"id": f"{product}{status}{result}", "product": product, "storage": storage_size, "question_id": "S001",
            "status": status, "result": result, "usable": status == check.SOLD and result == "matches"}


def test_check_results_are_counts_of_products():
    found = brands.checks_report([
        checked("Alfa One"), checked("Alfa Two", result="differs"), checked("Alfa 3", check.NOT_ON_SALE, "no current price"),
        checked("Alfa 4", check.COULD_NOT, "no current price")])
    assert (found["products"], found["could_not"], found["too_few"]) == (3, 1, True)
    assert found["results"] == [{"word": "usable", "count": 1}, {"word": "price differs", "count": 1},
                                {"word": "not on sale now", "count": 1}]
    assert brands.checks_report([])["products"] == 0


def test_one_product_checked_for_two_answers_is_one_product():
    same = brands.checks_report([checked("Alfa One"), checked("Alfa One")])
    mixed = brands.checks_report([checked("Alfa One"), checked("Alfa One", result="differs")])
    sizes = brands.checks_report([checked("Alfa One", storage_size="128GB"), checked("Alfa One", storage_size="256GB")])
    assert (same["products"], same["results"]) == (1, [{"word": "usable", "count": 1}])
    assert mixed["results"] == [{"word": "different results for different answers", "count": 1}]
    assert sizes["products"] == 2


def test_five_products_are_enough_to_drop_the_warning():
    assert brands.checks_report([checked(f"Alfa {n}") for n in range(4)])["too_few"] is True
    assert brands.checks_report([checked(f"Alfa {n}") for n in range(5)])["too_few"] is False


def test_checks_go_to_their_own_brand():
    report = make_report(ANSWERS, [checked("Alfa One"), checked("Bravo X1", result="differs"), checked("Delta Q")])
    assert [c["product"] for c in page(report, "Alfa")["checks"]] == ["Alfa One"]
    assert page(report, "Bravo")["checks"][0]["result_words"] == "price differs"


# ---- The saved file ----------------------------------------------------------------------------

def saved_report(tmp_path):
    return json.loads((tmp_path / "site" / "brands.json").read_text(encoding="utf-8"))


def test_no_ai_price_before_the_check(tmp_path):
    run_dir = make_run(tmp_path)
    prices = {str(p) for r in extract.current_claims(run_dir)[1] for p in (r["price_low"], r["price_high"])}
    build_site.build(run_dir, tmp_path / "site")
    report = saved_report(tmp_path)
    assert [q["id"] for q in report["questions"]] == ["S001"] and report["brands"]  # counted before it is checked
    text = json.dumps(report).replace(",", "")
    assert prices and not any(p in text for p in prices)
    ask, _ = typing(*SOLD_AT, "q")
    check.check_claims(run_dir, ask=ask, out=lambda line: None)
    build_site.build(run_dir, tmp_path / "site")
    shown = {(c["product"], c["storage"]) for b in saved_report(tmp_path)["brands"] for c in b["checks"]}
    done = extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl"
    assert shown == {(r["product"], r["storage"]) for r in check.load_checks(done).values()}


def test_only_questions_with_every_answer_saved(tmp_path):
    run_dir = make_run(tmp_path)
    lines_saved = (run_dir / "answers.jsonl").read_text(encoding="utf-8").splitlines(keepends=True)
    (run_dir / "answers.jsonl").write_text("".join(lines_saved[:-1]), encoding="utf-8")
    build_site.build(run_dir, tmp_path / "site")
    assert saved_report(tmp_path)["questions"] == [] and saved_report(tmp_path)["brands"] == []


def test_an_old_or_missing_brand_file_stops_publishing(tmp_path):
    run_dir, site = make_run(tmp_path), tmp_path / "site"
    build_site.build(run_dir, site)
    assert build_site.stop_unless_ready(run_dir.parent, site)
    report = saved_report(tmp_path)
    report["questions"][0]["brands"][0]["total"] += 1
    (site / "brands.json").write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(SystemExit, match="brands.json does not match"):
        build_site.stop_unless_ready(run_dir.parent, site)
    (site / "brands.json").unlink()
    with pytest.raises(SystemExit, match="brands.json is missing"):
        build_site.stop_unless_ready(run_dir.parent, site)


def test_the_saved_file_adds_up():
    """The real file: no count is above its number of answers, and the parts give the total."""
    data = json.loads((settings.SITE_DIR / "brands.json").read_text(encoding="utf-8"))
    for q in data["questions"]:
        for counts in (q["answers"], *q["brands"]):
            assert counts["total"] == counts["en"] + counts["hinglish"] == sum(
                n for s in counts["sources"].values() for n in s.values())
        for b in q["brands"]:
            assert 0 < b["total"] <= q["answers"]["total"]
    words = json.dumps(data).lower()
    assert "score" not in words and "market share" not in words


def test_models_for_the_live_checker():
    named = brands.models_named(make_report(ANSWERS))
    assert named["bravo x1"] == [{"question": settings.QUESTION_NAMES["S001"], "named": 2, "answers": 4}]
    assert named["delta q"][0]["named"] == 1  # also when the brand is not recognised
    assert brands.model_key("Bravo X1 5G") in named and brands.model_key("Bravo X1 Pro") not in named
