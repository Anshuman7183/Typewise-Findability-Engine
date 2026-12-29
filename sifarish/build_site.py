"""Turn a run into the website's data: python -m sifarish.build_site --run <id>

Writes site/data.json and site/brands.json (the brand report) from the answers, claims and
confirmed checks. Every number on the pages comes from these files. It works while a run is only part finished. It stops if it finds
sample data or a trial run.

python -m sifarish.build_site --check
Changes nothing. Says whether the two saved files may be published.
"""

import argparse
import json
import sys
from datetime import datetime, timezone

from . import brands, check, extract, settings, sources, storage
from .review_extraction import rank


def price_used(record):
    """The price seen in the shop that the result was worked out from."""
    seen = [p for p in record["prices_seen"]
            if not record["storage"] or not p["storage"] or p["storage"] == record["storage"]]
    if record["status"] != check.SOLD or not seen:
        return None
    return min(seen, key=lambda p: abs(check.compare(
        record["price_low"], record["price_high"], None, check.SOLD, [p])[1]))


def claim_for_page(row, record, source_line):
    # "Not in the source" counts only after a person confirms it. Until then the page gets no
    # result, only the fact that one is waiting.
    waiting = bool(source_line) and source_line["result"] == sources.ABSENT and source_line["method"] != "hand"
    return {
        "id": row["claim_id"], "question_id": row["question_id"], "source": row["source"],
        "language": row["language"], "product": row["product"], "storage": row["storage"],
        "price_low": record["price_low"], "price_high": record["price_high"],
        "status": record["status"], "result": record["result"],
        "difference_percent": record["difference_percent"],
        "usable": check.is_usable(record), "left_out": record["status"] == check.COULD_NOT,
        "shop": price_used(record), "seller": record["seller"], "links": record["links"],
        "note": record["note"], "checked_at": record["checked_at"], "blind": record["blind"],
        # Our result with the page's link and title. Never the page's text.
        "source_check": None if waiting or not source_line else {
            "result": source_line["result"], "url": source_line["url"], "title": source_line["title"]},
        "source_waiting": waiting,
    }


def rules():
    return {"match_percent": settings.MATCH_PERCENT, "reuse_days": settings.REUSE_DAYS,
            "review_sample": settings.REVIEW_SAMPLE, "game_rounds": settings.GAME_ROUNDS,
            "min_for_percent": settings.MIN_FOR_PERCENT,
            "links_for_not_found": 2, "people_checking": 1}


def assemble(run_id, questions, claims, gaps, answers, checked_ids, sample=False):
    """The whole file. The sample file is made with this same function."""
    with_price = [c for c in claims if c["shop"]]
    return {
        "sample": sample,
        "run_id": run_id,
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rules": rules(),
        "links": {"code": settings.REPO_URL,
                  "data": f"{settings.REPO_URL}/tree/HEAD/data/runs",
                  "method": f"{settings.REPO_URL}/blob/HEAD/docs/METHOD.md"},
        "sources": {k: {"label": label, "model": model}
                    for k, (label, model) in settings.SOURCES.items()},
        "totals": {
            "questions": len(questions), "questions_checked": len(checked_ids),
            "claims": len(claims),
            "checked": sum(not c["left_out"] for c in claims),
            "left_out": sum(c["left_out"] for c in claims),
            "usable": sum(c["usable"] for c in claims),
            "blind": sum(c["blind"] for c in claims),
            "no_claim": len(gaps),
        },
        # Chosen by the claim's fixed random number, not by a person.
        "opening": min((c["id"] for c in with_price), key=rank, default=None),
        "questions": [{**q, "checked": q["id"] in checked_ids,
                       "answers": [a for a in answers if a["question_id"] == q["id"]]}
                      for q in questions],
        "claims": claims,
    }


def stop_if_sample(data, sample_path):
    """The real page must never show invented data."""
    text = json.dumps(data, ensure_ascii=False)
    sample = json.loads(sample_path.read_text(encoding="utf-8")) if sample_path.exists() else {}
    names = {c[key] for c in sample.get("claims", []) for key in ("product", "seller") if c[key]}
    found = [name for name in sorted(names) if name in text]
    found += [mark for mark in ("example.com", "SAMPLE") if mark in text]
    if data["sample"] or found:
        sys.exit(f"Stopped: this contains sample data ({', '.join(found) or 'sample flag'}). "
                 "Nothing was written.")


def make_data(run_dir):
    """Everything the page shows, worked out again from the saved answers and checks."""
    if (run_dir / storage.TRIAL_MARKER).exists():
        sys.exit("Stopped: this is a trial run. Trial answers are not used in results.")
    if settings.is_fix_run(run_dir.name):
        sys.exit("Stopped: this is the fix test. It is never part of the main results or the brand report.")
    found = check.picks(run_dir)
    folder = extract.checks_dir(run_dir.name, run_dir.parent)
    # What Claude Code found is in found.jsonl, which is not used here. Only confirmed checks count.
    saved = {key: r for key, r in check.load_checks(folder / "checks.jsonl").items()
             if r.get("confirmed_by") == extract.PERSON}
    source_lines = sources.load_results(folder / "source_checks.jsonl")
    claims = [claim_for_page(r, saved[r["claim_id"]], source_lines.get(r["claim_id"]))
              for r in found["picked"] if r["claim_id"] in saved]

    unchecked = {r["question_id"] for r in found["picked"] if r["claim_id"] not in saved}
    checked_ids = {q for q in found["complete"] if q not in found["waiting"]} - unchecked
    # Answers of other questions are left out, so opening the page cannot show the
    # person who checks a price that is still to be checked.
    answers = [{key: a[key] for key in
                ("question_id", "source", "language", "repeat", "searched", "time_utc", "text")}
               for a in extract.load_run_answers(run_dir) if a["question_id"] in checked_ids]
    plan = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    questions = {}
    for q in storage.load_questions(settings.QUESTION_LISTS[plan["question_list_version"]]):
        item = questions.setdefault(q["question_id"], {
            "id": q["question_id"], "category": q["category"], "text": {}})
        item["text"][q["language"]] = q["question_text"]

    data = assemble(run_dir.name, list(questions.values()), claims, found["gaps"], answers, checked_ids)
    stop_if_sample(data, settings.SAMPLE_PATH)
    return data


def make_brands(run_dir, data):
    """The brand report. It uses every question whose planned answers are all saved and read,
    also before its products are checked, so it holds no AI price for an unchecked product."""
    found = check.picks(run_dir)
    ready = [q for q in data["questions"] if q["id"] in found["complete"] and q["id"] not in found["waiting"]]
    answers = [a for a in extract.load_run_answers(run_dir)
               if a["question_id"] in {q["id"] for q in ready} and (a["question_id"], a["source"]) in found["whole"]]
    questions = [{key: q[key] for key in ("id", "category", "text")} for q in ready]
    report = brands.report(run_dir.name, questions, answers, found["rows"], data["claims"], data["built_at"])
    stop_if_sample(report, settings.SAMPLE_PATH)
    return report


def build(run_dir, site_dir=settings.SITE_DIR):
    data = make_data(run_dir)
    files = {"data.json": data, "brands.json": make_brands(run_dir, data)}  # both, before one is written
    site_dir.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (site_dir / name).write_text(json.dumps(content, ensure_ascii=False, indent=1) + "\n",
                                     encoding="utf-8", newline="\n")
    return data


def stop_unless_ready(runs_dir=settings.RUNS_DIR, site_dir=settings.SITE_DIR):
    """The last check before publishing. Both files must be what the saved checks give today."""
    for name in ("data.json", "brands.json"):
        if not (site_dir / name).exists():
            sys.exit(f"Stopped: site/{name} is missing. Build it first.")
    try:
        data, report = (json.loads((site_dir / name).read_text(encoding="utf-8"))
                        for name in ("data.json", "brands.json"))
        run_dir = extract.run_folder(data["run_id"], runs_dir) if not data["sample"] else None
    except (ValueError, KeyError, TypeError):
        sys.exit("Stopped: site/data.json or site/brands.json cannot be read.")
    stop_if_sample(data, settings.SAMPLE_PATH)
    fresh = make_data(run_dir)
    if {**data, "built_at": ""} != {**fresh, "built_at": ""}:
        sys.exit("Stopped: site/data.json does not match the saved answers and checks. Build it again.")
    if report != {**make_brands(run_dir, fresh), "built_at": data["built_at"]}:
        sys.exit("Stopped: site/brands.json does not match the saved answers and checks. Build it again.")
    return data


def main(argv=None, runs_dir=settings.RUNS_DIR, site_dir=settings.SITE_DIR):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--run")
    what.add_argument("--check", action="store_true", help="may the saved file be published?")
    args = parser.parse_args(argv)
    if args.check:
        stop_unless_ready(runs_dir, site_dir)
        print("site/data.json and site/brands.json are real, complete and up to date.")
        return 0
    totals = build(extract.run_folder(args.run, runs_dir), site_dir)["totals"]
    print(f"site/data.json and site/brands.json written: {totals['questions_checked']} of {totals['questions']} "
          f"questions checked, {totals['claims']} claims.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
