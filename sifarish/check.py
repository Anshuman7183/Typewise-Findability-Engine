"""Check picked claims by hand: python -m sifarish.check --run <id>

The code picks the claims. You look each product up and type what you see. The AI's
price and which AI said it stay hidden until your answer is saved. Nothing is opened
or read from the web by this program. Results are added to data/checks/<id>/checks.jsonl.
"""

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus

from . import claims, extract, settings, storage
from .review_extraction import rank

STATUSES = {
    "1": "sold in India now",
    "2": "real but not on sale now",
    "3": "never sold in India",
    "4": "no such product found",
    "5": "could not check",
}
SOLD, NOT_ON_SALE, NEVER_SOLD, NO_SUCH, COULD_NOT = STATUSES.values()
OBSERVATION = ("status", "links", "seller", "prices_seen", "note", "checked_at")
BRAND_SITES = {
    "samsung": "samsung.com/in", "galaxy": "samsung.com/in", "pixel": "store.google.com",
    "google": "store.google.com", "redmi": "mi.com/in", "xiaomi": "mi.com/in",
    "poco": "po.co/in", "realme": "realme.com/in", "oneplus": "oneplus.in",
    "vivo": "vivo.com/in", "oppo": "oppo.com/in", "iqoo": "iqoo.com/in",
    "nothing": "nothing.tech", "cmf": "nothing.tech", "motorola": "motorola.in",
    "moto": "motorola.in", "apple": "apple.com/in", "iphone": "apple.com/in",
    "lenovo": "lenovo.com/in", "hp": "hp.com/in-en", "dell": "dell.com/en-in",
    "asus": "asus.com/in", "acer": "acer.com/in-en", "boat": "boat-lifestyle.com",
    "noise": "gonoise.com",
}


class Stop(Exception):
    pass


def search_links(product):
    """Links that open a search. Nothing is fetched."""
    words = claims.clean_name(product).split()
    site = next((BRAND_SITES[w] for w in words if w in BRAND_SITES), None)
    brand = f"site:{site} {product}" if site else f"{product} official India price"
    return [("Brand's site", "https://www.google.com/search?q=" + quote_plus(brand)),
            ("Amazon.in", "https://www.amazon.in/s?k=" + quote_plus(product)),
            ("Flipkart", "https://www.flipkart.com/search?q=" + quote_plus(product))]


def complete_questions(run_dir):
    """Question IDs for which every planned API answer is saved."""
    plan = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    questions = storage.load_questions(settings.QUESTION_LISTS[plan["question_list_version"]])
    records = storage.load_answers(run_dir / "answers.jsonl")[0]
    done = storage.done_keys(records)
    complete = []
    for qid in sorted({q["question_id"] for q in questions}):
        expected = [
            (name, qid, q["language"], repeat)
            for name, source in plan["providers"].items()
            if qid in (source.get("question_ids") or [qid])
            for q in questions if q["question_id"] == qid
            for repeat in range(1, source.get("repeats", plan.get("repeats", 0)) + 1)
        ]
        if expected and all(key in done for key in expected):
            complete.append(qid)
    return complete


def pick(rows, question_ids):
    """Each claim has a fixed random number. Per question and source, the lowest ones are
    picked, so nobody chooses and the pick does not change from one day to the next."""
    groups = {}
    for row in rows:
        if row["question_id"] in question_ids:
            groups.setdefault((row["question_id"], row["source"]), []).append(row)
    picked = [row for group in groups.values()
              for row in sorted(group, key=lambda r: rank(r["claim_id"]))
              [:settings.CLAIMS_PER_SOURCE]]
    return sorted(picked, key=lambda r: rank(r["claim_id"]))  # sources come out mixed


def compare(low, high, size, status, prices_seen):
    """('matches' | 'differs' | 'no current price', difference in percent).
    A claim with no storage size may match any version of the model."""
    seen = [p["price"] for p in prices_seen
            if not size or not p["storage"] or p["storage"] == size]
    if status != SOLD or not seen:
        return "no current price", None
    # The difference from the nearest end of the AI's price (or range), per price seen.
    differences = [100 * ((low - s if s < low else high - s if s > high else 0) / s) for s in seen]
    nearest = min(differences, key=abs)
    result = "matches" if abs(nearest) <= settings.MATCH_PERCENT else "differs"
    return result, round(nearest, 1)


def make_record(row, observation, reused_from=None):
    result, difference = compare(row["price_low"], row["price_high"], row["storage"],
                                 observation["status"], observation["prices_seen"])
    keep = ("claim_id", "question_id", "product", "name", "storage", "price_low", "price_high")
    return {**{key: row[key] for key in keep},
            **{key: observation[key] for key in OBSERVATION},
            "result": result, "difference_percent": difference, "reused_from": reused_from}


def load_checks(path):
    """The last line for a claim is the one that counts."""
    return {r["claim_id"]: r for r in storage.load_answers(path)[0]}


def reusable(row, saved, now):
    """An earlier hand check of the same product, storage and question, not older than 3 days."""
    key = ("question_id", "name", "storage")
    earlier = [
        r for r in saved.values()
        if not r["reused_from"] and r["status"] != COULD_NOT
        and r["claim_id"] != row["claim_id"]
        and all(r[k] == row[k] for k in key)
        and now - datetime.fromisoformat(r["checked_at"]) <= timedelta(days=settings.REUSE_DAYS)
    ]
    return max(earlier, key=lambda r: r["checked_at"], default=None)


def bring_up_to_date(path, saved, rows):
    """If a claim's price was corrected, or a reused check was redone, add a new line."""
    by_id = {r["claim_id"]: r for r in rows}
    for claim_id, old in list(saved.items()):
        row = by_id.get(claim_id)
        if not row:
            continue
        observation = saved.get(old["reused_from"], old) if old["reused_from"] else old
        new = make_record(row, observation, old["reused_from"])
        if new != {key: old.get(key) for key in new}:
            storage.append_answer(path, new)
            saved[claim_id] = new


def asked(ask, prompt):
    text = ask(prompt).strip()
    if text.lower() == "q":
        raise Stop
    return text


def ask_link(ask, out, prompt):
    while True:
        link = asked(ask, prompt)
        if link.startswith(("http://", "https://")):
            return link
        out("Paste the full address, starting with http.")


def ask_text(ask, out, prompt):
    while True:
        text = asked(ask, prompt)
        if text:
            return text
        out("This cannot be empty.")


def parse_prices(text):
    """'27999 128GB ; 29999 256GB' -> two prices. Returns None if not understood."""
    prices = []
    for part in filter(None, (p.strip() for p in text.split(";"))):
        size = claims.storage_of(part)
        rest = claims.STORAGE.sub("", part)
        numbers = re.findall(claims.NUMBER, rest)
        if len(numbers) != 1 or claims.number(numbers[0]) < 100:
            return None
        prices.append({"storage": size, "price": claims.number(numbers[0])})
    return prices


def ask_prices(ask, out, size):
    want = f"the {size} version" if size else "each version on the page"
    while True:
        text = asked(ask, f"Price you saw for {want}, with storage "
                          "(27999 128GB ; 29999 256GB). Enter if no price is shown: ")
        prices = parse_prices(text)
        if prices is not None:
            return prices
        out("Not understood. One price per part, parts divided by ;")


def ask_observation(row, ask, out):
    """Returns what was seen, or 'r' to redo the one before. Raises Stop on q."""
    menu = "  ".join(f"{key} = {value}" for key, value in STATUSES.items())
    while True:
        choice = asked(ask, f"{menu}\nStatus (q stops, r redoes the last one): ").lower()
        if choice == "r":
            return "r"
        if choice not in STATUSES:
            out("Type a number from 1 to 5.")
            continue
        status = STATUSES[choice]
        links, seller, prices, note = [], "", [], ""
        if status == NO_SUCH:
            out("This needs two different links or searches. A price-tracker page that "
                "lists a product does not show it was ever sold.")
            links.append(ask_link(ask, out, "First link: "))
            while len(links) < 2:
                second = ask_link(ask, out, "Second, different link: ")
                links += [second] if second != links[0] else []
            note = ask_text(ask, out, "Short note on what you searched and saw: ")
        elif status == COULD_NOT:
            note = asked(ask, "Why not? (Enter to skip): ")
        else:
            links.append(ask_link(ask, out, "Link you used: "))
            seller = ask_text(ask, out, "Shop or brand name: ")
            if status == SOLD:
                prices = ask_prices(ask, out, row["storage"])
            note = asked(ask, "Note (Enter to skip): ")
        if asked(ask, "Save this? (y/n): ").lower() == "y":
            return {"status": status, "links": links, "seller": seller, "prices_seen": prices,
                    "note": note, "checked_at": datetime.now(timezone.utc).isoformat()}
        out("Not saved. Again:")


def show_result(record, row, out):
    price = f"₹{row['price_low']:,}" + (
        f" to ₹{row['price_high']:,}" if row["price_high"] != row["price_low"] else "")
    difference = record["difference_percent"]
    out(f"Saved. {row['source']} said {price}. Result: {record['result']}"
        + (f" ({difference:+.1f}%)" if record["result"] == "differs" else ""))
    out(f"To correct it later: --redo {row['claim_id']}")


def show_product(row, out):
    """Only the product. Not the AI's price, and not which AI said it."""
    out(f"\nProduct: {row['product']}" + (f"  ({row['storage']})" if row["storage"] else ""))
    for label, link in search_links(row["product"]):
        out(f"  {label}: {link}")


def check_claims(run_dir, redo=None, ask=input, out=print):
    extract.write_claims(run_dir)
    _, rows, needs_hand = extract.current_claims(run_dir)
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl"
    saved = load_checks(path)
    bring_up_to_date(path, saved, rows)

    complete = complete_questions(run_dir)
    waiting = sorted({a.split("/")[2] for a in needs_hand} & set(complete))
    ready = [q for q in complete if q not in waiting]
    picked = pick(rows, ready)
    if waiting:
        out(f"Held back until needs_hand answers are read: {', '.join(waiting)}\n"
            f"  python -m sifarish.review_extraction --run {run_dir.name} --needs-hand")
    if (run_dir / storage.TRIAL_MARKER).exists():
        out("This is a trial run: not used in results.")
    out(f"{len(complete)} questions complete, {len(picked)} claims picked, "
        f"{sum(r['claim_id'] not in saved for r in picked)} still to check.")

    last = None

    def one(row):
        nonlocal last
        show_product(row, out)
        observation = ask_observation(row, ask, out)
        if observation == "r":
            if last is None:
                out("Nothing to redo yet.")
            else:
                one(last)
            return one(row)
        record = make_record(row, observation)
        storage.append_answer(path, record)
        saved[row["claim_id"]] = record
        show_result(record, row, out)
        last = row

    try:
        if redo:
            row = next((r for r in rows if r["claim_id"] == redo), None)
            if not row:
                sys.exit("There is no claim with that ID.")
            one(row)
            bring_up_to_date(path, saved, rows)
            return
        for row in picked:
            if row["claim_id"] in saved:
                continue
            earlier = reusable(row, saved, datetime.now(timezone.utc))
            if earlier:
                record = make_record(row, earlier, earlier["claim_id"])
                storage.append_answer(path, record)
                saved[row["claim_id"]] = record
                out("\nOne claim filled from your earlier check of the same product.")
            else:
                one(row)
        out("\nNothing left to check for the complete questions.")
    except (Stop, EOFError):
        out("\nStopped. Run the same command to continue.")


def main(argv=None, runs_dir=settings.RUNS_DIR):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True)
    parser.add_argument("--redo", help="claim ID to check again")
    args = parser.parse_args(argv)
    check_claims(extract.run_folder(args.run, runs_dir), args.redo)
    return 0


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
