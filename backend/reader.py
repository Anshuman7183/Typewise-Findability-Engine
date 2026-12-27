"""Turn an answer into products and the facts we have about them.

Reading, comparing and naming are done by the study's own code in `sifarish`. This file only
tidies pasted text first, and puts the facts together.
"""

import re

from sifarish import build_site, check, claims, extract, settings, storage

LONGEST_LINE = 600
TAG = re.compile(r"</?(?!br\b)[a-zA-Z][^<>]{0,300}>")


# ---- Tidying pasted text -------------------------------------------------------------------

def shorter(line):
    """Long runs of spaces and very long lines would make the reader slow."""
    start = re.match(r"\s{0,3}", line).group(0)
    line = start + re.sub(r"\s+", " ", line.strip())
    while len(line) > LONGEST_LINE:
        cut = max(line.rfind(". ", 0, LONGEST_LINE) + 1, 0) or line.rfind(" ", 0, LONGEST_LINE)
        cut = cut if cut > 0 else LONGEST_LINE
        yield line[:cut]
        line = line[cut:].lstrip()
    yield line


def name_above(lines):
    """The product line that a "Price:" line belongs to, looking up from the price."""
    for line in reversed([x for x in lines if x.strip()][-6:]):
        if claims.prices_in(line):
            return None
        text = re.sub(r"\*+", "", claims.LIST_START.sub("", line)).lstrip("# ").strip()
        named = claims.brand_names(text)
        if named and claims.tidy_name(text).startswith(named[0]) and claims.looks_like_name(text):
            return text
    return None


def tidy(text):
    """Text copied from an app loses its Markdown. Tables arrive with tabs, and a "Price:" line
    is no longer tied to the product above it. This puts both back."""
    lines = []
    for raw in TAG.sub(" ", claims.plain(text)).splitlines():
        if raw.strip().count("\t"):
            lines.append("| " + " | ".join(re.sub(r"\s+", " ", c).strip()[:200]
                                           for c in raw.strip().split("\t")[:12]) + " |")
            continue
        for line in shorter(raw):
            start = re.sub(r"^[\s*]+", "", line)
            prices = claims.prices_in(start)
            if (prices and not re.match(r"\s|[-*•] ", line)
                    and (claims.LABEL.match(start) or prices[0][0] == 0)):
                name = name_above(lines)
                line = f"- **{name}** - {start}" if name else line
            lines.append(line)
    return "\n".join(lines)


def same_name(name):
    """Two spellings of one product: "750 watt" and "750w", "samsung galaxy" and "galaxy"."""
    name = re.sub(r"\b(\d+) ?(?:watts?|w)\b", r"\1w", name)
    return re.sub(r"^(?:samsung (?=galaxy)|google (?=pixel)|motorola (?=moto\b))", "", name)


# ---- Reading one answer --------------------------------------------------------------------

def in_words(reason):
    """Why something was left out, for a visitor."""
    kind, _, detail = reason.partition(": ")
    if kind == "two models share one price":
        return f"One price is given for two models, so we left it out: {detail}"
    if kind == "table row with no price":
        return f"No price is given for: {detail}"
    return "Part of this answer was not clear to our code, so a product or price may be missing."


def read(text):
    """Returns {"products": [...], "notes": [...]}. Each product has its name and price."""
    text = tidy(text)
    found, reason = claims.read_answer(text)
    reasons = reason.split("; ") if reason else []
    products = [{
        "product": c["product"], "name": same_name(c["name"]), "storage": c["storage"],
        "price": [c["price_low"], c["price_high"]],
        # The answer contradicts itself. The study gives such an answer to a person to read.
        "two_prices": any(r.startswith("two prices") and c["product"][:40] in r for r in reasons),
    } for c in found]
    if not found:  # an answer that names products and gives no price
        for name in dict.fromkeys(claims.brand_names(re.sub(r"\*+", "", text))):
            if re.search(r"\d", name) and not claims.is_two_models(name):
                products.append({"product": name, "name": same_name(claims.clean_name(name)),
                                 "storage": None, "price": None, "two_prices": False})
        reasons = [r for r in reasons if r != "no product with a price was found"]
    # Two prices for a listed product are shown at the product, so they need no note.
    reasons = [r for r in reasons if not (r.startswith("two prices") and any(
        p["two_prices"] and p["product"][:40] in r for p in products))]
    return {"products": products, "notes": list(dict.fromkeys(map(in_words, reasons)))}


# ---- Facts about a product -----------------------------------------------------------------

def load_shop_checks(runs_dir=settings.RUNS_DIR):
    """Every check that a person confirmed. Trial runs are left out."""
    saved = []
    for path in sorted((runs_dir.parent / "checks").glob("*/checks.jsonl")):
        if not (runs_dir / path.parent.name / storage.TRIAL_MARKER).exists():
            saved += [{**r, "name": same_name(r["name"])} for r in check.load_checks(path).values()
                      if r.get("confirmed_by") == extract.PERSON and r["status"] != check.COULD_NOT]
    return saved


def same_product(row, product):
    """Our check of exactly this product and storage size, or None."""
    if row["name"] != product["name"]:
        return None
    if row["storage"] == product["storage"]:
        return row
    if row["storage"] is None:  # we looked at every version; use only this size
        seen = [p for p in row["prices_seen"] if p["storage"] == product["storage"]]
        if seen or row["status"] != check.SOLD:
            return {**row, "prices_seen": seen}
    return None


def shop_check(product, prices, saved):
    """What we saw in a shop, compared with each price the AI gave. With several prices the one
    furthest from the shop decides, so "matches" means that all of them match."""
    rows = [r for r in (same_product(r, product) for r in saved) if r]
    if not rows:
        return None
    row = max(rows, key=lambda r: r["checked_at"])
    results = [check.compare(low, high, product["storage"], row["status"], row["prices_seen"])
               for low, high in prices]
    result, difference = max(results, key=lambda r: abs(r[1] or 0), default=(None, None))
    low, high = prices[0] if prices else (0, 0)
    return {
        "status": row["status"], "shop": row["seller"], "links": row["links"],
        "checked_at": row["checked_at"], "result": result, "difference_percent": difference,
        "seen": build_site.price_used({**row, "storage": product["storage"],
                                       "price_low": low, "price_high": high}),
    }


def name_is(product, saved):
    """"exact", "too vague" or "not sure". The study's rule: a name is too vague when it covers
    clearly different products. Code can decide that only in the cases below."""
    looked_up = [r["status"] for r in saved if r["name"] == product["name"]]
    if looked_up:
        return "too vague" if check.TOO_VAGUE in looked_up else "exact"
    words = claims.BRAND.sub(" ", product["product"]).lower().split()
    if all(w in claims.MODEL_WORDS for w in words):  # only a brand or a series
        return "too vague"
    return "not sure"


def facts(readings, saved):
    """One entry per product and storage size, over one or more readings of answers."""
    products = {}
    for reading in readings:
        for p in reading["products"]:
            entry = products.setdefault((p["name"], p["storage"]), {**p, "prices": []})
            entry["two_prices"] = entry["two_prices"] or p["two_prices"]
            if p["price"]:
                entry["prices"].append(p["price"])
    result = []
    for p in products.values():
        prices = p["prices"]
        result.append({
            "product": p["product"], "storage": p["storage"], "prices": prices,
            "price_low": min((low for low, _ in prices), default=None),
            "price_high": max((high for _, high in prices), default=None),
            "two_prices": p["two_prices"],
            "named_in": sum(any(q["name"] == p["name"] for q in r["products"]) for r in readings),
            "name_is": name_is(p, saved),
            "shop_check": shop_check(p, prices, saved),
            "search_links": [{"label": label, "url": url}
                             for label, url in check.search_links(p["product"])],
        })
    return sorted(result, key=lambda p: -p["named_in"])
