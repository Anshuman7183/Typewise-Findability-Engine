"""Save what Claude Code found for one product of the list from sifarish.check --list.

python -m sifarish.found --run <id> --number 123456 --status 1 --link <address>
       --seller "Shop" --price "27999 128GB ; 29999 256GB" --note "..." --hint "..."

One line is added to data/checks/<id>/found.jsonl. It is a proposal, not a check: it counts
only after a person confirms it with sifarish.confirm. Leave --price out if the shop's own
page did not show a price today; the person then types it. The note is published with the
check. The hint is only for the person who confirms.
"""

import argparse
import sys
from datetime import datetime, timezone

from . import check, extract, settings, storage


def found_path(run_dir):
    return extract.checks_dir(run_dir.name, run_dir.parent) / "found.jsonl"


def load_found(run_dir):
    """{number: what was found}. The last line for a number is the one that counts."""
    return {r["number"]: r for r in storage.load_answers(found_path(run_dir))[0]}


def problems(finding):
    """What is wrong with a finding, as a list of short sentences."""
    try:
        status, links = finding["status"], finding["links"]
        wrong = []
        if status not in check.STATUSES.values():
            wrong.append("unknown status")
        if not all(link.startswith(("http://", "https://")) for link in links):
            wrong.append("a link must start with http")
        if status in (check.SOLD, check.NOT_ON_SALE) and not (links and finding["seller"]):
            wrong.append("needs a link and a shop or brand name")
        if status in (check.NEVER_SOLD, check.NO_SUCH) and (
                len(set(links)) < 2 or not finding["note"]):
            wrong.append("needs two different links and a note")
        if status == check.NEVER_SOLD and not finding["seller"]:
            wrong.append("needs a shop or brand name")
        if status in (check.TOO_VAGUE, check.COULD_NOT) and not finding["note"]:
            wrong.append("needs a note")
        if finding["prices_seen"] and status != check.SOLD:
            wrong.append("only a product sold now can have a price")
        if finding["found_by"] != extract.CLAUDE or not isinstance(finding["blind"], bool):
            wrong.append("found_by or blind is wrong")
        return wrong
    except (KeyError, TypeError, AttributeError):
        return ["a field is missing or wrong"]


def save_found(run_dir, number, status, links=(), seller="", price="", note="", hint="", blind=True):
    saved = check.load_checks(extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl")
    rows = check.products_to_check(check.picks(run_dir)["picked"], saved).get(number)
    if not rows:
        sys.exit(f"{number} is not in the list of products to check.")
    prices = check.parse_prices(price)
    if prices is None:
        sys.exit("The price was not understood. Use: 27999 128GB ; 29999 256GB")
    finding = {"number": number, "question_id": rows[0]["question_id"],
               "product": rows[0]["product"], "storage": rows[0]["storage"],
               "status": check.STATUSES.get(status), "links": list(links), "seller": seller,
               "prices_seen": prices, "note": note, "hint": hint, "blind": blind,
               "found_at": datetime.now(timezone.utc).isoformat(), "found_by": extract.CLAUDE}
    wrong = problems(finding)
    if wrong:
        sys.exit(f"Not saved: {'; '.join(wrong)}.")
    storage.append_answer(found_path(run_dir), finding)
    return finding


def main(argv=None, runs_dir=settings.RUNS_DIR):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True)
    parser.add_argument("--number", required=True)
    parser.add_argument("--status", required=True, choices=list(check.STATUSES),
                        help=", ".join(f"{k} = {v}" for k, v in check.STATUSES.items()))
    parser.add_argument("--link", action="append", default=[], help="can be given twice")
    parser.add_argument("--seller", default="")
    parser.add_argument("--price", default="", help="27999 128GB ; 29999 256GB")
    parser.add_argument("--note", default="")
    parser.add_argument("--hint", default="", help="what the person should look out for")
    parser.add_argument("--not-blind", action="store_true", help="the finder saw the AI's price")
    args = parser.parse_args(argv)
    save_found(extract.run_folder(args.run, runs_dir), args.number, args.status, args.link,
               args.seller, args.price, args.note, args.hint, not args.not_blind)
    print(f"Saved {args.number}. It counts only after a person confirms it.")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
