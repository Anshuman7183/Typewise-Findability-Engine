"""Read the question list and read or add saved answers. Nothing here rewrites a file."""

import csv
import json
import os
import re

QUESTION_COLUMNS = ["question_id", "category", "language", "question_text", "list_version"]
ANSWER_FIELDS = [
    "run_id", "question_id", "repeat", "provider", "requested_model", "model",
    "settings", "time_utc", "answer_text", "finish_reason", "cut_off", "tokens",
    "status", "error",
]
# Added for question list v2 (run format 2).
NEW_ANSWER_FIELDS = ["language", "question_text", "searched", "sources"]
APP_FIELDS = [
    "run_id", "question_id", "language", "question_text", "app", "searched",
    "time_utc", "answer_text",
]
# Added with the date message and search evidence (run format 3).
FORMAT_3_FIELDS = ["system_message", "search_queries", "search_steps"]
EVIDENCE_FILE = "search_evidence.jsonl"  # other websites' text; ignored by git
TRIAL_MARKER = "TRIAL"
RUN_ID = re.compile(r"\d{4}-W\d{2}(-[a-z0-9]+)?")


def week_id(moment):
    year, week, _ = moment.isocalendar()
    return f"{year}-W{week:02d}"


def load_questions(path):
    """The first list (v1) had no language column; all of it was English."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return [{"language": "en", **row} for row in csv.DictReader(handle)]


def load_answers(path):
    """Returns (records, numbers of the lines that are not readable)."""
    records, bad_lines = [], []
    if not path.exists():
        return records, bad_lines
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                records.append(record) if isinstance(record, dict) else bad_lines.append(number)
            except ValueError:
                bad_lines.append(number)
    return records, bad_lines


def answer_key(record):
    return (record.get("provider"), record.get("question_id"),
            record.get("language", "en"), record.get("repeat"))


def done_keys(records):
    return {answer_key(r) for r in records if r.get("status") == "ok"}


def append_answer(path, record):
    """Add one line at the end of the file and make sure it reaches the disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # If an earlier write was interrupted, start on a new line.
    needs_newline = path.exists() and path.stat().st_size > 0 and not path.read_bytes().endswith(b"\n")
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(("\n" if needs_newline else "") + json.dumps(record, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def write_new_json(path, data):
    """Write a file only if it does not exist yet (mode "x" refuses to overwrite)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(data, indent=2) + "\n")
