# Sifarish

Question: when an Indian shopper asks AI what to buy, is the product real and the price right? Does web search fix it? Does Hinglish change the advice? It is for shoppers, not brands. Stages: `docs/PLAN.md`; method, limits and earlier studies: `docs/METHOD.md`. Build only what you are asked for. Write no findings before claims are checked. Do not start a full run until the owner says "run it".

## Layout

- `sifarish/` Python package; model names and settings are in `settings.py`
- `data/checks/<run>/` claims and hand checks (never edit a saved check line; `claims.jsonl` is made by code); `data/questions.csv` current list (v2); `data/questions_v1.csv` trial list; `data/runs/` one folder per run; a `TRIAL` file excludes a run from results
- `site/` the website: plain HTML, CSS and JavaScript, one file per screen. All numbers come from `site/data.json` (made by code). `tests/sample_site.json` is invented data, made by `tests/make_sample_site.py`; never mix the two or put sample data in `site/`. Not published yet: `docs/LAUNCH.md` has the steps, and `.github/workflows/publish-site.yml` runs only by hand.
- `tests/` Sifarish tests
- `case-studies/typewise/` frozen July 2026 study with its own tests and dashboard
- `app.py` launcher for the live Typewise dashboard; keep it

## Rules

1. Delete nothing. Keep all Typewise data, code, reports, docs, tests and history. Use `git mv`; no history rewrites or force pushes.
2. Do not reformat or "improve" any Typewise file. Its 120 answers and results are frozen.
3. If the local copy has uncommitted changes, stop and say so before doing anything.
4. Work on a branch, never push to `main`, and do not merge until the owner says "merge".
5. Do not rename the GitHub repo before Stage 4.
6. Everything must be free. Free API tiers only, never turn on billing, stop cleanly at a limit.
7. API keys live only in `.env`. Never print, log or commit a key. The owner pastes them in.
8. Never invent data. Fake answers belong only in tests. Record failures and unknowns as such.
9. Neutral wording about brands. Report what the AI said and what we measured. Never call a brand good, bad, fake or dishonest.
10. Keep the code simple enough to explain in an interview. Plain Python; add a package only when really needed.
11. The owner is on Windows: give PowerShell commands.

Never edit or delete a saved line in `data/runs/`. Gemini: at most 90 requests a day (key shared with another project); never use Gemini grounding. Apps are never automated. `search_evidence.jsonl` is never committed. Daily order: collect, check the API claims, copy the app answers, check again. Use few tokens.

## Commands

```powershell
.venv\Scripts\Activate.ps1
python -m pytest
python -m sifarish.validate
python -m sifarish.collect --run <id> --dry-run
python -m sifarish.add_app_answer --run <id>
python -m sifarish.extract --run <id>
python -m sifarish.review_extraction --run <id> [--needs-hand]
python -m sifarish.check --run <id> [--redo <claim id>]
python -m sifarish.sources --run <id>
python -m sifarish.build_site --run <id>
python -m sifarish.build_site --check    # may site/data.json be published?
python -m sifarish.show_site [--sample]
cd case-studies\typewise; python -m pytest; python -m src.validate_data; cd ..\..
```
