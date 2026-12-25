"""Ask every question to every model and save each answer: python -m sifarish.collect"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone

from . import providers, settings, storage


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
    plan = {"run_id": run_id, "format": 2,
            "question_list_version": questions[0]["list_version"], "providers": {}}
    for p in settings.PROVIDERS:
        search = p.get("web_search", False)
        plan["providers"][p["name"]] = {
            "model": p["model"],
            "repeats": p["repeats"],
            # None means every question. A trial always searches every question it asks.
            "question_ids": settings.SEARCH_QUESTION_IDS if search and not trial else None,
            "settings": {
                "temperature": settings.TEMPERATURE,
                "max_output_tokens": settings.MAX_OUTPUT_TOKENS,
                "system_prompt": None,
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


def ask(provider, question, env, send, sleep):
    """One answer, with at most MAX_RETRIES retries. Returns the parsed reply."""
    retries = 0
    while True:
        try:
            status, headers, text = send(*providers.build_request(provider, question, env))
            providers.raise_for_status(status, headers, text)
            return providers.parse_reply(provider, text)
        except providers.RateLimited as error:
            if retries == settings.MAX_RETRIES:
                raise providers.DailyLimit(str(error)) from error
            sleep(error.wait_seconds)
        except providers.TemporaryError:
            if retries == settings.MAX_RETRIES:
                raise
            sleep(5 * 2 ** retries)
        retries += 1


def make_record(plan, provider, question, repeat, result, error):
    result = result or {}
    return {
        "run_id": plan["run_id"],
        "question_id": question["question_id"],
        "language": question["language"],
        "question_text": question["question_text"],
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
        "status": "failed" if error else "ok",
        "error": error,
    }


def collect_provider(plan, provider, tasks, answers_path, env, send, sleep):
    """Work through one provider's missing answers. Returns False on a setup problem."""
    name = provider["name"]
    failures_in_a_row = 0
    for number, (question, repeat) in enumerate(tasks, start=1):
        if number > 1:
            sleep(provider["wait_seconds"])
        label = f"{name} {question['question_id']} {question['language']} repeat {repeat} ({number}/{len(tasks)})"
        result, error = None, None
        try:
            result = ask(provider, question["question_text"], env, send, sleep)
            if not result["answer_text"].strip():
                error = f"empty answer (finish reason: {result['finish_reason']})"
        except providers.DailyLimit as limit:
            print(f"{name}: free limit reached. {number - 1} of {len(tasks)} asked this time. "
                  f"Progress is saved; run the same command later.\n  {scrub(str(limit), env)}")
            return True
        except providers.SetupError as problem:
            print(f"{name}: setup problem, skipping this provider.\n  {scrub(str(problem), env)}")
            return False
        except (providers.RequestError, providers.TemporaryError) as failure:
            error = scrub(str(failure), env)

        record = make_record(plan, provider, question, repeat, result, error)
        storage.append_answer(answers_path, record)
        print(f"{label}: {'failed - ' + error if error else 'saved'}", flush=True)

        failures_in_a_row = failures_in_a_row + 1 if error else 0
        if failures_in_a_row == settings.FAILURES_BEFORE_STOP:
            print(f"{name}: {failures_in_a_row} failures in a row, skipping the rest for now.")
            break
    return True


def main(argv=None, send=providers.send, sleep=time.sleep, env=None,
         runs_dir=settings.RUNS_DIR, questions_path=settings.QUESTIONS_PATH):
    parser = argparse.ArgumentParser(prog="python -m sifarish.collect", description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="show the plan, call nothing")
    parser.add_argument("--limit", type=int, help="only the first N questions, both languages")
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
    plan_path, answers_path = run_dir / "run.json", run_dir / "answers.jsonl"
    marker = run_dir / storage.TRIAL_MARKER
    if args.trial and plan_path.exists() and not marker.exists():
        print(f"Run {run_id} is not a trial. Use a new run ID for a trial.")
        return 1
    trial = args.trial or marker.exists()
    plan = current_plan(run_id, questions, trial)
    if plan_path.exists() and json.loads(plan_path.read_text(encoding="utf-8")) != plan:
        print(f"Run {run_id} was started with different questions, models or settings. "
              "To keep them apart, start a new run with --run and a new ID.")
        return 1

    done = storage.done_keys(storage.load_answers(answers_path)[0])
    ids = list(dict.fromkeys(q["question_id"] for q in questions))[: args.limit]
    exit_code = 0
    print(f"Run {run_id}{' (trial)' if trial else ''}: {len(ids)} questions, each in every language")

    for provider in settings.PROVIDERS:
        name = provider["name"]
        if args.only and name != args.only:
            continue
        chosen_ids = plan["providers"][name]["question_ids"] or ids
        chosen = [q for q in questions if q["question_id"] in ids and q["question_id"] in chosen_ids]
        everything = [(q, repeat) for repeat in range(1, provider["repeats"] + 1) for q in chosen]
        tasks = [(q, r) for q, r in everything
                 if (name, q["question_id"], q["language"], r) not in done]
        absent = missing_keys(provider, env)
        print(f"\n{name} ({provider['model']}): {len(everything) - len(tasks)} saved, {len(tasks)} to ask")
        if args.dry_run:
            minutes = len(tasks) * provider["wait_seconds"] / 60
            cap = provider.get("daily_cap")
            print(f"  keys: {'missing ' + ', '.join(absent) if absent else 'found'}; "
                  f"at least {minutes:.0f} minutes of waiting between requests"
                  + (f"; at most {cap} requests a day" if cap else ""))
        elif not tasks:
            continue
        elif absent:
            print(f"  skipped: add {', '.join(absent)} to .env")
        else:
            if not plan_path.exists():
                storage.write_new_json(plan_path, plan)
                if trial:
                    marker.write_text("Trial run. Never include it in results.\n", encoding="utf-8")
            counted = capped_send(send, provider, runs_dir / "request_log.jsonl")
            if not collect_provider(plan, provider, tasks, answers_path, env, counted, sleep):
                exit_code = 1

    if args.dry_run:
        print("\nDry run: nothing was called or saved.")
    return exit_code


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nStopped. Saved answers are kept; run the same command to continue.")
        sys.exit(130)
