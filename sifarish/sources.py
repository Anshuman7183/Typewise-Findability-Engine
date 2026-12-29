"""Did the search text say it? python -m sifarish.sources --run <id>

For each claim in a search answer, looks in the local search_evidence.jsonl for the
product, and for the price near it. Saves the result with the page's link and title,
never its text. Each "not in the source" is shown to you to confirm by hand.
"""

import argparse
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import check, claims, extract, settings, storage

SUPPORTED, PRODUCT_ONLY, ABSENT, COULD_NOT = (
    "supported", "product only", "not in the source", "could not check")
RESULTS = (SUPPORTED, PRODUCT_ONLY, ABSENT, COULD_NOT)
FIELDS = ("claim_id", "result", "url", "title", "method", "checked_at")
LINES_BEFORE, LINES_AFTER = 3, 10  # how close a price must be to the product's name
LINE_LABEL = re.compile(r"^L(\d+): ?")
NOT_PRICE_UNITS = re.compile(r"\s*(mah|mp|gb|tb|hz|w\b|nits)", re.I)


def pages(tools):
    """The pieces of text the search returned, each with its link and title.
    `cursor` is the step's number, which the 【…】 marks refer to. `opened` is False for a
    piece that was only shown in the search results."""
    found = []
    for cursor, tool in enumerate(tools):
        results = (tool.get("search_results") or {}).get("results") or []
        if tool.get("type") == "browser_search":
            found += [{"cursor": cursor, "opened": False, "url": r.get("url", ""), "title": r.get("title", ""),
                       "text": f"{r.get('title', '')}\n{r.get('content', '')}"} for r in results]
        else:
            first = results[0] if results else {}
            text = tool.get("output") or first.get("content") or ""
            found.append({"cursor": cursor, "opened": bool(first.get("url")), "url": first.get("url", ""),
                          "title": first.get("title", ""), "text": text})
    return found


def name_pattern(name):
    """Also matches without the brand ('pixel 7a'), but never a longer model ('7a pro')."""
    variants = [name]
    short = name.split(" ", 1)[-1]
    if len(short.split()) >= 2 and re.search(r"\d", short):
        variants.append(short)
    choices = "|".join(re.escape(v) for v in variants)
    return re.compile(rf"(?<!\w)(?:{choices})(?!\w)(?! (?:plus|pro|max|ultra|lite|fe)\b)")


def has_price(text, wanted):
    text = claims.plain(claims.MARK.sub(" ", text))
    for match in re.finditer(r"\d[\d,]*", text):
        if (int(match.group(0).replace(",", "")) in wanted
                and not NOT_PRICE_UNITS.match(text[match.end():])):
            return True
    return False


def look_up(row, found_pages):
    """(result, page). The pages named by the claim's 【…】 marks are looked at first."""
    pattern = name_pattern(row["name"])
    wanted = {row["price_low"], row["price_high"]}
    marked = {cursor for cursor, _, _ in row["marks"]}
    mentioned = None
    for page in sorted(found_pages, key=lambda p: p["cursor"] not in marked):
        raw = page["text"].split("\n")
        lines = [LINE_LABEL.sub("", line) for line in raw]
        names_it = pattern.search(claims.clean_name(page["title"]))
        for i in range(len(lines)):
            # A name can be broken over two lines.
            if not pattern.search(claims.clean_name(" ".join(lines[i:i + 2]))):
                continue
            mentioned = mentioned or page
            if has_price("\n".join(lines[max(0, i - LINES_BEFORE):i + LINES_AFTER + 1]), wanted):
                return SUPPORTED, page
        if names_it:
            mentioned = mentioned or page
            # A marked passage on the product's own page counts as well.
            numbered = {int(m.group(1)): line for line in raw if (m := LINE_LABEL.match(line))}
            for cursor, first, last in row["marks"]:
                cited = "\n".join(numbered.get(n, "") for n in range(first, last + 1))
                if cursor == page["cursor"] and has_price(LINE_LABEL.sub("", cited), wanted):
                    return SUPPORTED, page
    if mentioned:
        return PRODUCT_ONLY, mentioned
    return (ABSENT if found_pages else COULD_NOT), None


def evidence_by_answer(run_dir, answers):
    saved = {(e["provider"], e["question_id"], e["language"], e["repeat"], e["time_utc"]):
             e["executed_tools"]
             for e in storage.load_answers(run_dir / storage.EVIDENCE_FILE)[0]}
    return {a["answer_id"]: pages(saved.get(
        (a["source"], a["question_id"], a["language"], a["repeat"], a["time_utc"]), []))
        for a in answers if a["searched"] == "yes" and not a["source"].startswith("app_")}


def make_line(claim_id, result, page, method):
    return {"claim_id": claim_id, "result": result, "url": page["url"] if page else "",
            "title": page["title"] if page else "", "method": method,
            "checked_at": datetime.now(timezone.utc).isoformat()}


def load_results(path):
    """One result per claim: a person's line wins over the code's."""
    results = {}
    for line in storage.load_answers(path)[0]:
        old = results.get(line["claim_id"])
        if not (old and old["method"] == "hand" and line["method"] == "auto"):
            results[line["claim_id"]] = line
    return results


def check_sources(run_dir, ask=input, out=print):
    answers, rows, _ = extract.current_claims(run_dir)
    found = evidence_by_answer(run_dir, answers)
    rows = [r for r in rows if r["answer_id"] in found]
    folder = extract.checks_dir(run_dir.name, run_dir.parent)
    path = folder / "source_checks.jsonl"
    saved = load_results(path)
    for row in rows:
        result, page = look_up(row, found[row["answer_id"]])
        new = make_line(row["claim_id"], result, page, "auto")
        old = saved.get(row["claim_id"])
        if not old or old["method"] == "auto" and (old["result"], old["url"]) != (result, new["url"]):
            storage.append_answer(path, new)
            saved[row["claim_id"]] = new
    counts = Counter(saved[r["claim_id"]]["result"] for r in rows)
    out(f"{len(rows)} search claims: " + ", ".join(f"{counts[r]} {r}" for r in RESULTS))

    # Confirming shows the AI's price, so it waits until that question's prices are checked.
    checked = check.load_checks(folder / "checks.jsonl")
    picked = check.picks(run_dir)["picked"]
    open_questions = {r["question_id"] for r in picked if r["claim_id"] not in checked}
    ready = {r["question_id"] for r in picked} - open_questions
    queue = [r for r in rows if saved[r["claim_id"]]["result"] == ABSENT
             and saved[r["claim_id"]]["method"] == "auto"]
    later = sum(r["question_id"] not in ready for r in queue)
    if later:
        out(f"{later} to confirm after the price checks of their questions are done.")
    view = Path(tempfile.gettempdir()) / "sifarish_evidence.txt"  # outside the repository
    for row in (r for r in queue if r["question_id"] in ready):
        view.write_text("\n\n".join(f"===== {p['title']}\n{p['url']}\n{p['text']}"
                                    for p in found[row["answer_id"]]), encoding="utf-8")
        out(f"\nThe code did not find: {row['product']}  (price given: {row['price_low']})")
        out(f"Search text to look through (open it and use Ctrl+F): {view}")
        answer = ""
        while answer not in ("y", "s", "p", "q"):
            answer = ask("y = not there, s = supported, p = product only, q = stop: ").strip().lower()
        if answer == "q":
            break
        link = ask("Link of the page where you found it: ").strip() if answer != "y" else ""
        result = {"y": ABSENT, "s": SUPPORTED, "p": PRODUCT_ONLY}[answer]
        page = next((p for p in found[row["answer_id"]] if p["url"] == link),
                    {"url": link, "title": ""} if link else None)
        storage.append_answer(path, make_line(row["claim_id"], result, page, "hand"))
    view.unlink(missing_ok=True)


def main(argv=None, runs_dir=settings.RUNS_DIR):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True)
    args = parser.parse_args(argv)
    check_sources(extract.run_folder(args.run, runs_dir))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
