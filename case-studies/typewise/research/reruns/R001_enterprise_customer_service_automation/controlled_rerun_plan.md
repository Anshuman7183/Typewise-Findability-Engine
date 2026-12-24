# R001 controlled rerun plan

- **Plan Id:** `"R001"`
- **Status:** `"pre_registered_not_executed"`
- **Selected Opportunity Id:** `"OPP001"`
- **Query:** `{"query_id": "Q003", "query_text": "Enterprise customer service automation software"}`
- **Platforms:** `["google", "chatgpt", "gemini", "perplexity"]`
- **Account Sign In State:** `"Unknown at preregistration; record the visible state at each collection without changing it to obtain a preferred answer."`
- **Region:** `"Unknown at preregistration; record the visible region if available."`
- **Collection Protocol:** `"Use the retained exact query once per platform, preserve the full visible response and metadata, send no follow-up prompts, and classify complete generic guidance with vendor_order = []."`
- **Timing Window:** `"No earlier than 14 days and no later than 42 days after verified public publication; record exact dates and do not substitute a different query."`
- **Success Criteria:** `"Record a pre/post change only if the exact query is collected once on all four platforms and Typewise is mentioned or cited on an additional platform, or improves its best observed position, while retaining full capture evidence."`
- **Failure Criteria:** `"No additional Typewise mention/citation or position improvement, incomplete collection, unusable capture, or changed query invalidates a directional comparison."`
- **Generic Response Handling:** `"A complete exact-query generic response remains valid with vendor_order = []; it is not recollected to force vendor recommendations."`
- **Ui Or Source Change Handling:** `"Record changed UI, missing source cards, unavailable URLs, login/CAPTCHA, or unavailable metadata verbatim. Do not infer or fabricate missing fields."`
- **Non Interference Rule:** `"Do not overwrite data/observations.csv, retained captures, reviewed orders, or baseline metrics. Write only to research/reruns/R001_enterprise_customer_service_automation/ and outputs/reruns/R001_comparison.json after the rerun is complete."`

## Frozen baseline

```json
{
  "baseline_observations": [
    {
      "observation_id": "OBS013",
      "platform": "google",
      "query_id": "Q003",
      "response_classification": "vendor-bearing",
      "scope": "primary",
      "typewise_cited": false,
      "typewise_mentioned": false,
      "typewise_position": null,
      "vendor_order": [
        "Salesforce",
        "Zendesk",
        "Freshworks",
        "Zoho Desk",
        "NICE",
        "HubSpot",
        "DevRev"
      ]
    },
    {
      "observation_id": "OBS014",
      "platform": "chatgpt",
      "query_id": "Q003",
      "response_classification": "vendor-bearing",
      "scope": "primary",
      "typewise_cited": true,
      "typewise_mentioned": true,
      "typewise_position": 6,
      "vendor_order": [
        "Salesforce",
        "Zendesk",
        "Genesys",
        "NICE",
        "ServiceNow",
        "Typewise",
        "Ada",
        "Freshworks",
        "Decagon",
        "Intercom"
      ]
    },
    {
      "observation_id": "OBS015",
      "platform": "gemini",
      "query_id": "Q003",
      "response_classification": "vendor-bearing",
      "scope": "primary",
      "typewise_cited": false,
      "typewise_mentioned": false,
      "typewise_position": null,
      "vendor_order": [
        "Salesforce",
        "Zendesk",
        "ServiceNow",
        "Helpshift",
        "Intercom"
      ]
    },
    {
      "observation_id": "OBS016",
      "platform": "perplexity",
      "query_id": "Q003",
      "response_classification": "vendor-bearing",
      "scope": "primary",
      "typewise_cited": false,
      "typewise_mentioned": false,
      "typewise_position": null,
      "vendor_order": [
        "Salesforce",
        "Microsoft Dynamics 365",
        "Zendesk",
        "ServiceNow",
        "Genesys",
        "Freshworks",
        "Kustomer"
      ]
    }
  ],
  "baseline_metrics": {
    "typewise_mentioned": true,
    "typewise_cited": true,
    "best_typewise_position": 6,
    "platforms_with_typewise": [
      "chatgpt"
    ]
  }
}
```
