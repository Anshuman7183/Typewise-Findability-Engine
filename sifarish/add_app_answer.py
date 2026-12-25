"""Save answers you copy by hand from the apps: python -m sifarish.add_app_answer"""

import argparse
import random
import subprocess
import sys
from datetime import datetime, timezone

from . import settings, storage


def pick_questions(questions):
    """The same questions every time: at least a few from each category, by a fixed seed."""
    by_category = {}
    for q in questions:
        if q["language"] == "en":
            by_category.setdefault(q["category"], []).append(q["question_id"])
    pick = random.Random(settings.APP_SEED)
    chosen = [i for ids in by_category.values() for i in pick.sample(ids, settings.APP_MIN_PER_CATEGORY)]
    rest = [i for ids in by_category.values() for i in ids if i not in chosen]
    chosen += pick.sample(rest, settings.APP_QUESTION_COUNT - len(chosen))
    return sorted(chosen)


def _powershell(command, data=None):
    return subprocess.run(["powershell", "-NoProfile", "-Command", command],
                          input=data, capture_output=True, check=True).stdout


def copy_to_clipboard(text):
    # Passed as UTF-8 bytes and decoded inside PowerShell, so the rupee sign survives.
    _powershell("$m = New-Object IO.MemoryStream; [Console]::OpenStandardInput().CopyTo($m); "
                "Set-Clipboard -Value ([Text.Encoding]::UTF8.GetString($m.ToArray()))",
                text.encode("utf-8"))


def read_clipboard():
    out = _powershell("[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-Clipboard -Raw")
    return out.decode("utf-8", "replace").replace("\r\n", "\n").strip()


def choose(ask, prompt, options):
    """Ask until the reply is one of the options. Returns None to stop."""
    while True:
        reply = ask(prompt).strip().lower()
        if reply == "q":
            return None
        if reply in options:
            return options[reply]


def read_answer(ask, read, question):
    """The pasted answer, or None if it was not confirmed."""
    reply = ask("Copy the whole answer in the app, then press Enter (or type p to paste here): ")
    if reply.strip().lower() == "p":
        print("Paste the answer, then type END on its own line and press Enter.")
        lines = []
        while (line := ask("")).strip() != "END":
            lines.append(line)
        text = "\n".join(lines).strip()
    else:
        text = read()
    if not text or text == question:
        print("No answer found (the clipboard still holds the question?). Nothing saved.")
        return None
    print(f"\n{len(text)} characters. It starts:\n{text[:200]}\n\nIt ends:\n{text[-200:]}\n")
    print("Check it has no personal details (your name, city, account or past chats).")
    return text if ask("Save this? (y/n): ").strip().lower() == "y" else None


def main(argv=None, ask=input, copy=copy_to_clipboard, read=read_clipboard,
         runs_dir=settings.RUNS_DIR, questions_path=settings.QUESTIONS_PATH):
    parser = argparse.ArgumentParser(prog="python -m sifarish.add_app_answer", description=__doc__)
    parser.add_argument("--run", required=True, help="run ID, for example 2026-W52-main")
    run_id = parser.parse_args(argv).run
    if not storage.RUN_ID.fullmatch(run_id):
        parser.error("--run must look like 2026-W52-main")
    run_dir = runs_dir / run_id
    if (run_dir / storage.TRIAL_MARKER).exists():
        print(f"{run_id} is a trial run. Use the ID of the real run.")
        return 1
    path = run_dir / "app_answers.jsonl"
    questions = storage.load_questions(questions_path)
    chosen = pick_questions(questions)
    items = [q for q in questions if q["question_id"] in chosen]
    total = len(items) * len(settings.APPS)

    for question in items:
        while True:
            saved = {(r.get("app"), r.get("question_id"), r.get("language"))
                     for r in storage.load_answers(path)[0]}
            left = [a for a in settings.APPS
                    if (a, question["question_id"], question["language"]) not in saved]
            if not left:
                break
            copy(question["question_text"])
            print(f"\n[{len(saved)} of {total} saved] {question['question_id']} {question['language']}"
                  f"\n{question['question_text']}\n(Copied. Open a TEMPORARY chat and paste it.)")
            menu = {str(n): app for n, app in enumerate(settings.APPS, 1) if app in left}
            names = ", ".join(f"{n} = {app}" for n, app in menu.items())
            app = choose(ask, f"Which app? {names}, q = stop: ", menu)
            if app is None:
                print("Stopped. Run the same command to continue.")
                return 0
            searched = choose(ask, "Did it search the web? y = yes, n = no, u = unsure: ",
                              {"y": "yes", "n": "no", "u": "unsure"})
            if searched is None:
                print("Stopped. Run the same command to continue.")
                return 0
            text = read_answer(ask, read, question["question_text"])
            if text is None:
                continue
            storage.append_answer(path, {
                "run_id": run_id,
                "question_id": question["question_id"],
                "language": question["language"],
                "question_text": question["question_text"],
                "app": app,
                "searched": searched,
                "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "answer_text": text,
            })
            print("Saved.")
    print(f"All {total} app answers are saved.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.stdin.reconfigure(errors="replace")
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Saved answers are kept; run the same command to continue.")
        sys.exit(130)
