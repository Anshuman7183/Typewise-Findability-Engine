# Deploy the read-only Streamlit dashboard

## Deployment status

Public deployment is verified on Streamlit Community Cloud: [typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app](https://typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app/). The public app returned HTTP 200 and its Overview rendered the frozen 20-query, 120-observation snapshot. No secrets are configured.

## Runtime contract

- Entry point: `app.py`
- Start command: `streamlit run app.py --server.headless true`
- Required generated input: `outputs/final_analysis.json`
- Runtime writes: none. The dashboard reads the canonical final analysis only.
- Secrets: none required. Do not add `.streamlit/secrets.toml` to version control.

## Lowest-complexity option: Streamlit Community Cloud

1. Push the repository including `app.py`, `requirements.txt`, `.streamlit/config.toml`, and generated `outputs/final_analysis.json` to the deployment branch.
2. Create an app with `app.py` as the entry point and Python 3.12 (or a compatible supported runtime).
3. Confirm the landing page loads and the seven dashboard sections render.
4. Verify the public URL, record the result in the launch execution log, and update repository status only after that check is complete.

## Local health check

```powershell
streamlit run app.py --server.headless true --server.address 127.0.0.1 --server.port 8765
Invoke-WebRequest http://127.0.0.1:8765
```

Expected result: HTTP 200. Stop the temporary process after the check.

## Environment variables

No environment variables are required for the dashboard or asset preview. The historical `GEMINI_API_KEY` entry in `.env.example` is not used by the frozen reporting/dashboard path and must remain empty unless a separately approved feature needs it.

## Troubleshooting

- **Missing analysis file:** run `python -m src.final_reporting` before starting the app.
- **Dependency mismatch:** recreate the environment from the exact versions in `requirements.txt`.
- **Stale dashboard data:** regenerate final outputs, then restart Streamlit; do not edit observations or outputs by hand.
- **Deployment cannot read outputs:** ensure `outputs/final_analysis.json` is included in the deployment artifact despite the general generated-output ignore rule.
- **Unexpected write at runtime:** stop deployment and inspect the app; its runtime contract is read-only.
