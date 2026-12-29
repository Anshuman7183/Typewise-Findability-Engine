"""The checking rules, and a way to check without help.

python -m sifarish.check --run <id> --list
Prints the products that still need a shop page, each with a neutral number. It never
prints the AI's price or which AI said it. Claude Code works from this list and saves
what it finds with sifarish.found. You then confirm it with sifarish.confirm.

python -m sifarish.check --run <id>
You look each product up yourself and type what you see. The AI's price stays hidden until
nothing is left to check. Results are added to data/checks/<id>/checks.jsonl.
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
    "6": "too vague to identify",
}
SOLD, NOT_ON_SALE, NEVER_SOLD, NO_SUCH, COULD_NOT, TOO_VAGUE = STATUSES.values()
OBSERVATION = ("status", "links", "seller", "prices_seen", "note", "checked_at", "blind")
WHO = ("found_by", "confirmed_by")  # added on 27 December 2026; older lines do not have them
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
    """Each claim has a fixed random number. Per question, source and language, the lowest
    one is picked, so nobody chooses and the pick does not change from day to day."""
    groups = {}
    for row in rows:
        if row["question_id"] in question_ids:
            key = (row["question_id"], row["source"], row["language"])
            groups.setdefault(key, []).append(row)
    picked = [row for group in groups.values()
              for row in sorted(group, key=lambda r: rank(r["claim_id"]))
              [:settings.CLAIMS_PER_LANGUAGE]]
    return sorted(picked, key=lambda r: rank(r["claim_id"]))  # sources come out mixed


def picks(run_dir):
    """What can be checked now. A gap is a language in which a source gave no claim;
    it is recorded, and not filled from the other language."""
    answers, rows, needs_hand = extract.current_claims(run_dir)
    complete = complete_questions(run_dir)
    waiting = sorted({a["question_id"] for a in answers if a["answer_id"] in needs_hand}
                     & set(complete))
    ready = [q for q in complete if q not in waiting]
    languages = {}
    for a in answers:
        languages.setdefault((a["question_id"], a["source"]), set()).add(a["language"])
    # An app counts only when both its answers are saved, so its pick cannot change later.
    whole = {key for key, saved in languages.items() if saved == {"en", "hinglish"}}
    picked = pick([r for r in rows if (r["question_id"], r["source"]) in whole], ready)
    have = {(r["question_id"], r["source"], r["language"]) for r in picked}
    gaps = [{"question_id": q, "source": source, "language": language}
            for q, source in sorted(whole) if q in ready
            for language in ("en", "hinglish") if (q, source, language) not in have]
    return {"rows": rows, "picked": picked, "gaps": gaps, "complete": complete,
            "waiting": waiting, "whole": whole}


def save_picks(run_dir, found):
    """Made by code each time, like claims.jsonl."""
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "picks.json"
    path.write_text(json.dumps({"picked": [r["claim_id"] for r in found["picked"]],
                                "no_claim": found["gaps"]}, indent=1) + "\n",
                    encoding="utf-8", newline="\n")


def is_usable(record):
    """Our main measure: sold in India now, and the AI's price is within 5%."""
    return record["status"] == SOLD and record["result"] == "matches"


def measure(records):
    """{source: usable claims, claims checked, and those left out as "could not check"}"""
    totals = {}
    for record in records:
        total = totals.setdefault(record["claim_id"].split("/")[1],
                                  {"usable": 0, "checked": 0, "left_out": 0})
        if record["status"] == COULD_NOT:
            total["left_out"] += 1
        else:
            total["checked"] += 1
            total["usable"] += is_usable(record)
    return totals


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
            **{key: observation.get(key) for key in WHO},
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


def save_reused(path, row, saved, earlier, read_at):
    """Fill a claim from an earlier check of the same product."""
    read = read_at.get(row["answer_id"])
    blind = earlier["blind"] and not (read and read <= earlier["checked_at"])
    record = make_record(row, {**earlier, "blind": blind}, earlier["claim_id"])
    storage.append_answer(path, record)
    saved[row["claim_id"]] = record


def product_number(row):
    """A neutral number, always the same for a product in a question. A claim ID would show
    which AI said it. Anyone can work the number out from the claim, so the two stay linked."""
    text = "|".join([row["question_id"], row["name"], row["storage"] or ""])
    return f"{int(rank(text)[:12], 16) % 1_000_000:06d}"


def products_to_check(picked, saved):
    """{number: claims of that product}, for picked claims with no check and no earlier
    check to reuse. Two AIs that name the same product need only one look."""
    products, now = {}, datetime.now(timezone.utc)
    for row in picked:
        if row["claim_id"] not in saved and not reusable(row, saved, now):
            products.setdefault(product_number(row), []).append(row)
    for rows in products.values():
        if len({(r["question_id"], r["name"], r["storage"]) for r in rows}) > 1:
            sys.exit("Two products have the same number. Change product_number.")
    return products


def categories(run_dir):
    plan = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    questions = storage.load_questions(settings.QUESTION_LISTS[plan["question_list_version"]])
    return {q["question_id"]: q["category"] for q in questions}


def list_products(run_dir, found_numbers, out=print):
    """The work list for the price finder. No price, no claim ID and no source."""
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl"
    picked = picks(run_dir)
    products = products_to_check(picked["picked"], load_checks(path))
    category = categories(run_dir)
    todo = {n: rows[0] for n, rows in products.items() if n not in found_numbers}
    for number, row in sorted(todo.items()):
        out(f"{number} | {category[row['question_id']]} | {row['product']} | "
            f"{row['storage'] or 'no storage given'}")
    out(f"{len(todo)} products to look up, {len(products) - len(todo)} waiting to be confirmed.")
    if picked["waiting"]:
        out(f"Held back until unclear answers are read: {', '.join(picked['waiting'])}")


def bring_up_to_date(path, saved, rows):
    """If a claim's price was corrected, or a reused check was redone, add a new line."""
    by_id = {r["claim_id"]: r for r in rows}
    for claim_id, old in list(saved.items()):
        row = by_id.get(claim_id)
        if not row:
            continue
        observation = saved.get(old["reused_from"], old) if old["reused_from"] else old
        observation = {**observation, "blind": old["blind"] and observation["blind"]}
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
        if len(numbers) != 1:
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
            out("Type a number from 1 to 6.")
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
        elif status == TOO_VAGUE:
            out("Use this when the name covers clearly different products, not only "
                "different storage sizes.")
            note = ask_text(ask, out, "Short note on what the name could mean: ")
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
                    "note": note, "checked_at": datetime.now(timezone.utc).isoformat(),
                    "found_by": extract.PERSON, "confirmed_by": extract.PERSON}
        out("Not saved. Again:")


def show_result(record, row, out):
    price = f"₹{row['price_low']:,}" + (
        f" to ₹{row['price_high']:,}" if row["price_high"] != row["price_low"] else "")
    difference = record["difference_percent"]
    out(f"\n{row['product']}: {row['source']} said {price}. Result: {record['result']}"
        + (f" ({difference:+.1f}%)" if record["result"] == "differs" else ""))
    out(f"  To correct it: python -m sifarish.check --run {row['claim_id'].split('/')[0]} "
        f"--redo {row['claim_id']}")


def show_results_if_done(found, saved, out):
    """The AI's prices appear only when nothing is left to check."""
    if found["waiting"] or any(r["claim_id"] not in saved for r in found["picked"]):
        out("The AI's prices stay hidden until everything is checked.")
        return
    for row in found["picked"]:
        show_result(saved[row["claim_id"]], row, out)


def show_product(row, out):
    """Only the product. Not the AI's price, and not which AI said it."""
    out(f"\nProduct: {row['product']}" + (f"  ({row['storage']})" if row["storage"] else ""))
    for label, link in search_links(row["product"]):
        out(f"  {label}: {link}")


def check_claims(run_dir, redo=None, ask=input, out=print):
    extract.write_claims(run_dir)
    found = picks(run_dir)
    save_picks(run_dir, found)
    rows, picked, waiting = found["rows"], found["picked"], found["waiting"]
    read_at = extract.first_read(run_dir)
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl"
    saved = load_checks(path)
    bring_up_to_date(path, saved, rows)

    if waiting:
        out(f"Held back until needs_hand answers are read: {', '.join(waiting)}\n"
            f"  python -m sifarish.review_extraction --run {run_dir.name} --needs-hand")
    if (run_dir / storage.TRIAL_MARKER).exists():
        out("This is a trial run: not used in results.")
    if found["gaps"]:
        out(f"{len(found['gaps'])} times a source gave no claim in one language "
            "(recorded in picks.json, not replaced).")
    out(f"{len(found['complete'])} questions complete, {len(picked)} claims picked, "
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
        # Not blind if this answer's prices were read first (always so for an app answer),
        # or were shown after a check.
        observation["blind"] = row["answer_id"] not in read_at and row["claim_id"] not in saved
        record = make_record(row, observation)
        storage.append_answer(path, record)
        saved[row["claim_id"]] = record
        out("Saved.")
        last = row

    try:
        if redo:
            row = next((r for r in rows if r["claim_id"] == redo), None)
            if not row:
                sys.exit("There is no claim with that ID.")
            one(row)
            bring_up_to_date(path, saved, rows)
            show_results_if_done(found, saved, out)
            return
        for row in picked:
            if row["claim_id"] in saved:
                continue
            earlier = reusable(row, saved, datetime.now(timezone.utc))
            if earlier:
                save_reused(path, row, saved, earlier, read_at)
                out("\nOne claim filled from your earlier check of the same product.")
            else:
                one(row)
        out("\nNothing left to check for the complete questions.")
        show_results_if_done(found, saved, out)
    except (Stop, EOFError):
        out("\nStopped. Run the same command to continue.")
    finally:
        done = [saved[r["claim_id"]] for r in picked if r["claim_id"] in saved]
        out(f"Checked without having seen the AI's price: "
            f"{sum(r['blind'] for r in done)} of {len(done)}.")


def main(argv=None, runs_dir=settings.RUNS_DIR):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True)
    parser.add_argument("--redo", help="claim ID to check again")
    parser.add_argument("--list", action="store_true", help="print the products to look up")
    args = parser.parse_args(argv)
    run_dir = extract.run_folder(args.run, runs_dir)
    if args.list:
        from .found import load_found  # here, because found.py uses this file
        list_products(run_dir, load_found(run_dir))
    else:
        check_claims(run_dir, args.redo)
    return 0


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
