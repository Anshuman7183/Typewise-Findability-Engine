# Data quality audit

`python -m src.audit_observations` never changes observations. It checks validation failures, duplicate combinations, raw-result length, vendor extraction, cited-domain consistency, URL/citation consistency, retained raw-file presence, and raw-file SHA-256 integrity. Outputs are audit evidence, not a substitute for reviewing the original captured result.
