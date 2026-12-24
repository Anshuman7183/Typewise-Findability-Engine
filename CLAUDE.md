# Sifarish

Every week Sifarish asks AI models the same Indian shopping questions and saves every raw answer in public. The question: does the advice deserve trust? It is for shoppers, not brands. The four stages are in `docs/PLAN.md`; the method and its limits are in `docs/METHOD.md`. Build only the stage you are asked for.

## Layout

- `sifarish/` Python package; model names and settings are in `settings.py`
- `data/questions.csv` fixed question list; `data/runs/` one folder per week
- `tests/` Sifarish tests
- `case-studies/typewise/` frozen July 2026 study with its own tests and dashboard
- `app.py` launcher for the live Typewise dashboard; keep it

## Rules

1. Delete nothing. Keep all Typewise data, code, reports, docs, tests and history. Use `git mv`; no history rewrites or force pushes.
2. Do not reformat or "improve" any Typewise file. Its 120 answers and results are frozen.
3. If the local copy has uncommitted changes, stop and say so before doing anything.
4. Work on a branch, never push to `main`, and do not merge until the owner says "merge".
5. Do not rename the GitHub repo before Stage 3.
6. Everything must be free. Free API tiers only, never turn on billing, stop cleanly at a limit.
7. API keys live only in `.env`. Never print, log or commit a key. The owner pastes them in.
8. Never invent data. Fake answers belong only in tests. Record failures and unknowns as such.
9. Neutral wording about brands. Report what the AI said and what we measured. Never call a brand good, bad, fake or dishonest.
10. Keep the code simple enough to explain in an interview. Plain Python; add a package only when really needed.
11. The owner is on Windows: give PowerShell commands.

Never edit or delete a saved line in `data/runs/`.

## Commands

```powershell
.venv\Scripts\Activate.ps1
python -m pytest
python -m sifarish.validate
python -m sifarish.collect --dry-run
cd case-studies\typewise; python -m pytest; python -m src.validate_data; cd ..\..
```
