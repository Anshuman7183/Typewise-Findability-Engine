"""Sifarish tests. No internet and no real keys: every reply here is made up."""

import json
import subprocess
from datetime import datetime, timezone

import pytest

from sifarish import add_app_answer, collect, providers, settings, storage, validate

ENV = {
    "GEMINI_API_KEY": "fake-gemini-key",
    "GROQ_API_KEY": "fake-groq-key",
    "CLOUDFLARE_API_TOKEN": "fake-cloudflare-token",
    "CLOUDFLARE_ACCOUNT_ID": "fake-account-id",
}
RUN = "2026-W52"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a test tried to use the internet")

    monkeypatch.setattr(providers.urllib.request, "urlopen", refuse)


def good_reply(url):
    if "googleapis" in url:
        body = {
            "candidates": [{"finishReason": "STOP", "content": {"parts": [
                {"text": "hidden thinking", "thought": True}, {"text": "Test answer"}]}}],
            "modelVersion": "test-gemini",
            "usageMetadata": {"totalTokenCount": 7},
        }
    else:
        body = {
            "choices": [{"finish_reason": "stop", "message": {"content": "Test answer"}}],
            "model": "test-model",
            "usage": {"total_tokens": 7},
        }
    return 200, {}, json.dumps(body)


class FakeSend:
    """Stands in for the network. `reply(url, call_number)` decides what comes back."""

    def __init__(self, reply=None):
        self.reply = reply or (lambda url, number: good_reply(url))
        self.urls = []

    def __call__(self, url, headers, body):
        self.urls.append(url)
        return self.reply(url, len(self.urls))


def run(tmp_path, send, *args, env=ENV, sleeps=None):
    sleep = sleeps.append if sleeps is not None else (lambda seconds: None)
    return collect.main(["--run", RUN, *args], send=send, sleep=sleep, env=env, runs_dir=tmp_path)


def saved(tmp_path):
    return storage.load_answers(tmp_path / RUN / "answers.jsonl")[0]


@pytest.fixture(autouse=True)
def roomy_limits(monkeypatch):
    monkeypatch.setattr(settings, "GROQ_TOKENS_PER_DAY", 10**9)
    monkeypatch.setattr(settings, "GROQ_REQUESTS_PER_DAY", 10**9)


def only_groq(monkeypatch):
    monkeypatch.setattr(settings, "PROVIDERS", [p for p in settings.PROVIDERS if p["name"] == "gptoss"])


# Saving

def test_saves_every_answer_with_all_fields(tmp_path):
    assert run(tmp_path, FakeSend(), "--limit", "2") == 0
    records = saved(tmp_path)
    assert len(records) == 2 * 2 * (3 + 3 + 1)
    assert all(set(storage.ANSWER_FIELDS + storage.NEW_ANSWER_FIELDS + storage.FORMAT_3_FIELDS) == set(r) for r in records)
    assert {r["answer_text"] for r in records} == {"Test answer"}
    assert {r["model"] for r in records} == {"test-gemini", "test-model"}


def test_full_run_counts_and_passes_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "SEARCH_QUESTION_IDS", None)
    monkeypatch.setattr(settings, "PROVIDERS", [{**p, "daily_cap": None} for p in settings.PROVIDERS])
    send = FakeSend()
    run(tmp_path, send)
    assert len(send.urls) == 40 * (3 + 3 + 1)
    errors, counts = validate.check_run(tmp_path / RUN)
    assert errors == []
    assert counts["gptoss"] == {"done": 120, "failed": 0, "missing": 0}
    assert counts["gptoss_search"] == {"done": 40, "failed": 0, "missing": 0}


def test_request_is_the_question_alone():
    for provider in settings.PROVIDERS + settings.RETIRED_PROVIDERS:
        body = providers.build_request(provider, "Which tea?", ENV, "Date line")[2]
        if "messages" in body:
            assert [(m["role"], m["content"]) for m in body["messages"]] == [("system", "Date line"), ("user", "Which tea?")]
        else:
            assert body["systemInstruction"] == {"parts": [{"text": "Date line"}]}
            assert len(body["contents"]) == 1
        assert ("tools" in body) == provider.get("web_search", False)


def test_cut_off_answer_is_marked(monkeypatch, tmp_path):
    only_groq(monkeypatch)
    body = {"choices": [{"finish_reason": "length", "message": {"content": "Half an"}}]}
    run(tmp_path, FakeSend(lambda url, n: (200, {}, json.dumps(body))), "--limit", "1")
    assert all(r["cut_off"] is True for r in saved(tmp_path))


def test_dry_run_calls_and_saves_nothing(tmp_path):
    send = FakeSend()
    assert run(tmp_path, send, "--dry-run") == 0
    assert send.urls == [] and list(tmp_path.iterdir()) == []


def test_week_label():
    assert storage.week_id(datetime(2026, 12, 24, tzinfo=timezone.utc)) == "2026-W52"
    assert storage.week_id(datetime(2027, 1, 1, tzinfo=timezone.utc)) == "2026-W53"


# Continuing and not overwriting

def test_continues_after_a_stop_and_keeps_old_lines(tmp_path):
    def stops_after_four(url, number):
        if number > 4:
            raise KeyboardInterrupt
        return good_reply(url)

    with pytest.raises(KeyboardInterrupt):
        run(tmp_path, FakeSend(stops_after_four), "--limit", "2")
    before = (tmp_path / RUN / "answers.jsonl").read_bytes()

    send = FakeSend()
    run(tmp_path, send, "--limit", "2")
    assert len(send.urls) == 28 - 4
    assert (tmp_path / RUN / "answers.jsonl").read_bytes().startswith(before)
    assert len(storage.done_keys(saved(tmp_path))) == len(saved(tmp_path)) == 28


def test_running_a_finished_run_changes_nothing(tmp_path):
    run(tmp_path, FakeSend(), "--limit", "1")
    before = (tmp_path / RUN / "answers.jsonl").read_bytes()
    send = FakeSend()
    run(tmp_path, send, "--limit", "1")
    assert send.urls == []
    assert (tmp_path / RUN / "answers.jsonl").read_bytes() == before


def test_changed_settings_do_not_mix_into_an_old_run(monkeypatch, tmp_path):
    run(tmp_path, FakeSend(), "--limit", "1")
    monkeypatch.setattr(settings, "TEMPERATURE", 0.2)
    send = FakeSend()
    assert run(tmp_path, send) == 1
    assert send.urls == []


def test_run_plan_cannot_be_overwritten(tmp_path):
    storage.write_new_json(tmp_path / "run.json", {"a": 1})
    with pytest.raises(FileExistsError):
        storage.write_new_json(tmp_path / "run.json", {"a": 2})


def test_appending_after_a_broken_line_starts_a_new_line(tmp_path):
    path = tmp_path / "answers.jsonl"
    path.write_text('{"half', encoding="utf-8")
    storage.append_answer(path, {"status": "ok"})
    assert storage.load_answers(path) == ([{"status": "ok"}], [1])


# Limits and failures

@pytest.mark.parametrize("body", [
    '{"error": {"message": "Rate limit reached on tokens per day (TPD)"}}',
    '{"error": {"details": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}}',
    '{"errors": [{"code": 3036, "message": "daily free allocation"}]}',
])
def test_daily_limit_stops_cleanly_without_recording_a_failure(monkeypatch, tmp_path, capsys, body):
    only_groq(monkeypatch)
    send = FakeSend(lambda url, n: good_reply(url) if n <= 2 else (429, {}, body))
    assert run(tmp_path, send) == 0
    assert len(send.urls) == 3
    assert [r["status"] for r in saved(tmp_path)] == ["ok", "ok"]
    assert "free limit reached" in capsys.readouterr().out


def test_minute_limit_waits_then_continues(monkeypatch, tmp_path):
    only_groq(monkeypatch)
    send = FakeSend(lambda url, n: (429, {"Retry-After": "7"}, "slow down") if n == 1 else good_reply(url))
    sleeps = []
    run(tmp_path, send, "--limit", "1", sleeps=sleeps)
    assert 7.0 in sleeps
    assert [r["status"] for r in saved(tmp_path)] == ["ok"] * 6


def test_minute_limit_that_never_clears_stops_after_three_retries(monkeypatch, tmp_path):
    only_groq(monkeypatch)
    send = FakeSend(lambda url, n: (429, {}, "slow down"))
    assert run(tmp_path, send) == 0
    assert len(send.urls) == 4
    assert saved(tmp_path) == []


def test_server_error_is_retried_three_times_then_recorded(monkeypatch, tmp_path):
    only_groq(monkeypatch)
    send = FakeSend(lambda url, n: (500, {}, "broken") if n <= 4 else good_reply(url))
    run(tmp_path, send, "--limit", "1")
    records = saved(tmp_path)
    assert [r["status"] for r in records] == ["failed"] + ["ok"] * 5
    assert "HTTP 500" in records[0]["error"]

    run(tmp_path, FakeSend(), "--limit", "1")  # a failed answer is asked again
    assert len(saved(tmp_path)) == 7
    errors, counts = validate.check_run(tmp_path / RUN)
    assert errors == []
    assert counts["gptoss"] == {"done": 6, "failed": 0, "missing": 114}


def test_repeated_failures_stop_the_provider(monkeypatch, tmp_path):
    only_groq(monkeypatch)
    send = FakeSend(lambda url, n: (400, {}, "bad request"))
    run(tmp_path, send)
    assert len(send.urls) == 3


def test_empty_answer_is_a_failure(monkeypatch, tmp_path):
    only_groq(monkeypatch)
    body = {"choices": [{"finish_reason": "length", "message": {"content": ""}}]}
    run(tmp_path, FakeSend(lambda url, n: (200, {}, json.dumps(body))), "--limit", "1")
    assert {r["status"] for r in saved(tmp_path)} == {"failed"}


def test_missing_key_skips_that_provider(tmp_path):
    send = FakeSend()
    run(tmp_path, send, "--limit", "1", env={"GROQ_API_KEY": "fake-groq-key"})
    assert {r["provider"] for r in saved(tmp_path)} == {"gptoss", "gptoss_search"}


# Keys

def test_keys_are_never_saved_or_printed(tmp_path, capsys):
    echo = " ".join(ENV.values())
    run(tmp_path, FakeSend(lambda url, n: (400, {}, echo)), "--limit", "1")
    run(tmp_path, FakeSend(lambda url, n: (401, {}, echo)), "--limit", "1")
    on_disk = "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("*") if p.is_file())
    output = capsys.readouterr().out
    assert "[removed]" in on_disk
    for secret in (ENV["GEMINI_API_KEY"], ENV["GROQ_API_KEY"]):
        assert secret not in on_disk and secret not in output


def test_env_file_is_read(tmp_path):
    (tmp_path / ".env").write_text('# note\nGROQ_API_KEY="abc"\nGEMINI_API_KEY=\n', encoding="utf-8-sig")
    assert collect.read_env(tmp_path / ".env") == {"GROQ_API_KEY": "abc", "GEMINI_API_KEY": ""}


# Validation

def test_question_list_is_valid():
    assert validate.check_questions(storage.load_questions(settings.QUESTIONS_PATH)) == []


def test_question_problems_are_found():
    rows = storage.load_questions(settings.QUESTIONS_PATH)
    rows[1] = dict(rows[0])
    errors = " ".join(validate.check_questions(rows))
    assert "missing question: S001 hinglish" in errors and "duplicate question: S001 en" in errors


def test_duplicates_missing_fields_and_bad_lines_are_found(tmp_path):
    run(tmp_path, FakeSend(), "--limit", "1")
    path = tmp_path / RUN / "answers.jsonl"
    first = saved(tmp_path)[0]
    storage.append_answer(path, first)
    storage.append_answer(path, {k: v for k, v in first.items() if k != "time_utc"})
    with open(path, "a", encoding="utf-8") as handle:
        handle.write("not json\n")
    errors = " ".join(validate.check_run(tmp_path / RUN)[0])
    assert "duplicate answer" in errors and "missing fields: time_utc" in errors and "not valid JSON" in errors


def test_validate_command_reports_no_runs(tmp_path, capsys):
    assert validate.main(runs_dir=tmp_path) == 0
    assert "No runs saved yet" in capsys.readouterr().out


# Daily cap, search and trials

def test_gemini_stops_at_our_daily_cap(tmp_path):
    send = FakeSend()
    run(tmp_path, send, "--only", "gemini")
    assert len(send.urls) == 90
    again = FakeSend()
    run(tmp_path, again, "--only", "gemini")
    assert again.urls == []


def test_search_sources_are_links_and_titles_only():
    message = {"content": "x", "executed_tools": [{"search_results": {"results": [
        {"url": "https://a.example", "title": "A", "content": "page text"}]}}]}
    reply = providers.parse_reply(settings.PROVIDERS[2], json.dumps({"choices": [{"message": message}]}))
    assert reply["searched"] is True
    assert reply["sources"] == [{"url": "https://a.example", "title": "A"}]


def test_search_subset_applies_to_full_runs_not_trials(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "SEARCH_QUESTION_IDS", ["S006"])
    send = FakeSend()
    run(tmp_path, send, "--only", "gptoss_search")
    assert len(send.urls) == 2
    trial = FakeSend()
    collect.main(["--run", "2026-W52-trial", "--trial", "--limit", "2", "--only", "gptoss_search"],
                 send=trial, sleep=lambda s: None, env=ENV, runs_dir=tmp_path)
    assert len(trial.urls) == 4
    assert (tmp_path / "2026-W52-trial" / "TRIAL").exists()


# Hand-copied app answers

def test_app_questions_are_fixed_and_cover_every_category():
    questions = storage.load_questions(settings.QUESTIONS_PATH)
    chosen = add_app_answer.pick_questions(questions)
    assert chosen == add_app_answer.pick_questions(questions) and len(chosen) == 10
    categories = [q["category"] for q in questions if q["question_id"] in chosen and q["language"] == "en"]
    assert all(categories.count(c) >= 2 for c in {q["category"] for q in questions})


def add_answers(tmp_path, typed, pasted="line one\n\nline two " + "x" * 20000):
    replies = iter(typed)
    return add_app_answer.main(["--run", RUN], ask=lambda prompt: next(replies, "q"),
                               copy=lambda text: None, read=lambda: pasted, runs_dir=tmp_path)


def test_app_answers_are_saved_once_and_can_be_continued(tmp_path):
    path = tmp_path / RUN / "app_answers.jsonl"
    add_answers(tmp_path, ["1", "y", "", "y"])
    first = path.read_bytes()
    add_answers(tmp_path, ["2", "n", "", "y"])
    records = storage.load_answers(path)[0]
    assert path.read_bytes().startswith(first)
    assert [(r["app"], r["searched"]) for r in records] == [("chatgpt", "yes"), ("gemini", "no")]
    assert len(records[0]["answer_text"]) > 20000
    assert validate.check_run(tmp_path / RUN) == ([], {"apps": {"done": 2, "failed": 0, "missing": 38}})


def test_app_answer_can_be_typed_and_needs_confirmation(tmp_path):
    add_answers(tmp_path, ["1", "u", "p", "first", "second", "END", "y"])
    assert storage.load_answers(tmp_path / RUN / "app_answers.jsonl")[0][0]["answer_text"] == "first\nsecond"


def test_question_left_on_the_clipboard_is_not_saved(tmp_path):
    question = storage.load_questions(settings.QUESTIONS_PATH)
    chosen = add_app_answer.pick_questions(question)
    text = next(q["question_text"] for q in question if q["question_id"] == chosen[0])
    add_answers(tmp_path, ["1", "y", ""], pasted=text)
    assert not (tmp_path / RUN / "app_answers.jsonl").exists()


# Order, dates and evidence

SEARCH_TOOLS = [{"type": "browser_search", "arguments": '{"query": "tea price"}', "output": "Tea costs 100",
                 "search_results": {"results": [{"url": "https://a.example", "title": "A", "content": "Tea costs 100"}]}}]


def search_reply(url):
    status, headers, text = good_reply(url)
    body = json.loads(text)
    if "choices" in body:
        body["choices"][0]["message"]["executed_tools"] = SEARCH_TOOLS
    return status, headers, json.dumps(body)


def test_every_source_finishes_a_question_before_the_next(tmp_path):
    run(tmp_path, FakeSend(), "--limit", "2")
    records = saved(tmp_path)
    assert [r["question_id"] for r in records] == ["S001"] * 14 + ["S002"] * 14
    assert {r["provider"] for r in records[:14]} == {"gemini", "gptoss", "gptoss_search"}


def test_a_limit_lets_other_sources_finish_the_question_then_stops(tmp_path):
    def reply(url, number):
        return (429, {}, "tokens per day (TPD)") if "groq" in url else good_reply(url)

    run(tmp_path, FakeSend(reply), "--limit", "2")
    assert {(r["question_id"], r["provider"]) for r in saved(tmp_path)} == {("S001", "gemini")}
    run(tmp_path, FakeSend(), "--limit", "2")  # next day: S001 is finished first
    assert [r["question_id"] for r in saved(tmp_path)][6:14] == ["S001"] * 8


def test_no_new_question_when_the_day_allowance_is_too_small(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "GROQ_TOKENS_PER_DAY", 30_000)
    monkeypatch.setattr(settings, "AVERAGE_TOKENS", {"gptoss": 450, "gptoss_search": 11_000})
    send = FakeSend(lambda url, n: (200, {}, json.dumps({
        "choices": [{"message": {"content": "x"}}], "usage": {"total_tokens": 5000}}))
        if "groq" in url else good_reply(url))
    run(tmp_path, send, "--limit", "2")
    assert {r["question_id"] for r in saved(tmp_path)} == {"S001"}


def test_resumes_on_a_later_day_with_a_new_date(monkeypatch, tmp_path):
    monkeypatch.setattr(collect, "system_message", lambda moment, text=None: "Today's date is 25 December 2026.")
    run(tmp_path, FakeSend(), "--only", "gptoss", "--limit", "1")
    monkeypatch.setattr(collect, "system_message", lambda moment, text=None: "Today's date is 26 December 2026.")
    assert run(tmp_path, FakeSend(), "--only", "gptoss", "--limit", "2") == 0
    dates = {r["question_id"]: r["system_message"] for r in saved(tmp_path)}
    assert dates == {"S001": "Today's date is 25 December 2026.", "S002": "Today's date is 26 December 2026."}


def test_date_is_the_date_in_india():
    assert collect.system_message(datetime(2026, 12, 25, 20, 0, tzinfo=timezone.utc)) == "Today's date is 26 December 2026."


def test_evidence_is_saved_with_its_answer_and_stays_out_of_the_answer(monkeypatch, tmp_path):
    run(tmp_path, FakeSend(lambda url, n: search_reply(url)), "--only", "gptoss_search", "--limit", "1")
    evidence = storage.load_answers(tmp_path / RUN / storage.EVIDENCE_FILE)[0]
    records = saved(tmp_path)
    assert [(e["language"], e["time_utc"]) for e in evidence] == [(r["language"], r["time_utc"]) for r in records]
    assert evidence[0]["executed_tools"] == SEARCH_TOOLS
    assert records[0]["search_queries"] == ["tea price"] and records[0]["search_steps"] == ["browser_search"]
    assert "Tea costs 100" not in (tmp_path / RUN / "answers.jsonl").read_text(encoding="utf-8")
    assert validate.check_run(tmp_path / RUN)[0] == []


def test_answer_is_not_saved_if_its_evidence_cannot_be(monkeypatch, tmp_path):
    (tmp_path / RUN / storage.EVIDENCE_FILE).mkdir(parents=True)
    with pytest.raises(OSError):
        run(tmp_path, FakeSend(lambda url, n: search_reply(url)), "--only", "gptoss_search", "--limit", "1")
    assert saved(tmp_path) == []


def test_evidence_file_is_ignored_by_git():
    path = "data/runs/2026-W52-main/search_evidence.jsonl"
    assert subprocess.run(["git", "check-ignore", "-q", path], cwd=settings.ROOT).returncode == 0


def test_search_set_starts_with_the_first_question_of_each_category():
    questions = storage.load_questions(settings.QUESTIONS_PATH)
    first = {}
    for q in questions:
        first.setdefault(q["category"], q["question_id"])
    assert settings.SEARCH_QUESTION_IDS[:4] == list(first.values())
    assert len(set(settings.SEARCH_QUESTION_IDS)) == 13
