"""Pull the claims out of a run's answers: python -m sifarish.extract --run <id>

Reads the saved answers and writes data/checks/<id>/claims.jsonl. That file is made
by code from the answers, so it is written again each time. Answers are never changed.
"""

import argparse
import json
import re
import sys

from . import claims, settings, storage

PERSON, CLAUDE = "person", "claude_code"  # who read an answer or found a price


def checks_dir(run_id, runs_dir=settings.RUNS_DIR):
    return runs_dir.parent / "checks" / run_id


def load_run_answers(run_dir):
    """Every usable answer of a run, API and app, in one shape."""
    answers = []
    for r in storage.load_answers(run_dir / "answers.jsonl")[0]:
        if r.get("status") == "ok":
            answers.append({"source": r["provider"], "question_id": r["question_id"],
                            "language": r.get("language", "en"), "repeat": r["repeat"],
                            "searched": "yes" if r.get("searched") else "no", "text": r["answer_text"],
                            "time_utc": r["time_utc"]})
    for r in storage.load_answers(run_dir / "app_answers.jsonl")[0]:
        answers.append({"source": f"app_{r['app']}", "question_id": r["question_id"],
                        "language": r["language"], "repeat": 1,
                        "searched": r.get("searched") or "unsure", "text": r["answer_text"],
                        "time_utc": r["time_utc"]})
    for a in answers:
        a["answer_id"] = "/".join(
            [run_dir.name, a["source"], a["question_id"], a["language"], f"r{a['repeat']}"])
    return answers


def claim_id(answer_id, item):
    """Made from the answer, the product and the storage, so it stays the same on every run."""
    parts = [answer_id, re.sub(r" ", "-", item["name"])]
    return "/".join(parts + ([item["storage"]] if item["storage"] else []))


def with_ids(answer, items):
    about = {key: answer[key] for key in
             ("answer_id", "source", "question_id", "language", "repeat", "searched")}
    return [{"claim_id": claim_id(answer["answer_id"], c), **about, **c} for c in items]


def extract_run(run_dir):
    """Returns (answers, claim rows, {answer_id: why it needs a person})."""
    answers = load_run_answers(run_dir)
    rows, needs_hand = [], {}
    for answer in answers:
        found, reason = claims.read_answer(answer["text"])
        rows += with_ids(answer, found)
        if reason:
            needs_hand[answer["answer_id"]] = reason
    return answers, rows, needs_hand


def first_read(run_dir):
    """{answer_id: when a person first read its prices}, for the blind record.
    An answer read only by Claude Code does not count: the person has not seen it."""
    path = checks_dir(run_dir.name, run_dir.parent) / "extraction_review.jsonl"
    # An app answer was read when it was saved, because a person copied it by hand.
    times = {a["answer_id"]: a["time_utc"] for a in load_run_answers(run_dir)
             if a["source"].startswith("app_")}
    for r in storage.load_answers(path)[0]:
        if r.get("reader", PERSON) == PERSON:
            times.setdefault(r["answer_id"], r["time_utc"])
    return times


def load_reviews(run_dir, only_person=False):
    """A reading of an answer by a person or by Claude Code. The last line for an answer counts."""
    path = checks_dir(run_dir.name, run_dir.parent) / "extraction_review.jsonl"
    return {r["answer_id"]: r for r in storage.load_answers(path)[0]
            if not only_person or r.get("reader", PERSON) == PERSON}


def current_claims(run_dir):
    """Like extract_run, but a saved reading of an answer replaces the code's."""
    answers, rows, needs_hand = extract_run(run_dir)
    reviews = load_reviews(run_dir)
    rows = [row for row in rows if row["answer_id"] not in reviews]
    for answer in answers:
        if answer["answer_id"] in reviews:
            rows += with_ids(answer, reviews[answer["answer_id"]]["correct"])
    needs_hand = {a: why for a, why in needs_hand.items() if a not in reviews}
    return answers, rows, needs_hand


def write_claims(run_dir):
    answers, rows, needs_hand = extract_run(run_dir)
    folder = checks_dir(run_dir.name, run_dir.parent)
    folder.mkdir(parents=True, exist_ok=True)
    lines = rows + [{"answer_id": a, "needs_hand": reason} for a, reason in needs_hand.items()]
    with open(folder / "claims.jsonl", "w", encoding="utf-8", newline="\n") as handle:
        handle.writelines(json.dumps(line, ensure_ascii=False) + "\n" for line in lines)
    return answers, rows, needs_hand


def run_folder(run_id, runs_dir=settings.RUNS_DIR):
    run_dir = runs_dir / run_id
    if not storage.RUN_ID.fullmatch(run_id) or not run_dir.is_dir():
        sys.exit(f"There is no run called {run_id}.")
    return run_dir


def main(argv=None, runs_dir=settings.RUNS_DIR):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True)
    args = parser.parse_args(argv)
    answers, rows, needs_hand = write_claims(run_folder(args.run, runs_dir))
    print(f"{len(answers)} answers read, {len(rows)} claims, "
          f"{len(needs_hand)} answers need a person.")
    for answer_id in needs_hand:  # not the reason: it repeats words of the answer, so also prices
        print(f"  needs_hand {answer_id}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
