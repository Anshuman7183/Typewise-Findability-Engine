# Visibility-analysis methodology

The analysis accepts only validated observations and always carries a labelled platform scope.

## Scopes

- `primary` (default): Google, ChatGPT, Gemini, and Perplexity.
- `extended`: Claude and Copilot only.
- `all`: all six canonical platforms.

Primary metrics cannot change merely because extended observations are added. Extended and all-platform metrics are generated only through an explicit scope and use scope-labelled metadata and filenames.

```powershell
python -m src.calculate_visibility
python -m src.calculate_visibility --scope extended
python -m src.calculate_visibility --scope all
python -m src.generate_report --scope primary
python -m src.score_opportunities --scope primary
```

Opportunity generation defaults to primary observations. No metric combines tiers without labelling the scope.

## Formulas

- Typewise mention rate = scoped observations where Typewise is mentioned Ã· total valid scoped observations.
- Typewise citation rate = scoped observations containing a captured Typewise website citation Ã· total valid scoped observations.
- Vendor share of voice = scoped observations mentioning the vendor Ã· total valid scoped observations.
- Average vendor position uses the one-based first occurrence in observations that contain the vendor.

A vendor is counted at most once per observation. First-appearance order is preserved. Typewise is excluded from the most-visible-competitor calculation; ties resolve alphabetically.

## Segmentation and gaps

Platform segments contain only platforms in the selected scope. Category segments join observations to query categories through `query_id`.

Query readiness is `complete` only when every platform in the selected scope is present: four for primary, two for extended, or six for all. This analytical readiness does not alter the project gate of at least 60 valid primary observations.

Canonical cited domains are derived only from captured HTTP(S) URLs, counted at most once per observation, and ordered by frequency then domain. Literal `Unknown` values never become domains.

## Citation limitations

Citation-label completeness and URL completeness are separate. A provider can show visible citation labels without exposing their URLs. Such a genuine answer remains usable, with the URL limitation reported rather than converted into â€œno citationsâ€ or a fabricated URL.

## Vendor canonicalization

Focused Q001 support includes Gorgias, Yuma AI, Tidio, eesel AI, Decagon, Sierra, and Creatio. `Yuma AI`/`yuma.ai` and `eesel AI`/`eesel.ai` map to their canonical names when customer-service relevance is visible. Sierra requires customer-service, enterprise, automation, platform, or AI-agent context.

`Freshdesk` maps to Freshworks. `Freddy AI` is not independently mapped without Freshdesk/Freshworks context. `Fin AI` maps to Intercom only when Intercom context is present. Whole-phrase matching prevents partial-word aliases.

## Limitations

Zero observations produce zero-safe metrics and no rankings. The final dashboard and executive report read a canonical deterministic export; they do not recalculate metrics or mutate production data. The snapshot remains affected by time, geography, personalization, account, model, session, and product changes. A complete generic-guidance response with an empty vendor order is valid, while its absence of vendors is not treated as missing data. The reporting milestone does not launch a growth experiment or claim that an evidence match requires a platform mention.
