"""Confirm what Claude Code found: python -m sifarish.confirm --run <id>

For each product it opens the shop page in your browser and shows the price that was found.
You press Enter if the page says the same, or type the right price. Your price wins. The
AI's prices stay hidden until everything is confirmed. Each answer is saved at once in
data/checks/<id>/checks.jsonl, so you can stop and continue later.
"""

import argparse
import sys
import webbrowser
from datetime import datetime, timezone

from . import check, extract, settings, storage
from .found import load_found

IN_WORDS = {
    check.SOLD: "It is sold in India now.",
    check.NOT_ON_SALE: "It is a real product, but it is not on sale now.",
    check.NEVER_SOLD: "It is a real product, but it was never sold in India.",
    check.NO_SUCH: "No product with this name was found.",
    check.COULD_NOT: "I could not check this one.",
    check.TOO_VAGUE: "The name covers clearly different products.",
}


def in_words(prices):
    return ", ".join(f"₹{p['price']:,}" + (f" ({p['storage']})" if p["storage"] else "")
                     for p in prices)


def correct_prices(found, typed):
    """The person's price wins. It replaces the price found for that storage size, and the
    other sizes stay. Returns None if it is not clear which size the typed price is for."""
    sizes = [p["storage"] for p in found if p["storage"]]
    if sizes and any(not p["storage"] for p in typed):
        if len(sizes) > 1 or len(typed) > 1:
            return None
        typed = [{**typed[0], "storage": sizes[0]}]
    given = {p["storage"] for p in typed}
    return [p for p in found if p["storage"] and p["storage"] not in given] + typed


def show(row, finding, out):
    out(f"\nProduct: {row['product']}" + (f"  ({row['storage']})" if row["storage"] else ""))
    out(f"  Found: {IN_WORDS[finding['status']]}")
    if finding["seller"]:
        out(f"  Shop:  {finding['seller']}")
    if finding["status"] == check.SOLD:
        out(f"  Price: {in_words(finding['prices_seen']) or 'none found. Please type it.'}")
    if finding["note"]:
        out(f"  Note:  {finding['note']}")
    if finding["hint"]:
        out(f"  Look:  {finding['hint']}")
    for link in finding["links"]:
        out(f"  Page:  {link}")
    if not finding["links"]:
        for label, link in check.search_links(row["product"]):
            out(f"  {label}: {link}")


def ask_person(row, finding, ask, out):
    """Returns what the person confirmed, or None to skip. Raises check.Stop on q."""
    observation = {
        **{key: finding[key] for key in ("status", "links", "seller", "prices_seen", "note")},
        "found_by": finding["found_by"], "confirmed_by": extract.PERSON}
    while True:
        text = check.asked(ask, "Enter = correct, or type the right price, "
                                "n = wrong product or status, s = skip, q = stop: ")
        if text.lower() == "s":
            return None
        if text.lower() == "n":
            seen = check.ask_observation(row, ask, out)
            if seen != "r":
                return seen
            out("There is nothing to redo here.")
            continue
        if not text and finding["status"] == check.SOLD and not finding["prices_seen"]:
            out("No price was found, so please type the one on the page. "
                "If the page shows no price, press n.")
            continue
        if text:
            if finding["status"] != check.SOLD:
                out("To give this product a price, press n and choose status 1.")
                continue
            typed = check.parse_prices(text)
            if not typed:
                out("Not understood. Type a price like 27999, or 27999 128GB ; 29999 256GB")
                continue
            prices = correct_prices(finding["prices_seen"], typed)
            if prices is None:
                out("There is more than one size. Add the size, like 27999 128GB")
                continue
            if check.asked(ask, f"Save {in_words(prices)}? Enter = yes, n = no: "):
                continue
            observation["prices_seen"] = prices
        return {**observation, "checked_at": datetime.now(timezone.utc).isoformat()}


def save(path, rows, observation, finding, saved, read_at):
    """One look covers every picked claim of the same product. A claim is blind only if
    neither the finder nor the person had seen the AI's price."""
    blind = {r["claim_id"]: finding["blind"] and r["answer_id"] not in read_at for r in rows}
    first, *others = sorted(rows, key=lambda r: not blind[r["claim_id"]])
    for row in (first, *others):
        record = check.make_record(row, {**observation, "blind": blind[row["claim_id"]]},
                                   None if row is first else first["claim_id"])
        storage.append_answer(path, record)
        saved[row["claim_id"]] = record


def confirm(run_dir, ask=input, out=print, open_page=webbrowser.open):
    extract.write_claims(run_dir)
    picked = check.picks(run_dir)
    check.save_picks(run_dir, picked)
    read_at = extract.first_read(run_dir)
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl"
    saved = check.load_checks(path)
    check.bring_up_to_date(path, saved, picked["rows"])

    products = check.products_to_check(picked["picked"], saved)
    findings = load_found(run_dir)
    ready = sorted(n for n in products if n in findings)
    skipped = 0
    try:
        for done, number in enumerate(ready):
            rows, finding = products[number], findings[number]
            out(f"\n===== {len(ready) - done} left =====")
            show(rows[0], finding, out)
            for link in finding["links"]:
                open_page(link)
            observation = ask_person(rows[0], finding, ask, out)
            if observation is None:
                skipped += 1
                out("Skipped. It will come back next time.")
                continue
            save(path, rows, observation, finding, saved, read_at)
            out("Saved.")
    except (check.Stop, EOFError):
        out("\nStopped. Run the same command to continue.")
        return

    # The same product may have been checked for another source in the last 3 days.
    for row in picked["picked"]:
        earlier = row["claim_id"] not in saved and check.reusable(
            row, saved, datetime.now(timezone.utc))
        if earlier:
            check.save_reused(path, row, saved, earlier, read_at)
    if skipped:
        out(f"\n{skipped} skipped. Run the same command to see them again.")
    if len(products) > len(ready):
        out(f"\n{len(products) - len(ready)} products still need Claude Code to find a page.")
    if picked["waiting"]:
        out(f"\nHeld back until unclear answers are read: {', '.join(picked['waiting'])}")
    check.show_results_if_done(picked, saved, out)


def main(argv=None, runs_dir=settings.RUNS_DIR):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True)
    args = parser.parse_args(argv)
    confirm(extract.run_folder(args.run, runs_dir))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
