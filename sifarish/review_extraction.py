"""Measure how well the claims were read: python -m sifarish.review_extraction --run <id>

Shows an answer and what the code found. Press y if it is right, or type what is right.
Answers marked needs_hand come first; --needs-hand shows only those. Corrections are
added to data/checks/<id>/extraction_review.jsonl. Answers are never changed.
Claude Code uses --reader claude_code to read the needs_hand answers. Those readings
are not part of the accuracy measure, which needs a person.
"""

import argparse
import hashlib
import sys
from datetime import datetime, timezone
from itertools import zip_longest

from . import claims, extract, settings, storage


def rank(text):
    """A fixed, random-looking number for a piece of text. The same on every computer."""
    return hashlib.sha256(f"{settings.CHECK_SEED}|{text}".encode("utf-8")).hexdigest()


def sample(answers, size=settings.REVIEW_SAMPLE):
    """Take one answer from each (source, language) group in turn, until there are enough."""
    groups = {}
    for answer in sorted(answers, key=lambda a: rank(a["answer_id"])):
        groups.setdefault((answer["source"], answer["language"]), []).append(answer)
    turns = zip_longest(*(groups[key] for key in sorted(groups)))
    return [a for turn in turns for a in turn if a is not None][:size]


def show_claim(c):
    price = str(c["price_low"]) + (f"-{c['price_high']}" if c["price_high"] != c["price_low"] else "")
    return f"{c['product']} | {price}" + (f" | {c['storage']}" if c["storage"] else "")


def parse_line(line):
    """'Pixel 7a | 28499 | 128GB' -> a claim, or None if it cannot be read."""
    parts = [p.strip() for p in line.split("|")]
    if len(parts) not in (2, 3) or not parts[0]:
        return None
    ends = [p for p in parts[1].split("-") if p.strip()]
    try:
        low, high = claims.number(ends[0]), claims.number(ends[-1])
    except (IndexError, AttributeError):
        return None
    storage_size = parts[2].replace(" ", "").upper() if len(parts) == 3 and parts[2] else None
    return {"product": parts[0], "name": claims.clean_name(parts[0]), "storage": storage_size,
            "price_low": low, "price_high": high, "marks": []}


def ask_claims(ask, out):
    """Returns (verdict, claims), or None to stop."""
    while True:
        first = ask("y = right, n = no product with a price, s = skip, q = stop,\n"
                    "or type the first product:  name | price | storage\n> ").strip()
        if first.lower() == "q":
            return None
        if first.lower() == "s":
            return "skipped", []
        if first.lower() in ("y", "n"):
            return ("right" if first.lower() == "y" else "corrected"), []
        lines, line = [], first
        while line:
            item = parse_line(line)
            if item:
                lines.append(item)
            else:
                out("Not understood. Use: name | price | storage")
            line = ask("next product (Enter when done)\n> ").strip()
        if lines:
            return "corrected", lines


def accuracy(run_dir):
    """How much of what a person found the code also found, over the reviewed sample."""
    answers, rows, needs_hand = extract.extract_run(run_dir)
    reviews = extract.load_reviews(run_dir, only_person=True)
    total = {"answers": 0, "flagged": 0, "products": 0, "names_right": 0,
             "prices_right": 0, "extra": 0}
    for answer in sample(answers):
        review = reviews.get(answer["answer_id"])
        if not review:
            continue
        code = [c for c in rows if c["answer_id"] == answer["answer_id"]]
        names = {c["name"] for c in code}
        priced = {(c["name"], c["price_low"], c["price_high"]) for c in code}
        right = review["correct"]
        total["answers"] += 1
        total["flagged"] += answer["answer_id"] in needs_hand
        total["products"] += len(right)
        total["names_right"] += sum(c["name"] in names for c in right)
        total["prices_right"] += sum(
            (c["name"], c["price_low"], c["price_high"]) in priced for c in right)
        total["extra"] += len(names - {c["name"] for c in right})
    return total


def report(total, out):
    out(f"\nReviewed in the sample: {total['answers']} answers "
        f"({total['flagged']} of them flagged needs_hand by the code).")
    for label, key in (("Products", "names_right"), ("Prices", "prices_right")):
        if total["products"]:
            out(f"{label} read correctly: {total[key]} of {total['products']} "
                f"({100 * total[key] / total['products']:.0f}%)")
    out(f"Products the code listed that are not there: {total['extra']}")


def review(run_dir, only_needs_hand=False, ask=input, out=print, reader=extract.PERSON):
    answers, rows, needs_hand = extract.extract_run(run_dir)
    any_reader = extract.load_reviews(run_dir)
    by_person = extract.load_reviews(run_dir, only_person=True)
    chosen = sample(answers)
    in_sample = {a["answer_id"] for a in chosen}
    # Reading an unclear answer once is enough, but the sample needs a person's reading.
    queue = [a for a in answers if a["answer_id"] in needs_hand
             and a["answer_id"] not in any_reader]
    if not only_needs_hand:
        queued = {a["answer_id"] for a in queue}
        queue += [a for a in chosen if a["answer_id"] not in by_person
                  and a["answer_id"] not in queued]
    out(f"{len(queue)} answers to review.")
    path = extract.checks_dir(run_dir.name, run_dir.parent) / "extraction_review.jsonl"
    for number, answer in enumerate(queue, start=1):
        answer_id = answer["answer_id"]
        code = [c for c in rows if c["answer_id"] == answer_id]
        out(f"\n===== {number} of {len(queue)} =====\n{answer['text']}\n----- the code found:")
        for c in code:
            out("  " + show_claim(c))
        if not code:
            out("  nothing")
        if answer_id in needs_hand:
            out(f"  needs_hand: {needs_hand[answer_id]}")
        said = ask_claims(ask, out)
        if said is None:
            break
        verdict, correct = said
        if verdict == "skipped":
            continue
        keep = ("product", "name", "storage", "price_low", "price_high", "marks")
        found = [{key: c[key] for key in keep} for c in code]
        if verdict == "right":
            correct = found
        for item in correct:  # keep the source marks of a product the code did find
            item["marks"] = item["marks"] or next(
                (c["marks"] for c in found if c["name"] == item["name"]), [])
        storage.append_answer(path, {
            "answer_id": answer_id, "time_utc": datetime.now(timezone.utc).isoformat(),
            "verdict": verdict, "correct": correct, "in_sample": answer_id in in_sample,
            "reader": reader})
        out("Saved.")
    report(accuracy(run_dir), out)


def main(argv=None, runs_dir=settings.RUNS_DIR):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True)
    parser.add_argument("--needs-hand", action="store_true")
    parser.add_argument("--reader", choices=[extract.PERSON, extract.CLAUDE],
                        default=extract.PERSON)
    args = parser.parse_args(argv)
    if args.reader == extract.CLAUDE and not args.needs_hand:
        parser.error("Claude Code reads only the needs_hand answers. Add --needs-hand.")
    review(extract.run_folder(args.run, runs_dir), args.needs_hand, reader=args.reader)
    return 0


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
