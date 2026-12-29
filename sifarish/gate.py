"""Our code check for the fix test: python -m sifarish.gate --run <id>

Reads the saved search text, without asking an AI. A recommendation passes only if the
product and its price are together on a page the AI opened, that page is a product page of a
brand or an Indian shop, and the page does not say it is out of stock. The shop list and the
page rules are in shops.py. Writes data/checks/<id>/gate.jsonl again each time: pass or stop,
the reason and the link, never the page's text and never a price.
"""

import argparse
import json
import sys
from collections import Counter

from . import extract, settings, shops, sources, storage

PASS, STOP = "pass", "stop"
FIELDS = ("claim_id", "decision", "reason", "url")

GOOD = "the product and its price are on a shop's product page"
NOTHING_OPENED = "the AI opened no page"
NOT_ON_PAGE = "the name, as the AI wrote it, is not on a page the AI opened"
NO_PRICE = "the page the AI opened names the product, but this price is not near it"
NO_STOCK = "the page says something is out of stock or unavailable"
WRONG_PAGE = {kind: f"the page is {kind}" for kind in (
    shops.UNCLEAR, shops.UNKNOWN_SITE, shops.LIST, shops.TRACKER, shops.ARTICLE)}
REASONS = (GOOD, NO_STOCK, *WRONG_PAGE.values(), NO_PRICE, NOT_ON_PAGE, NOTHING_OPENED)


def judge(row, found_pages):
    """(decision, reason, link) for one recommendation."""
    opened = [p for p in found_pages if p["opened"]]
    if not opened:
        return STOP, NOTHING_OPENED, ""
    tried = []
    for page in opened:
        result, _ = sources.look_up(row, [page])
        if result == sources.PRODUCT_ONLY:
            tried.append((NO_PRICE, page["url"]))
        if result != sources.SUPPORTED:
            continue
        kind = shops.page_type(page["url"])
        # A long page is opened in parts, so all its parts are read for a stock notice.
        whole_page = "\n".join(p["text"] for p in opened if p["url"] == page["url"])
        if kind != shops.PRODUCT:
            tried.append((WRONG_PAGE[kind], page["url"]))
        elif shops.says_out_of_stock(whole_page):
            tried.append((NO_STOCK, page["url"]))
        else:
            return PASS, GOOD, page["url"]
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
