"""Check the question list and every saved run: python -m sifarish.validate"""

import json
import sys
from collections import Counter

from . import check, extract, found, gate, settings, shops, sources, storage

QUESTION_COUNT = 20
LANGUAGES = ["en", "hinglish"]


def check_questions(rows):
    """The current list: every question once in each language."""
    errors = []
    if rows and list(rows[0]) != storage.QUESTION_COLUMNS and set(rows[0]) != set(storage.QUESTION_COLUMNS):
        return [f"columns must be {', '.join(storage.QUESTION_COLUMNS)}"]
    pairs = Counter((row["question_id"], row["language"]) for row in rows)
    wanted = [(f"S{n:03d}", language) for n in range(1, QUESTION_COUNT + 1) for language in LANGUAGES]
    errors += [f"missing question: {i} {language}" for i, language in wanted if (i, language) not in pairs]
    errors += [f"unexpected question: {i} {language}" for i, language in pairs if (i, language) not in wanted]
    errors += [f"duplicate question: {i} {language}" for (i, language), n in pairs.items() if n > 1]
    texts = Counter(row["question_text"] for row in rows)
    errors += [f"duplicate question text: {text}" for text, n in texts.items() if n > 1]
    for row in rows:
        if not all((row[column] or "").strip() for column in storage.QUESTION_COLUMNS):
            errors.append(f"{row['question_id']}: a field is empty")
    if len({row["list_version"] for row in rows}) > 1:
        errors.append("list_version differs between rows")
    return errors


def check_record(record, plan, texts):
    """Problems with one saved API answer. `texts` maps (question, language) to its text."""
    new = plan.get("format", 1) >= 2
    fields = storage.ANSWER_FIELDS + (storage.NEW_ANSWER_FIELDS if new else [])
    if plan.get("format", 1) >= 3:
        fields = fields + storage.FORMAT_3_FIELDS
    absent = [field for field in fields if field not in record]
    if absent:
        return [f"missing fields: {', '.join(absent)}"]
    provider = plan["providers"].get(record["provider"])
    if provider is None:
        return [f"unknown provider {record['provider']}"]
    problems = []
    key = (record["question_id"], record.get("language", "en"))
    if record["run_id"] != plan["run_id"]:
        problems.append("run_id does not match the folder")
    if key not in texts:
        problems.append(f"unknown question {key[0]} {key[1]}")
    elif new and record["question_text"] != texts[key]:
        problems.append("question_text differs from the list")
    if record["repeat"] not in range(1, provider.get("repeats", plan.get("repeats", 0)) + 1):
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


def check_app_answers(run_dir, texts):
    """Returns (errors, number of hand-copied answers)."""
    records, bad_lines = storage.load_answers(run_dir / "app_answers.jsonl")
    errors = [f"app answers line {n} is not valid JSON" for n in bad_lines]
    seen = Counter()
    for number, record in enumerate(records, start=1):
        absent = [field for field in storage.APP_FIELDS if not record.get(field)]
        if absent:
            errors.append(f"app answer {number}: missing {', '.join(absent)}")
            continue
        key = (record["app"], record["question_id"], record["language"])
        seen[key] += 1
        if record["app"] not in settings.APPS:
            errors.append(f"app answer {number}: unknown app {record['app']}")
        if texts.get(key[1:]) != record["question_text"]:
            errors.append(f"app answer {number}: question does not match the list")
    errors += [f"duplicate app answer: {key}" for key, n in seen.items() if n > 1]
    return errors, len(seen)


def check_checks(run_dir):
    """Problems in the Stage 2 files of one run (data/checks/<run>/)."""
    folder = extract.checks_dir(run_dir.name, run_dir.parent)
    if not folder.is_dir():
        return []
    errors, lines = [], {}
    for name in ("claims", "extraction_review", "found", "checks", "source_checks", "gate"):
        lines[name], bad = storage.load_answers(folder / f"{name}.jsonl")
        errors += [f"{name}.jsonl line {n} is not valid JSON" for n in bad]
    answer_ids = {a["answer_id"] for a in extract.load_run_answers(run_dir)}
    ids = Counter(r["claim_id"] for r in lines["claims"] if "claim_id" in r)
    errors += [f"claim listed twice: {i}" for i, n in ids.items() if n > 1]
    for name in ("claims", "extraction_review"):
        errors += [f"{name}: no such answer {r.get('answer_id')}" for r in lines[name]
                   if r.get("answer_id") not in answer_ids]
    errors += [f"extraction review without a verdict: {r.get('answer_id')}"
               for r in lines["extraction_review"]
               if r.get("verdict") not in ("right", "corrected") or "correct" not in r]
    errors += [f"extraction review by an unknown reader: {r.get('answer_id')}"
               for r in lines["extraction_review"]
               if r.get("reader", extract.PERSON) not in (extract.PERSON, extract.CLAUDE)]
    errors += [f"found {r.get('number')}: {problem}" for r in lines["found"]
               for problem in found.problems(r)]
    for r in lines["checks"]:
        where = f"check of {r.get('claim_id')}"
        try:
            expected = check.compare(r["price_low"], r["price_high"], r["storage"],
                                     r["status"], r["prices_seen"])
            if r["status"] not in check.STATUSES.values():
                errors.append(f"{where}: unknown status")
            if (r["result"], r["difference_percent"]) != expected:
                errors.append(f"{where}: the result does not follow from the prices")
            if r["status"] == check.NO_SUCH and (len(set(r["links"])) < 2 or not r["note"]):
                errors.append(f"{where}: needs two different links and a note")
            if r["status"] in (check.SOLD, check.NOT_ON_SALE, check.NEVER_SOLD) and not (
                    r["links"] and r["seller"]):
                errors.append(f"{where}: needs a link and a shop or brand name")
            if r["status"] == check.TOO_VAGUE and not r["note"]:
                errors.append(f"{where}: needs a note")
            if not isinstance(r["blind"], bool):
                errors.append(f"{where}: blind must be true or false")
            if r["confirmed_by"] != extract.PERSON or r["found_by"] not in (
                    extract.PERSON, extract.CLAUDE):
                errors.append(f"{where}: who found and confirmed it is missing")
            if not r["checked_at"]:
                errors.append(f"{where}: no date")
        except (KeyError, TypeError):
            errors.append(f"{where}: a field is missing or wrong")
    for r in lines["source_checks"]:
        # Only these fields: this file must never hold the text of a page.
        if (set(r) != set(sources.FIELDS) or r["result"] not in sources.RESULTS
                or r["method"] not in ("auto", "hand")):
            errors.append(f"source check of {r.get('claim_id')}: unexpected field or value")
    for r in lines["gate"]:  # the same here, and no price either
        if (set(r) != set(gate.FIELDS) or r["reason"] not in gate.REASONS
                or (r["decision"] == gate.PASS) != (r["reason"] == gate.GOOD)):
            errors.append(f"code check of {r.get('claim_id')}: unexpected field or value")
        elif r["decision"] == gate.PASS and shops.page_type(r["url"]) != shops.PRODUCT:
            errors.append(f"code check of {r['claim_id']}: passed, but the link is not a product page")
    return errors


def check_not_mixed(run_id, plan):
    """The fix test has its own source and its own run. Neither may appear with the others."""
    fix, names = settings.FIX_PROVIDER["name"], list(plan["providers"])
    if not settings.is_fix_run(run_id):
        return [f"{fix} belongs only in a fix run"] if fix in names else []
    if names != [fix]:
        return [f"a fix run may hold only {fix}"]
    if plan["providers"][fix]["settings"]["system_prompt"] != settings.FIX_SYSTEM_MESSAGE:
        return ["the rules are not the ones this run was started with"]
    return []


def check_run(run_dir):
    """Returns (errors, {source: counts of done, failed and missing answers})."""
    errors, counts = [], {}
    plan_path = run_dir / "run.json"
    if not plan_path.exists():
        if (run_dir / "app_answers.jsonl").exists():
            version = storage.load_questions(settings.QUESTIONS_PATH)[0]["list_version"]
            plan = None
        else:
            return ["run.json is missing"], {}
    else:
        try:
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            version, names = plan["question_list_version"], list(plan["providers"])
        except (ValueError, KeyError, TypeError):
            return ["run.json cannot be read"], {}
    if version not in settings.QUESTION_LISTS:
        return [f"unknown question list {version}"], {}
    questions = storage.load_questions(settings.QUESTION_LISTS[version])
    texts = {(q["question_id"], q["language"]): q["question_text"] for q in questions}

    if plan:
        if plan.get("run_id") != run_dir.name:
            errors.append("run.json run_id does not match the folder")
        errors += check_not_mixed(run_dir.name, plan)
        records, bad_lines = storage.load_answers(run_dir / "answers.jsonl")
        errors += [f"line {number} is not valid JSON" for number in bad_lines]
        for number, record in enumerate(records, start=1):
            errors += [f"record {number}: {p}" for p in check_record(record, plan, texts)]
        ok = Counter(storage.answer_key(r) for r in records if r.get("status") == "ok")
        errors += [f"duplicate answer: {key}" for key, n in ok.items() if n > 1]
        failed = {storage.answer_key(r) for r in records if r.get("status") == "failed"} - set(ok)
        evidence_path = run_dir / storage.EVIDENCE_FILE
        if plan.get("format", 1) >= 3 and evidence_path.exists():  # only on the collecting computer
            link = ("provider", "question_id", "language", "repeat", "time_utc")
            have = {tuple(e.get(k) for k in link) for e in storage.load_answers(evidence_path)[0]}
            errors += [f"search answer without evidence: {storage.answer_key(r)}" for r in records
                       if r.get("searched") and tuple(r.get(k) for k in link) not in have]
        for name in names:
            source = plan["providers"][name]
            ids = source.get("question_ids")
            asked = sum(1 for i, _ in texts if ids is None or i in ids)
            expected = asked * source.get("repeats", plan.get("repeats", 0))
            done = sum(1 for key in ok if key[0] == name)
            bad = sum(1 for key in failed if key[0] == name)
            counts[name] = {"done": done, "failed": bad, "missing": expected - done - bad}

    if (run_dir / "app_answers.jsonl").exists():
        app_errors, done = check_app_answers(run_dir, texts)
        errors += app_errors
        expected = settings.APP_QUESTION_COUNT * 2 * len(settings.APPS)
        counts["apps"] = {"done": done, "failed": 0, "missing": expected - done}
    return errors, counts


def main(questions_path=settings.QUESTIONS_PATH, runs_dir=settings.RUNS_DIR):
    questions = storage.load_questions(questions_path)
    errors = check_questions(questions)
    print(f"questions.csv: {len(questions)} rows, {len(errors)} errors")

    run_dirs = sorted(p for p in runs_dir.iterdir() if p.is_dir()) if runs_dir.exists() else []
    if not run_dirs:
        print("No runs saved yet.")
    for run_dir in run_dirs:
        run_errors, counts = check_run(run_dir)
        run_errors += check_checks(run_dir)
        trial = " (trial, not used in results)" if (run_dir / storage.TRIAL_MARKER).exists() else ""
        print(f"\nRun {run_dir.name}{trial}: {len(run_errors)} errors")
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
