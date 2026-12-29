"""Our code check for the fix test: python -m sifarish.gate --run <id>

Reads the saved search text, without asking an AI. A recommendation passes only if a page the
AI opened has the product with its price, that page is a product page of a brand or an Indian
shop, and the page does not say it is out of stock. If the page's own title names the product,
the price may be anywhere on it; otherwise it must be near the name. The shop list and the page
rules are in shops.py. Writes data/checks/<id>/gate.jsonl again each time: pass or stop, the
reason and the link, never the page's text and never a price.
"""

import argparse
import json
import re
import sys
from collections import Counter

from . import claims, extract, settings, shops, sources, storage

PASS, STOP = "pass", "stop"
FIELDS = ("claim_id", "decision", "reason", "url")

GOOD = "the product and its price are on a shop's product page"
NOTHING_OPENED = "the AI opened no page"
NOT_ON_PAGE = "the name, as the AI wrote it, is not on a page the AI opened"
NO_PRICE = "the page the AI opened names the product, but this price is not where the rule looks for it"
NO_STOCK = "the page says something is out of stock or unavailable"
WRONG_PAGE = {kind: f"the page is {kind}" for kind in (
    shops.UNCLEAR, shops.UNKNOWN_SITE, shops.LIST, shops.TRACKER, shops.ARTICLE)}
REASONS = (GOOD, NO_STOCK, *WRONG_PAGE.values(), NO_PRICE, NOT_ON_PAGE, NOTHING_OPENED)

# "2000 W", "2000 Watts" and "2000w" are one spelling here. Only in this check, not in sources.py.
UNITS = {"w": "watts?", "l": "lit(?:re|er)s?|ltrs?", "g": "gms?|grams?", "ml": "mls?", "kg": "kgs?",
         "gb": "gbs?", "ton": "tons?"}
UNIT = re.compile(r"(?<!\w)(\d+(?:[.,]\d+)*)[ \t-]*(?:" + "|".join(
    f"(?P<{unit}>{unit}|{others})" for unit, others in UNITS.items()) + r")\b", re.I)

CURRENCY = re.compile(r"₹|\brs\b|\binr\b|\brupees?\b", re.I)
# A price on such a line is not the selling price.
OTHER_PRICE = re.compile(
    r"\bm\.?r\.?p\b|\bemi\b|\bmonthly\b|(?:/|\bper |\ba )\s*mo(?:nth)?\b|\bx ?\d+ months?\b|"
    r"\bexchange\b|\bcoupons?\b|(?<!power )\bbank\b|\b(?:credit|debit) cards?\b|\bcashback\b", re.I)


def same_units(text):
    """'2000 Watts' and '2000w' -> '2000 w'"""
    return UNIT.sub(lambda match: f"{match.group(1)} {match.lastgroup}", text)


def title_names_it(name, lines):
    """Is the product in the page's own title? That is the first line that starts with '# '.
    A long title goes on in the next line, but the name must start in the first."""
    for line, following in zip(lines, [*lines[1:], ""]):
        if line.startswith("# "):
            title = claims.clean_name(same_units(f"{line} {following}"))
            match = sources.name_pattern(name).search(title)
            return bool(match) and match.start() < len(claims.clean_name(same_units(line)))
    return False


def price_anywhere(lines, wanted):
    """Is the price on a line with a currency that is not about MRP, EMI, exchange or an offer?"""
    after_label = False  # "MRP:" can stand alone, with its price on the next line
    for line in filter(str.strip, lines):
        other = bool(OTHER_PRICE.search(line))
        if not other and not after_label and CURRENCY.search(line) and sources.has_price(line, wanted):
            return True
        after_label = other and not re.search(r"\d", line)
    return False


def on_the_page(row, url, parts):
    """The result for one opened page. A long page is opened in parts, which are read together."""
    row = {**row, "name": claims.clean_name(same_units(row["name"]))}
    lines = [sources.LINE_LABEL.sub("", line) for p in parts for line in p["text"].split("\n")]
    if shops.page_type(url) == shops.PRODUCT and title_names_it(row["name"], lines):
        found = price_anywhere(lines, {row["price_low"], row["price_high"]})
        return sources.SUPPORTED if found else sources.PRODUCT_ONLY
    return sources.look_up(row, [{**p, "text": same_units(p["text"])} for p in parts])[0]


def judge(row, found_pages):
    """(decision, reason, link) for one recommendation."""
    opened = {}
    for page in found_pages:
        if page["opened"]:
            opened.setdefault(page["url"], []).append(page)
    if not opened:
        return STOP, NOTHING_OPENED, ""
    tried = []
    for url, parts in opened.items():
        result, kind = on_the_page(row, url, parts), shops.page_type(url)
        if result == sources.ABSENT:
            continue
        if result == sources.PRODUCT_ONLY:
            tried.append((NO_PRICE, url))
        elif kind != shops.PRODUCT:
            tried.append((WRONG_PAGE[kind], url))
        elif shops.says_out_of_stock("\n".join(p["text"] for p in parts)):
            tried.append((NO_STOCK, url))
        else:
            return PASS, GOOD, url
    # If no page is good enough, give the reason of the page that came closest.
    return (STOP, *min(tried or [(NOT_ON_PAGE, "")], key=lambda t: REASONS.index(t[0])))


def check_run(run_dir):
    """One line for every recommendation in a search answer."""
    if not (run_dir / storage.EVIDENCE_FILE).exists():
        sys.exit("The saved search text is only on the computer that collected the answers.")
    answers, rows, needs_hand = extract.current_claims(run_dir)
    found = sources.evidence_by_answer(run_dir, answers)
    lines = [dict(zip(FIELDS, (r["claim_id"], *judge(r, found[r["answer_id"]]))))
             for r in rows if r["answer_id"] in found]
    folder = extract.checks_dir(run_dir.name, run_dir.parent)
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "gate.jsonl", "w", encoding="utf-8", newline="\n") as handle:
        handle.writelines(json.dumps(line, ensure_ascii=False) + "\n" for line in lines)
    return lines, sorted(needs_hand)


def main(argv=None, runs_dir=settings.RUNS_DIR):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True)
    lines, needs_hand = check_run(extract.run_folder(parser.parse_args(argv).run, runs_dir))
    passed = sum(line["decision"] == PASS for line in lines)
    print(f"{len(lines)} recommendations: {passed} pass, {len(lines) - passed} stopped.")
    for reason, count in Counter(l["reason"] for l in lines if l["decision"] == STOP).most_common():
        print(f"  {count} stopped: {reason}")
    if needs_hand:
        print(f"{len(needs_hand)} answers are still to be read, so more may follow.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
