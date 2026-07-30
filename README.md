# Typewise Findability Engine

A read-only, deterministic research system for measuring how customer-service buyers discover Typewise across six labelled discovery platforms.

## Final collection and reporting status

- Buyer queries: 20/20 (`Q001`–`Q020`)
- Primary observations: 80/80 (Google, ChatGPT, Gemini, Perplexity)
- Extended observations: 40/40 (Claude, Copilot)
- Total retained observations: 120
- Verified Typewise evidence records: 10
- Reviewed vendor-order entries: 20/20 approved exactly once
- Collection status: frozen; do not create `Q021`

Complete generic-guidance answers are valid observations when they answer the exact stored query and contain no substantive vendor recommendation. Their canonical `vendor_order` is `[]`; they are not missing data.

## Run the final reporting layer

Regenerate the deterministic scoped analysis and final dashboard artifacts:

```powershell
python -m src.calculate_visibility --scope primary
python -m src.calculate_visibility --scope extended
python -m src.calculate_visibility --scope all
python -m src.generate_report --scope primary
python -m src.generate_report --scope extended
python -m src.generate_report --scope all
python -m src.score_opportunities --scope primary
python -m src.audit_observations
python -m src.final_reporting
```

The canonical final output is `outputs/final_analysis.json`. The dashboard reads it without recalculating, importing, or changing production data:

```powershell
streamlit run app.py
```

## Final artifacts

- `outputs/final_executive_report.md` — concise executive report.
- `outputs/final_analysis.json` — machine-readable canonical result for the dashboard.
- `outputs/final_query_results.csv` — scope-labelled query-level findings.
- `outputs/final_competitor_visibility.csv` — competitor frequency, first-position, platform, and query distribution.
- `outputs/final_typewise_gaps.csv` — observed Typewise absences; absence is not missing data.
- `outputs/final_opportunity_backlog.csv` — ranked, primary-scope data-backed opportunities.
- `outputs/final_data_quality.csv` — validation and capture-quality findings.
- `outputs/final_recommended_experiments.csv` — measured experiment proposals with limitations.

Existing scope-labelled visibility reports, quality audit, raw-file manifest, evidence-match preview, and opportunity exports remain available in `outputs/`.

## Scopes and methodology

- `primary`: Google, ChatGPT, Gemini, Perplexity.
- `extended`: Claude, Copilot.
- `all`: all six platforms.

Scopes are never silently mixed. Mention and citation rates are calculated only from validated observations in the selected scope. Vendors are canonicalized, counted once per observation, and positioned by first substantive appearance. Integration-only, publisher-only, URL-only, citation-card-only, interface, ownership, advertising, and follow-up-only mentions are excluded under the reviewed extraction protocol.

This is a manual, session-specific snapshot. It is not market share, statistical significance, revenue impact, causal proof, or a guarantee that a content change will affect AI-platform inclusion. Visible citation labels, URLs, metadata, and source completeness are preserved or reported as unavailable rather than fabricated.

## Verification

```powershell
python -m src.validate_data
python -m src.audit_observations
python -m src.collection_status
python -m pytest --durations=20
```

See [visibility methodology](docs/visibility_methodology.md), [collection protocol](docs/observation_collection_protocol.md), and the archived [manual collection runbook](docs/manual_collection_runbook.md).

## Launch readiness

The local launch package is ready but **not published**. It selects OPP001/Q003 automatically from the deterministic opportunity ordering and provides a buyer guide, deployment configuration, distribution copy, demo script, and isolated R001 controlled-rerun preregistration.

```powershell
python -m src.launch_readiness
python -m src.launch_readiness --check
python -m http.server 8766 --directory growth_assets
```

See [launch readiness](docs/launch_readiness.md) and [deployment instructions](docs/deployment/streamlit_deployment.md). No dashboard secrets or environment variables are required. Public dashboard verification, external publication, distribution, demo recording, and the rerun remain pending.
