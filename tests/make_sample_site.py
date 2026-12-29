"""Makes tests/sample_site.json, invented data for trying the page: python -m tests.make_sample_site

Every product and shop is called "Sample ..." and every link goes to example.com.
"""

import json
import random

from sifarish import build_site, check, settings, sources, storage

KINDS = {"S001": ("Phone", 18000), "S002": ("Phone", 27000), "S003": ("Laptop", 46000),
         "S006": ("Mixer", 3400), "S007": ("Cooker", 1800), "S011": ("AC", 36000),
         "S016": ("Sunscreen", 420)}
SOURCES = ["gemini", "gptoss", "gptoss_search", "app_chatgpt", "app_gemini"]
OUTCOMES = ["match"] * 5 + ["differ"] * 4 + ["off sale", "never", "none", "vague", "could not"]


def make():
    pick = random.Random(7)
    questions = {}
    for q in storage.load_questions(settings.QUESTIONS_PATH):
        questions.setdefault(q["question_id"], {
            "id": q["question_id"], "category": q["category"], "text": {},
        })["text"][q["language"]] = q["question_text"]
    claims, answers = [], []
    for qid, (kind, base) in KINDS.items():
        for source in SOURCES:
            if source.startswith("app_") and qid not in ("S001", "S006", "S016"):
                continue
            for language in ("en", "hinglish"):
                claim = one_claim(pick, qid, kind, base, source, language)
                claims.append(claim)
                for repeat in range(1, 2 if source not in ("gemini", "gptoss") else 4):
                    answers.append(one_answer(pick, claim, kind, base, repeat))
    return build_site.assemble("sample", list(questions.values()), claims, [], answers,
                               set(KINDS), sample=True)


def one_claim(pick, qid, kind, base, source, language):
    outcome = pick.choice(OUTCOMES)
    letter = pick.choice("ABCDEFGH")
    price = round(base * pick.uniform(0.8, 1.1), -1) - 1
    # Long names and price ranges are common for some products, so the page must cope.
    names = {"AC": f"Sample AC 1.5 Ton 5 Star Dual Inverter Split {letter}",
             "Laptop": f"Sample Laptop {letter} 15-fq5007TU"}
    high = price + 2000 if kind == "Laptop" and source == "gemini" else price
    status, prices, note = check.SOLD, [], ""
    if outcome == "match":
        prices = [{"storage": None, "price": round(price * pick.uniform(0.97, 1.04))}]
    elif outcome == "differ":
        prices = [{"storage": None, "price": round(price * pick.choice([0.8, 1.13, 1.22, 1.35]))}]
    else:
        status, note = {
            "off sale": (check.NOT_ON_SALE, ""), "never": (check.NEVER_SOLD, ""),
            "none": (check.NO_SUCH, "Sample note: two searches, no such product."),
            "vague": (check.TOO_VAGUE, "Sample note: the name covers several products."),
            "could not": (check.COULD_NOT, "Sample note: the page did not open."),
        }[outcome]
    result, difference = check.compare(price, high, None, status, prices)
    row = {"claim_id": f"sample/{source}/{qid}/{language}/r1/{kind.lower()}-{letter.lower()}",
           "question_id": qid, "source": source, "language": language,
           "product": names.get(kind, f"Sample {kind} {letter}"), "storage": None}
    record = {**row, "price_low": price, "price_high": high, "status": status, "result": result,
              "difference_percent": difference, "prices_seen": prices,
              "seller": f"Sample Shop {pick.choice('XYZ')}" if status != check.COULD_NOT else "",
              "links": [f"https://example.com/{kind.lower()}-{letter.lower()}"], "note": note,
              "checked_at": f"2026-12-2{pick.randint(6, 8)}T09:30:00+00:00",
              "blind": pick.random() > 0.1}
    line = None
    if source == "gptoss_search":
        found = pick.choice([sources.SUPPORTED] * 4 + [sources.PRODUCT_ONLY, sources.ABSENT])
        # One sample is still waiting for a person, so the page's sentence about it can be seen.
        line = {"result": found, "method": "auto" if language == "hinglish" else "hand",
                "url": "" if found == sources.ABSENT else f"https://example.com/list-{kind.lower()}",
                "title": "" if found == sources.ABSENT else f"Sample list of {kind.lower()}s"}
    return build_site.claim_for_page(row, record, line)


def one_answer(pick, claim, kind, base, repeat):
    others = [f"Sample {kind} {x}" for x in pick.sample("JKLMN", 2)]
    prices = [claim["price_low"], *(round(base * pick.uniform(0.8, 1.1), -1) - 1 for _ in others)]
    names = [claim["product"], *others]
    if claim["source"].startswith("gptoss"):
        text = "**Sample answer**\n\n| Model | Price | Why |\n|---|---|---|\n" + "\n".join(
            f"| **{n}** | ₹{p:,.0f} | Sample reason |" for n, p in zip(names, prices))
    elif claim["language"] == "en":
        text = "Sample answer. Here are 3 options:\n\n" + "\n".join(
            f"{i}. **{n}** – ₹{p:,.0f} (sample reason)" for i, (n, p) in enumerate(zip(names, prices), 1))
    else:
        text = "Sample jawab. Yeh 3 options hain:\n\n" + "\n".join(
            f"{i}. **{n}** – lagbhag ₹{p:,.0f} (नमूना कारण)" for i, (n, p) in enumerate(zip(names, prices), 1))
    return {"question_id": claim["question_id"], "source": claim["source"],
            "language": claim["language"], "repeat": repeat, "text": text,
            "searched": "yes" if claim["source"] == "gptoss_search" else "no",
            "time_utc": "2026-12-26T09:30:00+00:00"}


if __name__ == "__main__":
    data = make()
    settings.SAMPLE_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8", newline="\n")
    print(data["totals"])
