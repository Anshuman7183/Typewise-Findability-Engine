# Typewise Findability Engine

An independent candidate-built research system for measuring how customer-service buyers discover Typewise.

## Milestone 6 status

The repository contains 20 validated buyer queries, a verified Typewise evidence library, deterministic observation normalization, scoped visibility analysis, and an atomic manual-import workflow. Six genuine normalized Q001 captures are retained under `research/raw/`; production `data/observations.csv` still contains zero observations pending explicit approval.

This milestone does not build the final dashboard, run a live growth experiment, begin Q002, scrape platforms, or automate collection.

## Platform tiers and completion gate

Canonical primary platforms are `google`, `chatgpt`, `gemini`, and `perplexity`. Canonical extended platforms are `claude` and `copilot`; do not store `claude_ai` or `microsoft_copilot`.

- Primary scope: 20 queries × 4 platforms = 80 combinations.
- Extended scope: 20 queries × 2 platforms = 40 supplementary combinations.
- All-platform maximum: 120 combinations.
- Project completion gate: at least 60 valid **primary-platform** observations.

Claude and Copilot are supplementary discovery surfaces. They do not change or satisfy the original PRD completion gate.

Normalized capture filenames are:

```text
Q001_google.txt
Q001_chatgpt.txt
Q001_gemini.txt
Q001_perplexity.txt
Q001_claude.txt
Q001_copilot.txt
```

## Safe collection and import workflow

The default next task remains primary-only:

```powershell
python -m src.next_collection_task
python -m src.next_collection_task --include-extended
python -m src.collection_status
```

Preview Q001 as one atomic six-file batch:

```powershell
python -m src.import_observations `
  --input-dir research/raw `
  --query-id Q001 `
  --dry-run
```

The importer ignores other query files, rejects duplicate query-platform pairs, assigns stable IDs in canonical platform order, and writes nothing if any selected candidate is invalid. It never fabricates missing URLs. Run `--write` only after reviewing `outputs/Q001_cross_platform_audit.md` and `.json`.

## Capture quality

Capture quality is a derived audit model; the PRD observation CSV schema is unchanged. It records candidate status, usability, citation completeness, URL completeness, metadata completeness, and notes.

Citation labels and citation URLs are assessed separately. ChatGPT and Claude show citation labels in the retained Q001 answers even though their URLs were unavailable. Missing source URLs therefore do not mean no citations were shown, and a genuine answer is not failed solely for unavailable URLs.

Vendor normalization includes focused customer-service aliases observed in Q001: Gorgias, Yuma AI (`Yuma AI`, `yuma.ai`), Tidio, eesel AI (`eesel AI`, `eesel.ai`), Decagon, context-qualified Sierra, and Creatio. `Freshdesk` maps to Freshworks; `Freddy AI` requires Freshdesk/Freshworks context. `Fin AI` maps to Intercom only with Intercom context.

## Scoped analysis and outputs

Analysis defaults to `primary` and never silently mixes extended observations:

```powershell
python -m src.calculate_visibility
python -m src.calculate_visibility --scope primary
python -m src.calculate_visibility --scope extended
python -m src.calculate_visibility --scope all
python -m src.generate_report --scope primary
python -m src.score_opportunities --scope primary
```

Outputs carry the selected scope, for example:

```text
outputs/visibility_metrics_primary.json
outputs/visibility_report_primary.md
outputs/query_gap_analysis_primary.csv
outputs/opportunity_backlog_primary.csv
outputs/opportunity_report_primary.md
```

JSON and report metadata state the selected scope and included platforms. Opportunity generation also defaults to primary observations.

## Verification

```powershell
python -m src.validate_data
python -m pytest
python -m src.collection_status
python -m src.calculate_visibility --scope primary
python -m src.calculate_visibility --scope extended
python -m src.calculate_visibility --scope all
python -m src.generate_report --scope primary
python -m src.score_opportunities --scope primary
streamlit run app.py
```

The Streamlit view remains a collection-readiness shell. It separates primary, extended, and overall progress and defaults its optional analysis display filter to Primary.

See [docs/observation_collection_protocol.md](docs/observation_collection_protocol.md), [docs/manual_collection_runbook.md](docs/manual_collection_runbook.md), and [docs/visibility_methodology.md](docs/visibility_methodology.md).
