"""The brand report: which brands the AIs named, and what our checks found.

`build_site` saves it as site/brands.json. The counting rules are in docs/METHOD.md. The unit
is an answer: a brand counts once per answer, however many of its models are named.
"""

import re

from . import check, claims, settings

# The one list of brands. Every name after a brand is counted as that brand.
BRANDS = {
    "Samsung": ["samsung", "galaxy"], "Xiaomi": ["xiaomi", "redmi", "mi"], "POCO": ["poco"],
    "realme": ["realme"], "OnePlus": ["oneplus", "one plus"], "vivo": ["vivo"], "iQOO": ["iqoo"],
    "OPPO": ["oppo"], "Nothing": ["nothing"], "CMF": ["cmf"], "Motorola": ["motorola", "moto"],
    "Google": ["google", "pixel"], "Apple": ["apple", "iphone"], "Infinix": ["infinix"],
    "TECNO": ["tecno"], "Lava": ["lava"], "Nokia": ["nokia"], "HONOR": ["honor"], "itel": ["itel"],
    "Lenovo": ["lenovo"], "HP": ["hp"], "Dell": ["dell"], "ASUS": ["asus"], "Acer": ["acer"],
    "MSI": ["msi"], "Chuwi": ["chuwi"],
    "boAt": ["boat"], "Boult": ["boult", "goboult"], "Noise": ["noise"],
    "Fire-Boltt": ["fire boltt", "fireboltt"], "JBL": ["jbl"], "Sony": ["sony"],
    "Amazfit": ["amazfit"], "pTron": ["ptron"], "Oraimo": ["oraimo"], "Mivi": ["mivi"],
    "Fastrack": ["fastrack"], "Titan": ["titan"], "Skullcandy": ["skullcandy"],
    "Preethi": ["preethi"], "Bajaj": ["bajaj"], "Philips": ["philips"], "Prestige": ["prestige"],
    "Butterfly": ["butterfly", "butter fly"], "Sujata": ["sujata"], "Havells": ["havells"],
    "Crompton": ["crompton"], "Wonderchef": ["wonderchef"], "Panasonic": ["panasonic"],
    "Morphy Richards": ["morphy richards"], "INALSA": ["inalsa"], "Pigeon": ["pigeon"],
    "Usha": ["usha"], "Orient": ["orient"], "Atomberg": ["atomberg"], "Hawkins": ["hawkins"],
    "Lifelong": ["lifelong"], "Kenstar": ["kenstar"], "Cadlec": ["cadlec"], "Greenchef": ["greenchef", "green chef"],
    "AGARO": ["agaro"], "V-Guard": ["v guard", "vguard"], "Maharaja Whiteline": ["maharaja whiteline"],
    "Vidiem": ["vidiem"], "iBELL": ["ibell"], "KENT": ["kent"], "Eureka Forbes": ["eureka forbes", "aquaguard"],
    "Pureit": ["pureit"], "Livpure": ["livpure"], "AO Smith": ["ao smith", "a o smith"],
    "Racold": ["racold"], "LG": ["lg"], "Whirlpool": ["whirlpool"], "Godrej": ["godrej"],
    "Haier": ["haier"], "Voltas": ["voltas"], "Daikin": ["daikin"], "Blue Star": ["blue star"],
    "Bosch": ["bosch"], "IFB": ["ifb"], "Hitachi": ["hitachi"], "Lloyd": ["lloyd"],
    "Carrier": ["carrier"], "Coway": ["coway"], "Dyson": ["dyson"], "Honeywell": ["honeywell"],
    "PUMA": ["puma"], "adidas": ["adidas"], "Nike": ["nike"], "Campus": ["campus"], "Bata": ["bata"],
    "Sparx": ["sparx"], "ASICS": ["asics"], "Skechers": ["skechers"], "Red Tape": ["red tape", "redtape"],
    "Reebok": ["reebok"], "Decathlon": ["decathlon", "kalenji"],
    "Skybags": ["skybags"], "American Tourister": ["american tourister"], "Safari": ["safari"],
    "VIP": ["vip"], "Aristocrat": ["aristocrat"], "Mokobara": ["mokobara"], "Wildcraft": ["wildcraft"],
    "NIVEA": ["nivea"], "Minimalist": ["minimalist"], "Neutrogena": ["neutrogena"], "Lakmé": ["lakme", "lakmé"],
    "Dot & Key": ["dot key"], "The Derma Co": ["the derma co", "derma co"], "Aqualogica": ["aqualogica"],
    "Wild Stone": ["wild stone"], "Beardo": ["beardo"], "Ustraa": ["ustraa"], "Braun": ["braun"],
}
SHARED_PRICE = ("two models share one price: ", "table row with no price: ")
LANGUAGES = ("en", "hinglish")


# ---- Names -----------------------------------------------------------------------------------

def brand_of(product, brands=BRANDS):
    """The brand whose name comes first in the product's name, or None."""
    text = f" {claims.clean_name(product)} "
    found = [(text.find(f" {name} "), -len(name), brand)
             for brand, names in brands.items() for name in names if f" {name} " in text]
    return min(found)[2] if found else None


def brand_id(brand):
    """For the link: "Dot & Key" -> "dot-key"."""
    return "-".join(claims.clean_name(brand).split())


def same_name(name):
    """Two spellings of one product: "750 watt" and "750w", "samsung galaxy" and "galaxy"."""
    name = re.sub(r"\b(\d+) ?(?:watts?|w)\b", r"\1w", name).replace("butter fly", "butterfly")
    return re.sub(r"^(?:samsung (?=galaxy)|google (?=pixel)|motorola (?=moto\b))", "", name)


def model_key(product):
    """The same for two spellings of one model. The 4G version of a phone is another model."""
    is_4g = re.search(r"\b4 ?G\b", claims.plain(product), re.I)
    return same_name(claims.clean_name(product)) + (" 4g" if is_4g else "")


def spelling(products):
    """The most used spelling. If two are used equally often, the first in the alphabet."""
    return min(set(products), key=lambda p: (-products.count(p), p))


# ---- Counting --------------------------------------------------------------------------------

def count(answers, sources):
    """How many answers: in all, per language, and per AI and language."""
    def many(**want):
        return sum(all(a[key] == value for key, value in want.items()) for a in answers)
    return {"total": len(answers), **{lang: many(language=lang) for lang in LANGUAGES},
            "sources": {s: {lang: many(source=s, language=lang) for lang in LANGUAGES} for s in sources}}


def without_own_price(answer):
    """Items that are not a claim because they have no price of their own: "Vivo V30 / V30 Pro".
    The text is cut at 40 characters by the reader, so a second brand after that is missed."""
    reasons = (claims.read_answer(answer["text"])[1] or "").split("; ")
    return [r.removeprefix(start) for r in reasons for start in SHARED_PRICE if r.startswith(start)]


def question_report(answers, products, brands):
    """One question. `products` is {answer_id: names of the products it recommends}.
    Returns (what the page's bars show, {brand: details for its own page})."""
    sources = [s for s in settings.SOURCES if any(a["source"] == s for a in answers)]
    named, models, spellings, unknown, shared = {}, {}, {}, {}, {}
    for a in answers:
        for product in products[a["answer_id"]]:
            brand = brand_of(product, brands)
            if not brand:
                unknown.setdefault(model_key(product), []).append((a, product))
                continue
            named.setdefault(brand, {})[a["answer_id"]] = a       # once per answer
            key = (brand, model_key(product))
            models.setdefault(key, {})[a["answer_id"]] = a        # also once per answer
            spellings.setdefault(key, []).append(product)
        for item in without_own_price(a):
            for brand in {brand_of(part, brands) for part in re.split(r" / | or | ya | या ", item)} - {None}:
                named.setdefault(brand, {})[a["answer_id"]] = a
                shared.setdefault(brand, []).append(item)

    def counts(in_answers):
        return count(list(in_answers.values()), sources)

    order = sorted(named, key=lambda b: (-len(named[b]), b.lower()))
    bars = {
        "answers": count(answers, sources),
        "brands": [{"id": brand_id(b), "name": b, **counts(named[b])} for b in order],
        "unrecognised": sorted(({"key": key, "product": spelling([p for _, p in found]),
                                 "total": len({a["answer_id"] for a, _ in found})}
                                for key, found in unknown.items()), key=lambda u: u["product"].lower()),
    }
    details = {}
    for brand in order:
        own = [{"key": key, "product": spelling(spellings[b, key]), **counts(in_answers)}
               for (b, key), in_answers in models.items() if b == brand]
        together = [{"id": brand_id(b), "name": b, "total": len(named[b].keys() & named[brand].keys())}
                    for b in order if b != brand]
        details[brand] = {
            "models": sorted(own, key=lambda m: (-m["total"], m["product"].lower())),
            "with": sorted((t for t in together if t["total"]), key=lambda t: (-t["total"], t["name"].lower())),
            "without_own_price": sorted(shared.get(brand, [])),
        }
    return bars, details


# ---- What our checks found -------------------------------------------------------------------

def result_words(c):
    """The result of one check, in the words of the page."""
    if c["usable"]:
        return "usable"
    if c["result"] == "differs":
        return "price differs"
    return {check.SOLD: "no price shown", check.NOT_ON_SALE: "not on sale now",
            check.TOO_VAGUE: "name too vague"}.get(c["status"], c["status"])


def checks_report(rows):
    """Counts only. A product is one model in one storage size, also when it was checked for
    several answers. "Could not check" is not a checked product."""
    results = {}
    for c in rows:
        results.setdefault((model_key(c["product"]), c["storage"]), set()).add(result_words(c))
    words = []
    for found in results.values():
        found = found - {check.COULD_NOT} or found
        words.append(found.pop() if len(found) == 1 else "different results for different answers")
    checked = [w for w in words if w != check.COULD_NOT]
    order = ["usable", "price differs"]
    return {
        "products": len(checked), "could_not": len(words) - len(checked),
        "too_few": len(checked) < settings.MIN_CHECKS_FOR_BRAND,
        "results": [{"word": w, "count": checked.count(w)} for w in
                    sorted(set(checked), key=lambda w: (order.index(w) if w in order else len(order), w))],
    }


# ---- The whole file --------------------------------------------------------------------------

def report(run_id, questions, answers, rows, checked, built_at, brands=BRANDS):
    """`questions` are only those with every planned answer saved and read, `rows` the claims of
    their answers, and `checked` the confirmed checks as the page gets them. An AI's price is in
    the file only for a checked product."""
    products = {a["answer_id"]: [] for a in answers}
    for row in rows:
        if row["answer_id"] in products:
            products[row["answer_id"]].append(row["product"])
    ids = {q["id"] for q in questions}
    pages = {}
    shown = []
    for q in questions:
        own = [a for a in answers if a["question_id"] == q["id"]]
        bars, details = question_report(own, products, brands)
        dates = sorted(a["time_utc"] for a in own)
        shown.append({"id": q["id"], "name": settings.QUESTION_NAMES[q["id"]], "category": q["category"],
                      "text": q["text"], "first": dates[0], "last": dates[-1], **bars})
        for brand, detail in details.items():
            pages.setdefault(brand, []).append({"id": q["id"], **detail})
    result = []
    for brand in sorted(pages, key=str.lower):
        own_checks = [{**c, "result_words": result_words(c)} for c in checked
                      if c["question_id"] in ids and brand_of(c["product"], brands) == brand]
        result.append({
            "id": brand_id(brand), "name": brand, "questions": pages[brand],
            "joined": [n for n in brands[brand] if claims.clean_name(n) != claims.clean_name(brand)],
            "checks": sorted(own_checks, key=lambda c: (c["product"].lower(), c["id"])),
            "checked": checks_report(own_checks),
        })
    used = {a["source"] for a in answers}
    return {
        "sample": False, "run_id": run_id, "built_at": built_at,
        "rules": {"match_percent": settings.MATCH_PERCENT, "min_checks": settings.MIN_CHECKS_FOR_BRAND},
        "links": {"code": settings.REPO_URL, "data": f"{settings.REPO_URL}/tree/HEAD/data/runs",
                  "method": f"{settings.REPO_URL}/blob/HEAD/docs/METHOD.md"},
        "sources": {k: {"label": label, "model": model}
                    for k, (label, model) in settings.SOURCES.items() if k in used},
        "questions": shown, "brands": result,
    }


def models_named(data):
    """{model key: [{question, named, answers}]}, for the live checker."""
    found = {}
    for q in data["questions"]:
        own = [m for b in data["brands"] for part in b["questions"] if part["id"] == q["id"] for m in part["models"]]
        for m in own + q["unrecognised"]:
            found.setdefault(m["key"], []).append(
                {"question": q["name"], "named": m["total"], "answers": q["answers"]["total"]})
    return found
