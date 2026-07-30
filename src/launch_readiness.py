"""Build and validate local launch-readiness materials from canonical outputs."""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from typing import Any

from .validate_data import ROOT, validate_all_datasets

OUTPUT_DIR = ROOT / "outputs"
ASSET_DIR = ROOT / "growth_assets"
ASSET_MD = ASSET_DIR / "enterprise_customer_service_automation_guide.md"
ASSET_HTML = ASSET_DIR / "enterprise_customer_service_automation_guide.html"
EXPERIMENT_JSON = ASSET_DIR / "selected_experiment.json"


def _load_analysis(path: Path = OUTPUT_DIR / "final_analysis.json") -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def select_experiment(analysis: dict[str, Any]) -> dict[str, Any]:
    """Select exactly one opportunity by the stored deterministic score tie-break."""
    opportunities = analysis["opportunities"]
    if not opportunities:
        raise ValueError("No data-backed opportunity is available for launch selection.")
    return sorted(opportunities, key=lambda item: (-item["score"], item["query_id"], item["opportunity_id"]))[0]


def _evidence_by_id() -> dict[str, Any]:
    results = validate_all_datasets()
    if not all(result.is_valid for result in results.values()):
        raise ValueError("Validated evidence is required for launch materials.")
    return {item.evidence_id: item for item in results["evidence"].records}


def build_launch_asset(analysis: dict[str, Any]) -> tuple[dict[str, Any], str, str]:
    """Return the selected experiment and deterministic Markdown/HTML asset."""
    selected = select_experiment(analysis)
    if selected["opportunity_id"] != "OPP001" or selected["query_id"] != "Q003":
        raise ValueError("The frozen ranking no longer selects the expected launch experiment.")
    evidence = _evidence_by_id()
    expected_ids = ["E008", "E004", "E005"]
    if selected["matched_evidence_ids"] != expected_ids:
        raise ValueError("Selected experiment evidence does not match the canonical output.")
    records = [evidence[item] for item in expected_ids]
    facts = [
        ("E008", "Typewise states that its platform supports multiple channels and uses defined automation levels, approvals, simulations, and audit trails."),
        ("E004", "Typewise publishes that STEF agents access AI support in Salesforce and can view, modify, or accept suggestions."),
        ("E005", "Typewise states that its data is hosted on AWS databases in the European Union with encryption at rest and TLS/SSL in transit."),
    ]
    sources = "\n".join(f"- [{item.evidence_id}: {item.title}]({item.source_url})" for item in records)
    markdown = f'''---
title: "How to evaluate enterprise customer service automation software"
description: "A buyer-oriented evaluation framework for enterprise customer service automation, using verified Typewise product, workflow, and security evidence."
canonical_query: "{selected['query_text']}"
selected_opportunity: "{selected['opportunity_id']}"
---

# How to evaluate enterprise customer service automation software

Enterprise teams evaluating customer service automation should start with the work that must be governed, not a promise of fully autonomous support. This guide is a practical evaluation framework for the exact buyer query: **{selected['query_text']}**.

## What the observed research snapshot shows

In the frozen primary-platform snapshot, Typewise was absent from **3 of 4** collected responses for this query. It appeared on ChatGPT at position 6 and was directly cited there. Google, Gemini, and Perplexity did not mention it. Salesforce was the leading competitor in the query-level result.

This is an observed, session-specific snapshot—not market share, a causal finding, or a prediction of what any platform will recommend later.

## An evaluation framework for enterprise buyers

### 1. Define the automation boundary

Ask which interactions can be automated, which require agent review, and how exceptions are routed. A useful enterprise evaluation should cover approval steps, escalation, simulations, and an audit trail—not just deflection volume.

**Verified product fact (E008):** {facts[0][1]}

### 2. Test the service-workflow fit

Evaluate where agents work today, what customer and ticket context is available, and whether people can inspect, modify, or accept suggested actions. Integration requirements, implementation effort, permissions, and ownership should be assessed in the buyer's own environment.

**Verified workflow example (E004):** {facts[1][1]}

### 3. Review data controls separately from functionality

For enterprise use, ask for the provider's current documentation on hosting, encryption, access controls, retention, and contractual commitments. Do not infer regional hosting or compliance from headquarters location alone.

**Verified Typewise statement (E005):** {facts[2][1]}

### 4. Run a controlled pilot

Use representative, low-risk request types; define a human handoff path; review quality; and document exceptions before scaling. Measure outcomes in the buyer's own workflow rather than relying on another organisation's result.

## Buyer checklist

- Which request types are appropriate for automation, review, or direct human handling?
- Can agents see enough ticket and customer context to review suggestions?
- Are approvals, escalation paths, and audit records defined for exceptions?
- What systems, data permissions, and implementation work are required?
- What evidence supports hosting, security, and operational controls for the intended deployment?
- What pilot quality, handoff, and operational measures will determine whether to expand?

## About this guide

This is an independent candidate-built growth experiment based on publicly available Typewise information. It is not an official Typewise publication. The framework is a recommendation for evaluating options; it does not guarantee an AI-platform mention, citation, performance outcome, integration result, or compliance outcome.

## Sources

{sources}
'''
    body = "".join([
        '<section id="overview"><h1>How to evaluate enterprise customer service automation software</h1><p>Enterprise teams should start with the work that must be governed, not a promise of fully autonomous support.</p></section>',
        '<nav><a href="#snapshot">Observed snapshot</a> · <a href="#framework">Evaluation framework</a> · <a href="#checklist">Buyer checklist</a> · <a href="#sources">Sources</a></nav>',
        '<section id="snapshot"><h2>What the observed research snapshot shows</h2><p>Typewise was absent from 3 of 4 collected primary-platform responses for this exact query. It appeared on ChatGPT at position 6 and was directly cited there. This is a session-specific observed snapshot, not market share or a prediction.</p></section>',
        '<section id="framework"><h2>An evaluation framework for enterprise buyers</h2><h3>Define the automation boundary</h3><p>Assess approval steps, escalation, simulations, and audit trails—not just deflection volume.</p><p><strong>Verified product fact (E008):</strong> ' + html.escape(facts[0][1]) + '</p><h3>Test the service-workflow fit</h3><p>Evaluate context, review, modification, acceptance, implementation requirements, and permissions in the buyer’s environment.</p><p><strong>Verified workflow example (E004):</strong> ' + html.escape(facts[1][1]) + '</p><h3>Review data controls separately</h3><p>Ask for current provider documentation on hosting, encryption, access controls, retention, and contracts. Do not infer them from headquarters location.</p><p><strong>Verified Typewise statement (E005):</strong> ' + html.escape(facts[2][1]) + '</p><h3>Run a controlled pilot</h3><p>Use representative low-risk requests, define human handoff, review quality, and document exceptions before scaling.</p></section>',
        '<section id="checklist"><h2>Buyer checklist</h2><ul><li>Define automation, review, and human-handling boundaries.</li><li>Verify ticket and customer context for review.</li><li>Specify approvals, escalation, and audit records.</li><li>Assess systems, permissions, and implementation work.</li><li>Request current security and hosting documentation.</li><li>Define pilot quality and handoff measures.</li></ul></section>',
        '<section id="sources"><h2>Sources</h2><ul>' + "".join(f'<li><a href="{html.escape(str(item.source_url), quote=True)}">{html.escape(item.evidence_id + ": " + item.title)}</a></li>' for item in records) + '</ul></section>',
        '<footer><p>Independent candidate-built growth experiment based on publicly available Typewise information; not an official Typewise publication. This framework does not guarantee an AI-platform mention, citation, performance outcome, integration result, or compliance outcome.</p></footer>',
    ])
    page = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>How to evaluate enterprise customer service automation software</title><meta name="description" content="A buyer-oriented framework for evaluating enterprise customer service automation with verified Typewise evidence."><style>body{{font-family:system-ui,sans-serif;line-height:1.6;max-width:820px;margin:40px auto;padding:0 20px;color:#17202a}}nav{{padding:12px 0;border-bottom:1px solid #ddd}}section{{margin:32px 0}}footer{{border-top:1px solid #ddd;font-size:.9rem}}</style></head><body>{body}</body></html>'
    return selected, markdown, page


def build_rerun_plan(analysis: dict[str, Any], selected: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """Pre-register a non-executed, isolated controlled rerun plan."""
    rows = [item for item in analysis["scopes"]["primary"]["observations"] if item["query_id"] == selected["query_id"]]
    query = next(item for item in analysis["scopes"]["primary"]["query_results"] if item["query_id"] == selected["query_id"])
    plan = {
        "plan_id": "R001",
        "status": "pre_registered_not_executed",
        "selected_opportunity_id": selected["opportunity_id"],
        "query": {"query_id": selected["query_id"], "query_text": selected["query_text"]},
        "platforms": ["google", "chatgpt", "gemini", "perplexity"],
        "account_sign_in_state": "Unknown at preregistration; record the visible state at each collection without changing it to obtain a preferred answer.",
        "region": "Unknown at preregistration; record the visible region if available.",
        "collection_protocol": "Use the retained exact query once per platform, preserve the full visible response and metadata, send no follow-up prompts, and classify complete generic guidance with vendor_order = [].",
        "baseline_observations": rows,
        "baseline_metrics": {"typewise_mentioned": query["typewise_mentioned"], "typewise_cited": query["typewise_cited"], "best_typewise_position": query["best_typewise_position"], "platforms_with_typewise": query["platforms_with_typewise"]},
        "timing_window": "No earlier than 14 days and no later than 42 days after verified public publication; record exact dates and do not substitute a different query.",
        "success_criteria": "Record a pre/post change only if the exact query is collected once on all four platforms and Typewise is mentioned or cited on an additional platform, or improves its best observed position, while retaining full capture evidence.",
        "failure_criteria": "No additional Typewise mention/citation or position improvement, incomplete collection, unusable capture, or changed query invalidates a directional comparison.",
        "generic_response_handling": "A complete exact-query generic response remains valid with vendor_order = []; it is not recollected to force vendor recommendations.",
        "ui_or_source_change_handling": "Record changed UI, missing source cards, unavailable URLs, login/CAPTCHA, or unavailable metadata verbatim. Do not infer or fabricate missing fields.",
        "non_interference_rule": "Do not overwrite data/observations.csv, retained captures, reviewed orders, or baseline metrics. Write only to research/reruns/R001_enterprise_customer_service_automation/ and outputs/reruns/R001_comparison.json after the rerun is complete.",
    }
    markdown = "# R001 controlled rerun plan\n\n" + "\n".join(f"- **{key.replace('_', ' ').title()}:** `{json.dumps(value, ensure_ascii=False, sort_keys=True)}`" for key, value in plan.items() if key not in {"baseline_observations", "baseline_metrics"}) + "\n\n## Frozen baseline\n\n```json\n" + json.dumps({"baseline_observations": rows, "baseline_metrics": plan["baseline_metrics"]}, indent=2, ensure_ascii=False) + "\n```\n"
    return plan, markdown


def validate_launch_package(asset_dir: Path = ASSET_DIR) -> list[str]:
    """Return deterministic launch-package validation errors without modifying data."""
    errors: list[str] = []
    for path in (ASSET_MD, ASSET_HTML, EXPERIMENT_JSON):
        if not path.exists():
            errors.append(f"Missing launch artifact: {path.name}")
    if errors:
        return errors
    markdown = ASSET_MD.read_text(encoding="utf-8")
    page = ASSET_HTML.read_text(encoding="utf-8")
    for token in ("E008", "E004", "E005", "<title>", "name=\"description\""):
        if token not in markdown + page:
            errors.append(f"Required evidence or metadata token is missing: {token}")
    if re.search(r"\b(TODO|TBD|lorem ipsum|placeholder)\b", markdown + page, re.IGNORECASE):
        errors.append("Unsupported placeholder text appears in the public asset.")
    anchors = set(re.findall(r'id="([^"]+)"', page))
    for anchor in re.findall(r'href="#([^"]+)"', page):
        if anchor not in anchors:
            errors.append(f"Broken internal link: #{anchor}")
    selected = json.loads(EXPERIMENT_JSON.read_text(encoding="utf-8"))
    if selected.get("opportunity_id") != "OPP001" or selected.get("matched_evidence_ids") != ["E008", "E004", "E005"]:
        errors.append("Selected experiment does not match the deterministic canonical ranking.")
    return errors


def write_launch_materials(root: Path = ROOT) -> None:
    """Build local asset and preregistration files; no publication or rerun occurs."""
    analysis = _load_analysis(root / "outputs" / "final_analysis.json")
    selected, markdown, page = build_launch_asset(analysis)
    asset_dir = root / "growth_assets"
    asset_dir.mkdir(parents=True, exist_ok=True)
    (asset_dir / ASSET_MD.name).write_text(markdown, encoding="utf-8")
    (asset_dir / ASSET_HTML.name).write_text(page, encoding="utf-8")
    (asset_dir / EXPERIMENT_JSON.name).write_text(json.dumps(selected, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    plan, plan_markdown = build_rerun_plan(analysis, selected)
    rerun_dir = root / "research" / "reruns" / "R001_enterprise_customer_service_automation"
    rerun_dir.mkdir(parents=True, exist_ok=True)
    (rerun_dir / "controlled_rerun_plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    (rerun_dir / "controlled_rerun_plan.md").write_text(plan_markdown, encoding="utf-8")
    (rerun_dir / "README.md").write_text("# R001 isolated rerun dataset\n\nThis directory is reserved for future post-publication captures. It must not overwrite the frozen Q001–Q020 baseline.\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build or validate local launch-readiness materials.")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        errors = validate_launch_package()
        if errors:
            print("Launch package validation failed:")
            print("\n".join(f"- {item}" for item in errors))
            return 1
        print("Launch package validation passed.")
        return 0
    write_launch_materials()
    print(f"Generated local launch materials in {ASSET_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
