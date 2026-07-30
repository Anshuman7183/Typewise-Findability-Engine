# Typewise Findability Engine

An independent research tool for measuring how often Typewise appears in AI-assisted customer-service software discovery.

## Why I built this

Buyers increasingly start software research in search engines and AI assistants. A company can have useful product evidence and still be absent from the answers buyers see first.

I built this project to make that gap observable. It uses a fixed set of buyer-intent queries, retains exact-query responses, and turns the collected evidence into visibility metrics and a ranked experiment backlog. It is an independent candidate research project, not an official Typewise product or study.

## What the project does

1. Maintains a fixed library of buyer-intent queries.
2. Collects one exact-query response from six discovery platforms.
3. Normalizes substantive vendor mentions and visible citations.
4. Checks extracted vendor order against a reviewed baseline.
5. Calculates Typewise visibility by platform, query, category, and scope.
6. Matches verified Typewise evidence to observed query gaps.
7. Produces a deterministic, data-backed opportunity backlog.
8. Presents the results in a read-only Streamlit dashboard.

## Current dataset

| Item | Count |
| --- | ---: |
| Buyer queries | 20 |
| Primary observations | 80 |
| Extended observations | 40 |
| Total observations | 120 |
| Verified Typewise evidence records | 10 |

Primary scope contains Google, ChatGPT, Gemini, and Perplexity. Extended scope contains Claude and Microsoft Copilot. The scopes are always reported separately before they are combined into the all-platform view.

A complete generic response can validly have an empty `vendor_order` when it contains no substantive vendor recommendation. That is recorded as an observation, not treated as missing data.

## Key findings from the frozen snapshot

| Scope | Typewise mention rate | Typewise citation rate | Leading competitor |
| --- | ---: | ---: | --- |
| Primary | 12/80 (15.00%) | 9/80 (11.25%) | Zendesk |
| Extended | 0/40 (0.00%) | 0/40 (0.00%) | Intercom |
| All platforms | 12/120 (10.00%) | 9/120 (7.50%) | Zendesk |

The current analysis contains 16 data-backed opportunities. Typewise was absent from all four primary-platform observations for eight of the 20 query summaries: Q001, Q002, Q005–Q008, Q013, and Q017.

These are results from the captured observation period. They are not permanent market-share estimates, causal findings, or predictions of future platform behaviour.

## Dashboard

The Streamlit dashboard has seven sections:

- Executive summary
- Visibility analysis
- Query-gap analysis
- Competitor analysis
- Opportunity backlog
- Evidence view
- Data quality

It reads the canonical final analysis without importing observations or changing production data.

```powershell
streamlit run app.py
```

There is no public dashboard URL yet.

## Example: Q003

**Query:** `Enterprise customer service automation software`

The primary scope has all four platform observations for Q003. Typewise appeared on ChatGPT at position 6 and was directly cited; it was absent from the other three primary responses. Salesforce was the leading competitor in the query-level result.

The deterministic backlog ranks this as `OPP001` with a score of 23. Its matched evidence is E008 (automation levels, approvals, simulations, and audit trails), E004 (a published STEF Salesforce workflow example), and E005 (published EU hosting and encryption controls). The selected local asset is a buyer guide, not a claim that any platform should mention Typewise.

## Project structure

```text
data/             Frozen query, observation, and evidence CSV datasets.
research/         Retained captures, reviewed vendor orders, and future rerun isolation.
src/              Validation, normalization, analysis, reporting, and launch-readiness modules.
tests/            Regression and data-integrity tests.
outputs/          Deterministic reports, CSV exports, and canonical final analysis.
growth_assets/    Local publication-ready asset generated from verified evidence.
launch_materials/ Distribution copy and demo materials; neither has been published or recorded.
docs/             Collection, methodology, scoring, quality, deployment, and launch notes.
app.py            Read-only Streamlit dashboard entry point.
```

## Running locally

The pinned dependencies have been verified with Python 3.12. Create a virtual environment, install them, validate the data, run the tests, and start the dashboard:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.validate_data
python -m pytest
streamlit run app.py
```

## Regenerating reports and exports

These commands rebuild the existing scope-labelled analysis, quality audit, opportunity exports, and canonical final outputs:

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

The dashboard reads `outputs/final_analysis.json`. It does not recalculate metrics at runtime or mutate the frozen datasets.

## Methodology

Each observation uses the exact stored query text and a fresh platform search or conversation. The protocol does not use follow-up prompts to obtain a preferred answer. Vendor order is derived from the first substantive appearance, then checked against a reviewed vendor-order baseline.

Primary and extended platforms remain separate analytical scopes. Only visible citations and captured HTTP(S) URLs become citation domains. When account state, region, source URL, or other metadata is unavailable, it is retained as `Unknown` rather than inferred.

Read the supporting documentation for the full process:

- [Collection protocol](docs/observation_collection_protocol.md)
- [Visibility methodology](docs/visibility_methodology.md)
- [Evidence matching](docs/evidence_matching.md)
- [Opportunity scoring](docs/opportunity_scoring.md)
- [Data quality audit](docs/data_quality_audit.md)
- [Launch readiness](docs/launch_readiness.md)

## Limitations

- Platform responses can change with time, region, account state, model, personalization, and product changes.
- Some visible citation labels did not expose usable source URLs; those URLs remain unavailable.
- The dataset is observational and is not a market-share study.
- Evidence matches and opportunity recommendations are evidence-backed prioritization inputs, not causal guarantees.
- This is not an official Typewise study, product, or publication.

## Tests and data integrity

The latest full run passed **308 tests**. The project also checks deterministic output generation, duplicate reviewed-order keys, atomic observation import, canonical vendor extraction, and the read-only dashboard contract.

The Q001–Q020 collection is frozen at 120 observations. Production data and reviewed orders are validated before analysis; the planned controlled rerun is isolated and must not overwrite the baseline.

## Status

### Completed

- Query collection, normalization, and reviewed vendor-order validation
- Scoped visibility, competitor, and query-gap analysis
- Evidence matching and deterministic opportunity scoring
- Read-only dashboard, final reports, exports, and local launch materials

### Pending external work

- Public dashboard deployment and verification
- Publication and distribution of the prepared asset
- Demo recording
- The pre-registered controlled rerun

See the [roadmap](ROADMAP.md) for the current distinction between local completion and external work.

## Author and disclosure

Built by Anshuman Nayak as an independent research and engineering project. It is not an official Typewise product or publication.
