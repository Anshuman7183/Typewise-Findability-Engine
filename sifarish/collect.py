"""Ask every question to every model and save each answer: python -m sifarish.collect"""

import argparse
import json
import math
import sys
import time
from datetime import datetime, timedelta, timezone

from . import providers, settings, storage

INDIA = timezone(timedelta(hours=5, minutes=30))


def read_env(path):
    """Read KEY=value lines from .env. Keys are read from this file only."""
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            name, separator, value = line.strip().partition("=")
            if separator and not name.startswith("#"):
                values[name.strip()] = value.strip().strip("\"'")
    return values


def scrub(text, env):
    """Remove keys from any text that will be saved or printed."""
    for secret in env.values():
        if secret:
            text = text.replace(secret, "[removed]")
    return text[:500]


def missing_keys(provider, env):
    names = [provider["key_env"], provider.get("account_env")]
    return [name for name in names if name and not env.get(name)]


def current_plan(run_id, questions, trial):
    """What this run asks. Saved once per run so that one run never mixes settings."""
    plan = {"run_id": run_id, "format": 3,
            "question_list_version": questions[0]["list_version"], "providers": {}}
    for p in settings.providers_for(run_id):
        search = p.get("web_search", False)
        plan["providers"][p["name"]] = {
            "model": p["model"],
            "repeats": p["repeats"],
            # None means every question. A trial always searches every question it asks.
            "question_ids": settings.SEARCH_QUESTION_IDS if search and not trial else None,
            "settings": {
                "temperature": settings.TEMPERATURE,
                "max_output_tokens": settings.MAX_OUTPUT_TOKENS,
                "system_prompt": p.get("system_message", settings.SYSTEM_MESSAGE),
                "web_search": search,
                **p.get("extra", {}),
            },
        }
    return plan


def capped_send(send, provider, log_path):
    """Count requests in the last 24 hours and stop at our own daily cap."""
    cap = provider.get("daily_cap")
    if not cap:
        return send

    def counted(url, headers, body):
        now = time.time()
        recent = [r for r in storage.load_answers(log_path)[0]
                  if r["provider"] == provider["name"] and now - r["time"] < 86400]
        if len(recent) >= cap:
            raise providers.DailyLimit(f"our own cap of {cap} requests in 24 hours is reached")
        storage.append_answer(log_path, {"provider": provider["name"], "time": now})
        return send(url, headers, body)

    return counted


def system_message(moment, text=None):
    day = moment.astimezone(INDIA)
    return (text or settings.SYSTEM_MESSAGE).format(date=f"{day.day} {day:%B %Y}")


def ask(provider, question, env, send, sleep):
    """One answer, with at most MAX_RETRIES retries. Returns (reply, date message sent)."""
    retries = 0
    while True:
        message = system_message(datetime.now(timezone.utc), provider.get("system_message"))
        try:
            status, headers, text = send(*providers.build_request(provider, question, env, message))
            providers.raise_for_status(status, headers, text)
            return providers.parse_reply(provider, text), message
        except providers.RateLimited as error:
            if retries == settings.MAX_RETRIES:
                raise providers.DailyLimit(str(error)) from error
            sleep(error.wait_seconds)
        except providers.TemporaryError:
            if retries == settings.MAX_RETRIES:
                raise
            sleep(5 * 2 ** retries)
        retries += 1


def make_record(plan, provider, question, repeat, result, message, error):
    result = result or {}
    return {
        "run_id": plan["run_id"],
        "question_id": question["question_id"],
        "language": question["language"],
        "question_text": question["question_text"],
        "system_message": message,
        "repeat": repeat,
        "provider": provider["name"],
        "requested_model": provider["model"],
        "model": result.get("model"),
        "settings": plan["providers"][provider["name"]]["settings"],
        "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "answer_text": result.get("answer_text", ""),
        "finish_reason": result.get("finish_reason"),
        "cut_off": result.get("cut_off"),
        "tokens": result.get("tokens"),
        "searched": result.get("searched"),
        "sources": result.get("sources", []),
        "search_queries": result.get("search_queries", []),
        "search_steps": result.get("search_steps", []),
        "status": "failed" if error else "ok",
        "error": error,
    }


def save(run_dir, record, result):
    """The search evidence is written first, so an answer is never saved without it."""
    if result and result.get("executed_tools"):
        link = {key: record[key] for key in
                ("run_id", "provider", "question_id", "language", "repeat", "time_utc")}
        storage.append_answer(run_dir / storage.EVIDENCE_FILE,
                              {**link, "executed_tools": result["executed_tools"]})
    storage.append_answer(run_dir / "answers.jsonl", record)


def groq_used(runs_dir):
    """(tokens, requests) of saved gpt-oss answers in the last 24 hours, over all runs."""
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    tokens = requests = 0
    for path in runs_dir.glob("*/answers.jsonl"):
        for r in storage.load_answers(path)[0]:
            if (r.get("provider") in ("groq", *settings.AVERAGE_TOKENS)
                    and datetime.fromisoformat(r["time_utc"]) >= since):
                tokens += (r.get("tokens") or {}).get("total") or 0
                requests += 1
    return tokens, requests


def too_little_left(tasks, runs_dir):
    """Why a new question should not be started today, or None."""
    groq = [p["name"] for p, _, _ in tasks if p["name"] in settings.AVERAGE_TOKENS]
    tokens, requests = groq_used(runs_dir)
    need = sum(settings.AVERAGE_TOKENS[name] for name in groq)
    if groq and tokens + need > settings.GROQ_TOKENS_PER_DAY:
        return f"Groq: about {need} tokens needed, about {max(0, settings.GROQ_TOKENS_PER_DAY - tokens)} left"
    if groq and requests + len(groq) > settings.GROQ_REQUESTS_PER_DAY:
        return "Groq: not enough requests left in the last 24 hours"
    log = storage.load_answers(runs_dir / "request_log.jsonl")[0]
    for provider in settings.PROVIDERS:
        cap = provider.get("daily_cap")
        wanted = sum(1 for p, _, _ in tasks if p["name"] == provider["name"])
        recent = sum(1 for r in log if r["provider"] == provider["name"] and time.time() - r["time"] < 86400)
        if cap and wanted and recent + wanted > cap:
            return f"{provider['name']}: {max(0, cap - recent)} of our {cap} daily requests left"
    return None


def answer_one(plan, provider, question, repeat, run_dir, env, send, sleep):
    """Ask once and save. Returns "ok", "failed", "limit" or "setup"."""
    name = provider["name"]
    result, message, error = None, None, None
    try:
        result, message = ask(provider, question["question_text"], env, send, sleep)
        if not result["answer_text"].strip():
            error = f"empty answer (finish reason: {result['finish_reason']})"
    except providers.DailyLimit as limit:
        print(f"{name}: free limit reached.\n  {scrub(str(limit), env)}")
        return "limit"
    except providers.SetupError as problem:
        print(f"{name}: setup problem.\n  {scrub(str(problem), env)}")
        return "setup"
    except (providers.RequestError, providers.TemporaryError) as failure:
        error = scrub(str(failure), env)
        message = system_message(datetime.now(timezone.utc), provider.get("system_message"))
    save(run_dir, make_record(plan, provider, question, repeat, result, message, error), result)
    print(f"{name} {question['question_id']} {question['language']} repeat {repeat}: "
          f"{'failed - ' + error if error else 'saved'}", flush=True)
    return "failed" if error else "ok"


def expected_tasks(plan, questions, ids, only=None):
    """Every (source, question, repeat) of this run, one question ID at a time."""
    return {
        question_id: [
            (p, q, repeat)
            for p in settings.providers_for(plan["run_id"])
            if (only in (None, p["name"])
                and question_id in (plan["providers"][p["name"]]["question_ids"] or ids))
            for repeat in range(1, p["repeats"] + 1)
            for q in questions if q["question_id"] == question_id
        ]
        for question_id in ids
    }


def nights(times):
    """The nights these UTC times fall in. A night is noon to noon in India."""
    return {(datetime.fromisoformat(t).astimezone(INDIA) - timedelta(hours=12)).date() for t in times}


def nights_are_over(run_dir, now):
    """The fix test stops after FIX_NIGHTS nights in which an answer was saved."""
    used = nights(r["time_utc"] for r in storage.load_answers(run_dir / "answers.jsonl")[0]
                  if r["status"] == "ok")
    return len(used - nights([now.isoformat()])) >= settings.FIX_NIGHTS


def missing(tasks, done):
    return [(p, q, r) for p, q, r in tasks
            if (p["name"], q["question_id"], q["language"], r) not in done]


def collect_run(plan, by_question, run_dir, env, send, sleep):
    """Finish one question in every source before the next. Returns the exit code."""
    stopped, failures, asked, exit_code = set(), {}, set(), 0
    done = storage.done_keys(storage.load_answers(run_dir / "answers.jsonl")[0])
    for question_id, tasks in by_question.items():
        todo = [t for t in missing(tasks, done) if not missing_keys(t[0], env)]
        if not todo:
            continue
        if len(missing(tasks, done)) == len(tasks):  # a new question, not a half-done one
            reason = too_little_left(todo, run_dir.parent)
            if reason:
                print(f"Stopping before {question_id}. {reason}.")
                break
        for provider, question, repeat in todo:
            name = provider["name"]
            if name in stopped:
                continue
            if name in asked:
                sleep(provider["wait_seconds"])
            asked.add(name)
            counted = capped_send(send, provider, run_dir.parent / "request_log.jsonl")
            outcome = answer_one(plan, provider, question, repeat, run_dir, env, counted, sleep)
            failures[name] = failures.get(name, 0) + 1 if outcome == "failed" else 0
            if outcome == "setup":
                exit_code = 1
            if outcome in ("limit", "setup") or failures[name] == settings.FAILURES_BEFORE_STOP:
                stopped.add(name)
        if stopped:
            print(f"Stopping for today after {question_id}: {', '.join(sorted(stopped))} cannot continue.")
            break
    return exit_code


def progress(by_question, answers_path):
    done = storage.done_keys(storage.load_answers(answers_path)[0])
    left = [t for tasks in by_question.values() for t in missing(tasks, done)]
    total = sum(len(tasks) for tasks in by_question.values())
    complete = sum(1 for tasks in by_question.values() if tasks and not missing(tasks, done))
    groq = [p["name"] for p, _, _ in left if p["name"] in settings.AVERAGE_TOKENS]
    days = [math.ceil(sum(settings.AVERAGE_TOKENS[n] for n in groq) / settings.GROQ_TOKENS_PER_DAY),
            math.ceil(len(groq) / settings.GROQ_REQUESTS_PER_DAY)]
    for p in settings.PROVIDERS:
        if p.get("daily_cap"):
            days.append(math.ceil(sum(1 for t in left if t[0]["name"] == p["name"]) / p["daily_cap"]))
    print(f"\nQuestions complete: {complete} of {len(by_question)}. Answers saved: {total - len(left)}. "
          f"Answers left: {len(left)}. Estimated days left: {max(days)}.")


def main(argv=None, send=providers.send, sleep=time.sleep, env=None,
         runs_dir=settings.RUNS_DIR, questions_path=settings.QUESTIONS_PATH):
    parser = argparse.ArgumentParser(prog="python -m sifarish.collect", description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="show the plan, call nothing")
    parser.add_argument("--limit", type=int, help="only the first N questions, both languages")
    parser.add_argument("--question", action="append", help="only this question ID, e.g. S002")
    parser.add_argument("--repeats", type=int, help="trial only: repeats per source")
    parser.add_argument("--language", choices=["en", "hinglish"], help="trial only: one language")
    parser.add_argument("--run", help="run ID, for example 2026-W52-main")
    parser.add_argument("--only", choices=[p["name"] for p in settings.PROVIDERS],
                        help="ask one source only")
    parser.add_argument("--trial", action="store_true", help="mark a new run as a trial")
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be 1 or more")

    run_id = args.run or storage.week_id(datetime.now(timezone.utc))
    if not storage.RUN_ID.fullmatch(run_id):
        parser.error("--run must look like 2026-W52 or 2026-W52-main")
    env = read_env(settings.ENV_PATH) if env is None else env
    questions = storage.load_questions(questions_path)

    run_dir = runs_dir / run_id
    plan_path = run_dir / "run.json"
    marker = run_dir / storage.TRIAL_MARKER
    if args.trial and plan_path.exists() and not marker.exists():
        print(f"Run {run_id} is not a trial. Use a new run ID for a trial.")
        return 1
    trial = args.trial or marker.exists()
    if (args.repeats or args.language) and not trial:
        parser.error("--repeats and --language are only for trials")
    if settings.is_fix_run(run_id):
        if not trial and run_id != settings.FIX_RUN:
            parser.error(f"the real fix run is called {settings.FIX_RUN}")
        if trial and (not args.question or set(args.question) & set(settings.SEARCH_QUESTION_IDS)):
            parser.error("practise only with --question and a question that the fix test does not use")
        if not trial and nights_are_over(run_dir, datetime.now(timezone.utc)):
            print(f"The fix test stops after {settings.FIX_NIGHTS} nights. Nothing was asked.")
            return 0
    plan = current_plan(run_id, questions, trial)
    if args.repeats:
        for source in plan["providers"].values():
            source["repeats"] = args.repeats
    if plan_path.exists() and json.loads(plan_path.read_text(encoding="utf-8")) != plan:
        print(f"Run {run_id} was started with different questions, models or settings. "
              "To keep them apart, start a new run with --run and a new ID.")
        return 1

    ids = list(dict.fromkeys(q["question_id"] for q in questions))
    ids = [i for i in ids if not args.question or i in args.question][: args.limit]
    by_question = expected_tasks(plan, questions, ids, args.only)
    if args.repeats:
        by_question = {i: [t for t in tasks if t[2] <= args.repeats] for i, tasks in by_question.items()}
    if args.language:
        by_question = {i: [t for t in tasks if t[1]["language"] == args.language] for i, tasks in by_question.items()}
    by_question = {i: tasks for i, tasks in by_question.items() if tasks}  # only questions this run asks
    print(f"Run {run_id}{' (trial)' if trial else ''}: {len(by_question)} questions, "
          f"{'in ' + args.language if args.language else 'each in every language'}")

    exit_code = 0
    if args.dry_run:
        done = storage.done_keys(storage.load_answers(run_dir / "answers.jsonl")[0])
        everything = [t for tasks in by_question.values() for t in tasks]
        for provider in settings.providers_for(run_id):
            name = provider["name"]
            mine = [t for t in everything if t[0]["name"] == name]
            absent = missing_keys(provider, env)
            print(f"{name} ({provider['model']}): {len(mine) - len(missing(mine, done))} saved, "
                  f"{len(missing(mine, done))} to ask; keys {'missing' if absent else 'found'}")
    else:
        for provider in settings.providers_for(run_id):
            if missing_keys(provider, env):
                print(f"{provider['name']}: skipped, add {', '.join(missing_keys(provider, env))} to .env")
        if not plan_path.exists():
            storage.write_new_json(plan_path, plan)
            if trial:
                marker.write_text("Trial run. Never include it in results.\n", encoding="utf-8")
        exit_code = collect_run(plan, by_question, run_dir, env, send, sleep)

    progress(by_question, run_dir / "answers.jsonl")
    if args.dry_run:
        print("Dry run: nothing was called or saved.")
    return exit_code


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nStopped. Saved answers are kept; run the same command to continue.")
        sys.exit(130)
