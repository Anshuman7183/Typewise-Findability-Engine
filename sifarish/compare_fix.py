"""The result of the fix test: python -m sifarish.compare_fix

"Before" is the search source of the main run, "after" the same source with the rules.
Shows nothing until the collecting is over and every picked recommendation is confirmed.
The measures were written down in docs/METHOD.md before any answer was asked for.
"""

import argparse
import sys
from datetime import datetime, timezone
from math import comb

from . import check, collect, extract, gate, settings, storage

BEFORE_RUN, BEFORE, AFTER = "2026-W52-main", "gptoss_search", settings.FIX_PROVIDER["name"]
USABLE, NOT_USABLE, NOTHING, COULD_NOT, NOT_READY = (
    "usable", "not usable", "no recommendation", "could not check", "not confirmed yet")
LANGUAGES = ("en", "hinglish")


def fisher(a, b, c, d):
    """Fisher's exact test, two-sided. a usable and b not in one group, c and d in the other.
    If the groups did not differ, how likely is a split at least as uneven as this one?
    Whole numbers are compared, so nothing is lost to rounding."""
    usable = a + c
    ways = [comb(a + b, x) * comb(c + d, usable - x)
            for x in range(max(0, usable - c - d), min(a + b, usable) + 1)]
    seen = comb(a + b, a) * comb(c + d, c)
    return sum(w for w in ways if w <= seen) / sum(ways)


def outcomes(run_dir, source, question_ids):
    """{(question, language): (outcome, claim ID or None)}, one for each answer."""
    found = check.picks(run_dir)
    checks = check.load_checks(extract.checks_dir(run_dir.name, run_dir.parent) / "checks.jsonl")
    result = {(q, language): (NOT_READY, None) for q in question_ids for language in LANGUAGES}
    for gap in found["gaps"]:
        key = (gap["question_id"], gap["language"])
        if gap["source"] == source and key in result:
            result[key] = (NOTHING, None)
    for row in found["picked"]:
        key = (row["question_id"], row["language"])
        record = checks.get(row["claim_id"])
        if row["source"] == source and key in result and record and record.get("confirmed_by") == extract.PERSON:
            outcome = (COULD_NOT if record["status"] == check.COULD_NOT
                       else USABLE if check.is_usable(record) else NOT_USABLE)
            result[key] = (outcome, row["claim_id"])
    return result


def count(result):
    """How many answers had each outcome, and the total of the main measure."""
    seen = [outcome for outcome, _ in result.values()]
    numbers = {name: seen.count(name) for name in (USABLE, NOT_USABLE, NOTHING, COULD_NOT)}
    return {**numbers, "asked": len(seen) - numbers[COULD_NOT],
            "checked": numbers[USABLE] + numbers[NOT_USABLE]}


def check_of_the_check(result, gate_lines):
    """The third measure: what our code check did with the picked recommendations."""
    decisions = {line["claim_id"]: line["decision"] for line in gate_lines}
    judged = [(outcome, decisions[claim_id]) for outcome, claim_id in result.values()
              if outcome in (USABLE, NOT_USABLE)]
    let_through = [outcome for outcome, decision in judged if decision == gate.PASS]
    usable = [decision for outcome, decision in judged if outcome == USABLE]
    return {"let_through": len(let_through), "let_through_usable": let_through.count(USABLE),
            "usable": len(usable), "wrongly_stopped": usable.count(gate.STOP)}


def report(before, after, third, questions, out=print):
    out(f"{questions} questions, in English and Hinglish.")
    for name, n in (("Before", before), ("After", after)):
        out(f"{name}: {n[USABLE]} usable of {n['asked']} answers ({n[NOTHING]} with no recommendation; "
            f"{n[COULD_NOT]} more could not be checked). Of the {n['checked']} recommendations checked, "
            f"{n[USABLE]} usable.")
    p = fisher(before[USABLE], before["asked"] - before[USABLE], after[USABLE], after["asked"] - after[USABLE])
    out(f"Fisher's exact test: p = {p:.3f}: "
        + ("clear difference." if p < 0.05 else "not clear with this many answers."))
    out(f"Our code check let {third['let_through']} picked recommendations through, "
        f"{third['let_through_usable']} of them usable. "
        f"It wrongly stopped {third['wrongly_stopped']} of {third['usable']} usable ones.")
    return p


def main(argv=None, runs_dir=settings.RUNS_DIR, out=print, now=None):
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    fix_dir, main_dir = extract.run_folder(settings.FIX_RUN, runs_dir), extract.run_folder(BEFORE_RUN, runs_dir)
    questions = check.complete_questions(fix_dir)
    if len(questions) < len(settings.SEARCH_QUESTION_IDS) and not collect.nights_are_over(
            fix_dir, now or datetime.now(timezone.utc)):
        out("Not ready: the collecting is not over.")
        return 1
    if not questions:
        out("No question has both languages saved, so there is no result.")
        return 1
    before, after = outcomes(main_dir, BEFORE, questions), outcomes(fix_dir, AFTER, questions)
    left = [outcome for outcome, _ in [*before.values(), *after.values()]].count(NOT_READY)
    if left:
        out(f"Not ready: {left} answers are still to be read or confirmed.")
        return 1
    gate_path = extract.checks_dir(fix_dir.name, runs_dir) / "gate.jsonl"
    if not gate_path.exists():
        out(f"Not ready: run python -m sifarish.gate --run {settings.FIX_RUN} first.")
        return 1
    third = check_of_the_check(after, storage.load_answers(gate_path)[0])
    report(count(before), count(after), third, len(questions), out)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
