"""Turn an answer into products and the facts we have about them.

Reading, comparing and naming are done by the study's own code in `sifarish`. This file only
tidies pasted text first, and puts the facts together.
"""

import json
import re

from sifarish import brands, build_site, check, claims, extract, settings, storage
from sifarish.brands import same_name

LONGEST_LINE = 600
TAG = re.compile(r"</?(?!br\b)[a-zA-Z][^<>]{0,300}>")

# A price without a rupee sign, right after a product's name: "at 19,999", "(~17k)", "- 19999".
# Short figures ("4k", "1080p"), units ("5,000 mAh") and years are not taken as prices.
BARE_PRICE = re.compile(
    r"(?:[ ,]{0,2}(?:\b(?:priced|price|costs?|mrp|at|for|is|around|about|approx\.?|lagbhag|only|just|ka|ki|hai)\b"
    r"|[@:(~≈=]|-(?= ))){1,4} ?"
    rf"(?P<figure>\d{{1,2}},(?:\d{{2}},)?\d{{3}}|\d{{2,3}}(?:\.\d)?k|\d{{4,6}})(?![\w,.]*\d)(?!\w)(?![ -]*{claims.UNIT})", re.I)
YEAR = re.compile(r"20[2-3]\d")
FIGURES = re.compile(r"(?<![\w.])\d{1,2},(?:\d{2},)?\d{3}(?!\d)|(?<![\w.])\d{2,3}k\b", re.I)
# Brand names are also used for parts and software: "Samsung Exynos 1380", "Sony IMX882".
NOT_A_PRODUCT = re.compile(
    r"\b(?:exynos|isocell|tensor|imx\w*|lyt\w*|gn\d|hp\d|jn\d|os|ui|ai|sensors?|chip|processor|warranty|service|cancell?(?:ation|ing))\b", re.I)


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


def with_rupee_signs(line):
    """"OnePlus Nord CE4 Lite at 19,999" -> "... at ₹19,999", only right after a known product."""
    done, start = "", 0
    for match in BARE_PRICE.finditer(line):
        figure = match.group("figure")
        before = re.sub(r"(?:\s*\([^()]*\)|(?<=\d)/\w+)\s*$", "", line[start:match.start()].replace("*", ""))
        named = claims.brand_names(before)
        if (named and claims.clean_name(before).endswith(claims.clean_name(named[-1]))
                and not YEAR.fullmatch(figure)):
            done += line[start:match.start("figure")] + "₹" + figure
            start = match.end()
    return done + line[start:]


def price_first(line):
    """"₹14,999: Samsung Galaxy M35 5G" -> the name first, if it is one price and one product."""
    amounts = claims.amounts_in(line)
    if len(amounts) != 1 or not amounts[0][4] or amounts[0][2] != amounts[0][3]:
        return line
    start, end = amounts[0][:2]
    rest = re.match(r"[\s*]*(?::|-|=|for(?: the| an?)?\b)[\s*]*(.+)", line[end:])
    if not rest or re.search(r"\w", claims.LIST_START.sub("", line[:start])):
        return line
    rest = rest.group(1).replace("*", "")
    named = claims.brand_names(rest)
    if len(named) != 1 or not claims.tidy_name(rest).startswith(named[0]):
        return line
    return f"- **{named[0]}** ({claims.storage_of(rest) or 'no size'}) - {line[start:end].strip('* ')}"


def prices_above(lines):
    """A list copied with each price above its product. Only if every price is followed by one."""
    kinds = []
    for number, line in enumerate(lines):
        if len(line) > 200:  # a price or a name is short
            continue
        amounts, bare = claims.amounts_in(line), line.replace("*", "").strip()
        if len(amounts) == 1 and amounts[0][4] and not re.search(r"[A-Za-z]{3}", bare):
            kinds.append(("price", number))
        elif not amounts and claims.looks_like_name(bare) and re.match(claims.BRAND, bare):
            kinds.append(("name", number))
    if len(kinds) % 2 or any(kind != ("price", "name")[i % 2] for i, (kind, _) in enumerate(kinds)):
        return lines
    lines = list(lines)
    for (_, price), (_, name) in zip(kinds[::2], kinds[1::2]):
        lines[name] = f"- **{lines[name].replace('*', '').strip()}** - {lines[price].strip('* ')}"
        lines[price] = ""
    return lines


def tidy(text):
    """Text copied from an app loses its Markdown. Tables arrive with tabs, and a "Price:" line
    is no longer tied to the product above it. This puts both back. It also makes a price
    readable that has no rupee sign or stands before its product."""
    lines = []
    for raw in prices_above(TAG.sub(" ", claims.plain(text)).splitlines()):
        if raw.strip().count("\t"):
            lines.append("| " + " | ".join(re.sub(r"\s+", " ", c).strip()[:200]
                                           for c in raw.strip().split("\t")[:12]) + " |")
            continue
        for line in shorter(raw):
            if not line.strip().startswith("|"):
                line = price_first(with_rupee_signs(line))
            start = re.sub(r"^[\s*]+", "", line)
            prices = claims.prices_in(start)
            if (prices and not re.match(r"\s|[-*•] ", line)
                    and (claims.LABEL.match(start) or prices[0][0] == 0)):
                name = name_above(lines)
                line = f"- **{name}** - {start}" if name else line
            lines.append(line)
    return "\n".join(lines)


# ---- Reading one answer --------------------------------------------------------------------

SHOWN = ("two models share one price", "table row with no price")


def in_words(reason):
    """Why something was left out, for a visitor."""
    kind, _, detail = reason.partition(": ")
    if kind == "two models share one price":
        return f"One price is given for two models, so we left it out: {detail}"
    if kind == "table row with no price":
        return f"No price is given for: {detail}"
    return "Part of this answer was not clear to our code, so a product or price may be missing."


def core(name):
    """A name without words that only follow it in a sentence: "cmf phone 1 best" -> "cmf phone 1"."""
    words = same_name(name).split()
    while len(words) > 1 and not (re.search(r"\d", words[-1]) or words[-1] in claims.MODEL_WORDS):
        words.pop()
    return " ".join(words)


def keys(product):
    """Every way a listed product may be named again: "HL7756/01 (750 W)" is also "HL7756"."""
    parts = [product, re.split(r"[(/]", product)[0], *re.findall(r"\(([^()]*)\)", product)]
    return {core(claims.clean_name(p)) for p in parts if claims.clean_name(p)}


def without_price(text, products, notes):
    """Products named in the text that have no price in our reading, so that none disappears
    without a word. We can recognise only a known brand, with a model number or with a figure
    right after the name."""
    seen = set().union(*(keys(p["product"]) for p in products))
    # Notes that already show the product's name to the visitor.
    noted = claims.clean_name(" ".join(n for n in notes if n.startswith(SHOWN)))
    flat = FIGURES.sub(" ¤ ", claims.PRICE.sub(" ¤ ", text.replace("*", "").replace("|", " , ")))
    missing = []
    for name in claims.brand_names(flat):
        key = core(claims.clean_name(name))
        if key in seen or key in noted or NOT_A_PRODUCT.search(name) or claims.is_two_models(name):
            continue
        if re.search(r"\d", key) or re.search(re.escape(name) + r"[\s(:@~=-]*¤", flat):
            seen.add(key)
            missing.append({"product": name, "name": same_name(claims.clean_name(name)), "storage": None,
                            "price": None, "two_prices": False})
    return missing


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
    missing = without_price(text, products, reasons)
    # If the answer gives prices, we may have missed this one. If it gives none, there is none.
    has_prices = bool(found) or any(claims.prices_in(x) or FIGURES.search(claims.PRICE.sub(" ", x)) for x in text.splitlines())
    products += [{**p, "unread": has_prices} for p in missing]
    if missing and not found:
        reasons = [r for r in reasons if r != "no product with a price was found"]
    # Two prices for a listed product are shown at the product, so they need no note.
    reasons = [r for r in reasons if not (r.startswith("two prices") and any(
        p["two_prices"] and p["product"][:40] in r for p in products))]
    return {"products": products, "notes": list(dict.fromkeys(map(in_words, reasons)))}


# ---- Facts about a product -----------------------------------------------------------------

def load_shop_checks(runs_dir=settings.RUNS_DIR):
    """Every check that a person confirmed. Trial runs and the fix test are left out."""
    saved = []
    for path in sorted((runs_dir.parent / "checks").glob("*/checks.jsonl")):
        run_id = path.parent.name
        if not settings.is_fix_run(run_id) and not (runs_dir / run_id / storage.TRIAL_MARKER).exists():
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


def load_study(site_dir=settings.SITE_DIR):
    """Every model named in the study's answers, from the brand report. Empty if there is none."""
    path = site_dir / "brands.json"
    return brands.models_named(json.loads(path.read_text(encoding="utf-8"))) if path.exists() else {}


def facts(readings, saved, study):
    """One entry per product and storage size, over one or more readings of answers."""
    products = {}
    for p in sorted((p for r in readings for p in r["products"]), key=lambda p: not p["price"]):
        # Without a price there is no size either, so it belongs to a tag of the same name.
        same = next((e for (name, _), e in products.items() if name == p["name"]), None)
        entry = same if same and not p["price"] else products.setdefault(
            (p["name"], p["storage"]), {**p, "prices": [], "unread": 0})
        if p["price"]:
            entry["prices"].append(p["price"])
            entry["two_prices"] = entry["two_prices"] or p["two_prices"]
        else:
            entry["unread"] += p["unread"]
    result = []
    for p in products.values():
        prices = p["prices"]
        result.append({
            "product": p["product"], "storage": p["storage"], "prices": prices,
            "price_low": min((low for low, _ in prices), default=None),
            "price_high": max((high for _, high in prices), default=None),
            "two_prices": p["two_prices"], "unread": p["unread"],  # answers whose price we missed
            "named_in": sum(any(q["name"] == p["name"] for q in r["products"]) for r in readings),
            "name_is": name_is(p, saved),
            "shop_check": shop_check(p, prices, saved),
            "in_study": study.get(brands.model_key(p["product"]), []),  # the exact model only
            "search_links": [{"label": label, "url": url}
                             for label, url in check.search_links(p["product"])],
        })
    return sorted(result, key=lambda p: -p["named_in"])
