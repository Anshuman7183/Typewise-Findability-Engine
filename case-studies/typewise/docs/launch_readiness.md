# Launch-readiness runbook

## Status

- Collection: complete (Q001–Q020, 120 retained observations).
- Analysis/reporting: complete.
- Launch readiness: complete when the checks below pass locally.
- External publication: pending.
- Public dashboard verification: complete at [typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app](https://typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app/).
- Demo recording: pending.
- Controlled rerun: pending and pre-registered only.

## Selected experiment

OPP001 / Q003 is selected automatically by descending deterministic opportunity score, then `query_id`, then `opportunity_id`. It is not a preference selection.

- Target query: `Enterprise customer service automation software`
- Observed gap: Typewise absent from 3 of 4 primary observations; appeared on ChatGPT at position 6 and was directly cited.
- Supporting platforms: Google, Gemini, Perplexity.
- Evidence: E008, E004, E005.
- Primary success metric: qualified guide views and buyer conversations.
- Secondary observation metrics: an additional platform mention or citation, or improved best observed position in R001.
- Limitation: neither publication, traffic, evidence matching, nor rerun change guarantees AI-platform inclusion or a causal effect.

## Commands

Regenerate deterministic reporting:

```powershell
python -m src.final_reporting
```

Build and validate the local launch package:

```powershell
python -m src.launch_readiness
python -m src.launch_readiness --check
```

Preview the standalone asset:

```powershell
python -m http.server 8766 --directory growth_assets
```

Then open `http://127.0.0.1:8766/enterprise_customer_service_automation_guide.html` and stop the temporary server after checking it.

Start the dashboard:

```powershell
streamlit run app.py --server.headless true
```

Validate the frozen baseline:

```powershell
python -m src.validate_data
python -m src.audit_observations
python -m pytest --durations=20
```

## Future controlled rerun

Do not execute R001 until the asset is publicly published and the defined 14–42 day window has opened. Use the exact pre-registered plan in `research/reruns/R001_enterprise_customer_service_automation/controlled_rerun_plan.json`. Store new captures only in that isolated rerun directory and comparison output only at `outputs/reruns/R001_comparison.json`; never overwrite the frozen baseline.
