# Manual collection runbook (archived after Q001–Q020 completion)`r`n`r`nCollection is frozen at 120 validated observations. Do not collect Q021 or recollect existing platforms unless a separately approved methodology update reopens collection. This file is retained as the historical protocol for any approved future measurement run.`r`n`r`n# Manual collection runbook

Show the next primary-platform task:

```powershell
python -m src.next_collection_task
```

Include supplementary Claude and Copilot tasks only when explicitly requested:

```powershell
python -m src.next_collection_task --include-extended
```

Save the complete manual result under the exact normalized filename shown by the command. Do not include account tokens, private information, or session data.

A complete exact-query answer is normalized even when it is generic guidance with no identifiable vendors. Preserve it, use an empty vendor order, and retain Typewise only when visibly mentioned. Do not recollect or submit a follow-up to force vendor recommendations. CAPTCHA/login, empty or truncated output, platform errors, clarification-only non-answers, and unrelated content remain unusable.

Preview one capture:

```powershell
python -m src.record_observation `
  --query-id Q001 `
  --platform google `
  --input-file research/raw/Q001_google.txt `
  --dry-run
```

For Milestone 6, audit Q001 as one atomic batch:

```powershell
python -m src.import_observations `
  --input-dir research/raw `
  --query-id Q001 `
  --dry-run
```

Review:

```text
outputs/Q001_cross_platform_audit.md
outputs/Q001_cross_platform_audit.json
```

The selection contains only the six canonical Q001 files and ignores unrelated query files. Every file must use the exact Q001 query, a valid collection date, a matching canonical filename platform, genuine response content, deterministic vendor ordering, consistent Typewise fields, and domains derived only from captured HTTP(S) URLs.

The write command is intentionally held for explicit approval:

```powershell
python -m src.import_observations `
  --input-dir research/raw `
  --query-id Q001 `
  --write
```

It validates all six candidates before replacing the CSV atomically. One invalid candidate, an existing Q001 query-platform pair, or an unusable capture causes the entire batch to be rejected and writes nothing.
