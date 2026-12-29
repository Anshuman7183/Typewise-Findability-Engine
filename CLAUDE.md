# Sifarish

Question: when an Indian shopper asks AI what to buy, is the product real and the price right? Does web search fix it? Does Hinglish change the advice? It is for shoppers, not brands. Stages: `docs/PLAN.md` (steps A, B, C and E are done since 29 December 2026; the fix test, step D, is next); method, limits and earlier studies: `docs/METHOD.md`. Build only what you are asked for. The main run `2026-W52-main` is fully checked (29 December 2026) and its findings are in `README.md`; every number must match the built files (`tests/test_site.py` checks it). Write no findings of a new run before its claims are checked. Do not start a full run until the owner says "run it".

## Layout

- `sifarish/` Python package; model names and settings are in `settings.py`
- `data/checks/<run>/` claims, `found.jsonl` (what Claude Code found, only a proposal) and `checks.jsonl` (confirmed by a person; only these count). Never edit a saved line; `claims.jsonl` is made by code; `data/questions.csv` current list (v2); `data/questions_v1.csv` trial list; `data/runs/` one folder per run; a `TRIAL` file excludes a run from results
- `site/` the website: plain HTML, CSS and JavaScript, one file per screen. All numbers come from `site/data.json` and `site/brands.json` (both made by `build_site`). `brand.html?b=realme` is one brand's report. The one list of brand names is in `sifarish/brands.py`; its counting rules are in `docs/METHOD.md`. `tests/sample_site.json` is invented data, made by `tests/make_sample_site.py`; never mix the two or put sample data in `site/`. Published at https://anshuman7183.github.io/sifarish/ from `main` by `.github/workflows/publish-site.yml`, which runs only by hand (`docs/LAUNCH.md`: how to update the site, how to undo). `.github/workflows/tests.yml` runs both test suites, `validate` and `build_site --check` on every push, without keys.
- `backend/` the live checker (FastAPI): `docs/CHECKER.md`. `backend/start.py` runs it on this computer; `backend/public.py` with `render.yaml` runs it on Render's free plan, where it is online since 29 December 2026 and can need a minute to wake up. Every push to `main` starts it again there. It reuses `sifarish`; do not copy its logic. Save or log nothing a visitor writes. `site/checker.json` holds the public address, the same as `PUBLIC_CHECKER` in `backend/settings.py`
- **Fix test** (plan and rules: "The fix test" in `docs/METHOD.md`): the real run is `2026-W53-fix`, practice runs are `2026-W53-fixtrial`. A run ID whose last part starts with `fix` asks only `gptoss_search_rules`, and no other run can ask it. It never goes into the main results, the brand report, the game or the live checker. `gate.py` is our code check, `shops.py` its one shop list with the page rules, `compare_fix.py` the result. It stops after five nights. The site is online without its result, which is added later as an update. Once the real run has started, do not change the rules, `gate.py` or `shops.py`. Practise only on questions that are not among the 13
- `tests/` Sifarish tests
- `case-studies/typewise/` frozen July 2026 study with its own tests and dashboard
- `app.py` launcher for the live Typewise dashboard; keep it

## Rules

1. Delete nothing. Keep all Typewise data, code, reports, docs, tests and history. Use `git mv`; no history rewrites or force pushes.
2. Do not reformat or "improve" any Typewise file. Its 120 answers and results are frozen.
3. If the local copy has uncommitted changes, stop and say so before doing anything.
4. Work on a branch, never push to `main`, and do not merge until the owner says "merge".
5. The GitHub repo is https://github.com/Anshuman7183/sifarish (renamed on 29 December 2026). Do not rename it again.
6. Everything must be free. Free API tiers only, never turn on billing, stop cleanly at a limit.
7. API keys live only in `.env`. The only other place for a key is Render's own secret settings, where the owner pastes it. Never print, log or commit a key, and never ask for one in the chat.
8. Never invent data. Fake answers belong only in tests. Record failures and unknowns as such.
9. Neutral wording about brands. Report what the AI said and what we measured. Never call a brand good, bad, fake or dishonest.
10. Keep the code simple enough to explain in an interview. Plain Python; add a package only when really needed.
11. The owner is on Windows: give PowerShell commands.

Never edit or delete a saved line in `data/runs/`. Gemini: at most 90 requests a day (key shared with another project); never use Gemini grounding. Apps are never automated. `search_evidence.jsonl` is never committed. Daily order: collect, find and confirm the API claims, then (optional) copy the app answers and repeat. Use few tokens.

## Finding prices (you find, the owner confirms)

- Stay blind. Never open, print, grep or diff `answers.jsonl`, `claims.jsonl`, `extraction_review.jsonl`, `site/data.json` or `site/brands.json` of a run whose prices are still to be confirmed, such as the fix run or a new main run, and never tell the owner an AI price before everything is confirmed. The main run `2026-W52-main` is done, so its prices are no longer hidden. If you see one by accident, say so and use `--not-blind`.
- Unclear answers: a separate subagent reads only those with `review_extraction --needs-hand --reader claude_code` and replies with answer IDs only.
- Work from `check --list` and save with `sifarish.found`. Exact model only; brand's India site first, then a named Indian shop. Current selling price seen on the shop's own page today, or no price. Do not open Amazon or Flipkart with a program or get around a block. "Never sold" and "no such product" need two links and a note. Not sure: "could not check".
- `--note` is published. Put advice for the owner in `--hint`.

## Commands

```powershell
.venv\Scripts\Activate.ps1
python -m pytest
python -m sifarish.validate
python -m sifarish.collect --run <id> --dry-run
python -m sifarish.add_app_answer --run <id>
python -m sifarish.extract --run <id>
python -m sifarish.review_extraction --run <id> [--needs-hand] [--reader claude_code]
python -m sifarish.check --run <id> --list            # or --redo <claim id>
python -m sifarish.found --run <id> --number <n> --status <1-6> --link <url> ...
python -m sifarish.confirm --run <id>
python -m sifarish.sources --run <id>
python -m sifarish.gate --run <id>               # our code check, no AI
python -m sifarish.collect --run 2026-W53-fix    # the real fix run, only when the owner starts it
python -m sifarish.compare_fix                   # its result, after everything is confirmed
python -m sifarish.build_site --run <id>
python -m sifarish.build_site --check    # may the two data files be published?
python -m sifarish.show_site [--sample]
python -m backend.start                  # the site and the live checker
python -m backend.public                 # only the checker, as Render starts it
cd case-studies\typewise; python -m pytest; python -m src.validate_data; cd ..\..
```
