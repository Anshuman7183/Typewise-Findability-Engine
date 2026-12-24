"""Check the question list and every saved run: python -m sifarish.validate"""

import json
import sys
from collections import Counter

from . import settings, storage

QUESTION_COUNT = 30


def check_questions(rows):
    errors = []
    if len(rows) != QUESTION_COUNT:
        errors.append(f"expected {QUESTION_COUNT} questions, found {len(rows)}")
    if rows and list(rows[0]) != storage.QUESTION_COLUMNS:
        errors.append(f"columns must be {', '.join(storage.QUESTION_COLUMNS)}")
        return errors
    for number, row in enumerate(rows, start=1):
        if row["question_id"] != f"S{number:03d}":
            errors.append(f"row {number}: question_id should be S{number:03d}")
        if not all((row[column] or "").strip() for column in storage.QUESTION_COLUMNS):
            errors.append(f"row {number}: a field is empty")
    texts = Counter(row["question_text"] for row in rows)
    errors += [f"duplicate question: {text}" for text, count in texts.items() if count > 1]
    if len({row["list_version"] for row in rows}) > 1:
        errors.append("list_version differs between rows")
    return errors


def check_record(record, plan, question_ids):
    """Problems with one saved line."""
    absent = [field for field in storage.ANSWER_FIELDS if field not in record]
    if absent:
        return [f"missing fields: {', '.join(absent)}"]
    provider = plan["providers"].get(record["provider"])
    problems = []
    if provider is None:
        return [f"unknown provider {record['provider']}"]
    if record["run_id"] != plan["run_id"]:
        problems.append("run_id does not match the folder")
    if record["question_id"] not in question_ids:
        problems.append(f"unknown question {record['question_id']}")
    if record["repeat"] not in range(1, plan["repeats"] + 1):
        problems.append(f"repeat {record['repeat']} is out of range")
    if record["requested_model"] != provider["model"]:
        problems.append("model differs from the run plan")
    if not record["time_utc"] or not record["settings"]:
        problems.append("time_utc or settings is empty")
    if record["status"] == "ok":
        if not record["answer_text"] or not record["model"]:
            problems.append("status is ok but the answer or model name is empty")
    elif record["status"] == "failed":
        if not record["error"]:
            problems.append("status is failed but no error is recorded")
    else:
        problems.append(f"unknown status {record['status']}")
    return problems


def check_run(run_dir, questions):
    """Returns (errors, {provider: counts of done, failed and missing answers})."""
    plan_path = run_dir / "run.json"
    if not plan_path.exists():
        return ["run.json is missing"], {}
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        version, repeats, names = plan["question_list_version"], plan["repeats"], list(plan["providers"])
    except (ValueError, KeyError, TypeError):
        return ["run.json cannot be read"], {}

    errors = []
    if plan.get("run_id") != run_dir.name:
        errors.append("run.json run_id does not match the folder")
    if questions and version != questions[0].get("list_version"):
        errors.append(f"run used question list {version}, which is not the current list")
    records, bad_lines = storage.load_answers(run_dir / "answers.jsonl")
    errors += [f"line {number} is not valid JSON" for number in bad_lines]

    question_ids = {row.get("question_id") for row in questions}
    for number, record in enumerate(records, start=1):
        errors += [f"record {number}: {problem}" for problem in check_record(record, plan, question_ids)]

    ok = Counter(storage.answer_key(r) for r in records if r.get("status") == "ok")
    errors += [f"duplicate answer: {key}" for key, count in ok.items() if count > 1]
    failed = {storage.answer_key(r) for r in records if r.get("status") == "failed"} - set(ok)

    expected = len(questions) * repeats
    counts = {}
    for name in names:
        done = sum(1 for key in ok if key[0] == name)
        bad = sum(1 for key in failed if key[0] == name)
        counts[name] = {"done": done, "failed": bad, "missing": expected - done - bad}
    return errors, counts


def main(questions_path=settings.QUESTIONS_PATH, runs_dir=settings.RUNS_DIR):
    questions = storage.load_questions(questions_path)
    errors = check_questions(questions)
    print(f"questions.csv: {len(questions)} questions, {len(errors)} errors")

    run_dirs = sorted(p for p in runs_dir.iterdir() if p.is_dir()) if runs_dir.exists() else []
    if not run_dirs:
        print("No runs saved yet.")
    for run_dir in run_dirs:
        run_errors, counts = check_run(run_dir, questions)
        print(f"\nRun {run_dir.name}: {len(run_errors)} errors")
        for name, count in counts.items():
            print(f"  {name}: {count['done']} done, {count['failed']} failed, {count['missing']} missing")
        errors += [f"{run_dir.name}: {error}" for error in run_errors]

    for error in errors:
        print(f"ERROR {error}")
    print("\nResult: " + ("problems found" if errors else "all checks passed"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
