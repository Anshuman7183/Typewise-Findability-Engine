# Product Requirements Document

## Typewise Findability Engine

**Version:** 1.0
**Project type:** Candidate-built growth experiment
**Primary objective:** Strengthen application for Typewise AI Growth Engineer
**Recommended effort cap:** 10Ã¢â‚¬â€œ12 focused hours
**Deployment:** Streamlit Community Cloud or another free public host
**Repository:** Public GitHub repository
**Status:** Collection, final reporting, and local launch-readiness materials complete; external publication, dashboard deployment verification, demo recording, and controlled rerun remain open.

---

## 1. Executive Summary

The Typewise Findability Engine is a small AI-powered growth research system that measures whether Typewise appears when customer-service buyers research AI support platforms.

The system will analyse a focused set of high-intent buyer questions across Google, ChatGPT, Gemini, and Perplexity. It will identify:

* whether Typewise appears;
* which competitors appear most often;
* which external sources influence the results;
* which Typewise proof points are missing;
* which growth experiments should be prioritised.

The project will then turn one high-priority finding into a real, publicly accessible growth asset.

This is not intended to become a production SaaS platform. It is a focused proof that the candidate can:

* understand a real commercial problem;
* use AI to accelerate research and analysis;
* build an autonomous system;
* convert findings into action;
* launch an experiment quickly;
* document a repeatable growth process.

---

## 2. Problem Statement

Typewise has enterprise customers, customer-success evidence, technical differentiation, and a credible product. However, buyers searching for customer-service AI platforms may discover larger incumbents before they encounter Typewise.

The core problem is:

> Typewise may have strong product evidence but insufficient visibility across the places where customer-service leaders research solutions.

Typewise needs a practical way to answer:

1. For which buyer questions does Typewise currently appear?
2. Which competitors dominate those questions?
3. Which websites, articles, communities, and sources influence recommendations?
4. Which Typewise proof points are not being surfaced?
5. What can the company publish or distribute next to improve visibility?

---

## 3. Product Goal

Build a working system that converts buyer-search data into a prioritised growth backlog and launches one real experiment based on the findings.

The final project should communicate:

> Ã¢â‚¬Å“I did not only suggest growth channels. I investigated TypewiseÃ¢â‚¬â„¢s discovery problem, built a way to measure it, identified specific opportunities, and launched the first experiment.Ã¢â‚¬Â

---

## 4. Success Criteria

The MVP is successful when it produces all of the following:

* 20 high-intent customer-service buyer queries;
* results collected from four discovery surfaces;
* structured analysis of at least 60 valid responses or result pages;
* Typewise mention and citation rates;
* competitor share-of-voice analysis;
* a ranked list of at least 10 growth opportunities;
* a Typewise evidence library;
* one publicly launched growth asset;
* one deployed dashboard;
* one concise demo video;
* one clear README explaining the methodology, findings, limitations, and next steps.

The project does **not** need to produce revenue or pipeline before submission.

---

## 5. Hard Scope Limit

The project must remain within a maximum of approximately 10Ã¢â‚¬â€œ12 focused hours.

Development stops when the acceptance criteria are satisfied.

Do not add:

* authentication;
* user accounts;
* payment systems;
* multi-tenant support;
* scheduled background jobs;
* complex web scraping;
* browser automation across every platform;
* a React or Next.js frontend;
* vector databases;
* agent orchestration frameworks;
* real-time monitoring;
* large language model fine-tuning;
* elaborate cloud infrastructure.

The purpose is to prove commercial thinking and execution speed, not architectural complexity.

---

## 6. Target Users

### Primary user

Typewise founders or growth team members who want to understand where Typewise is missing from buyer research.

### Secondary user

The candidate presenting the project during the Typewise application and 48-hour challenge.

---

## 7. Primary User Story

> As a Typewise founder, I want to see where buyers encounter Typewise and its competitors so that I can prioritise growth experiments based on evidence rather than assumptions.

### Supporting user stories

As a founder, I want to:

* identify important buyer queries where Typewise is absent;
* see which competitors dominate each category;
* identify the sources influencing AI and search recommendations;
* connect visibility gaps to existing Typewise evidence;
* receive specific experiments rather than generic marketing advice;
* understand how each opportunity was prioritised.

---

## 8. Core Product Hypotheses

### Hypothesis 1

Typewise is less visible than larger competitors for high-intent customer-service AI searches.

### Hypothesis 2

Typewise has relevant proof points that are not consistently represented in search and AI-generated answers.

### Hypothesis 3

Specific vertical and compliance-oriented topics may provide better discovery opportunities than broad searches such as Ã¢â‚¬Å“best AI customer service platform.Ã¢â‚¬Â

### Hypothesis 4

Third-party sources, customer stories, comparison pages, consultants, newsletters, and industry publications may influence AI recommendations more than additional generic blog posts.

### Hypothesis 5

A small number of focused experiments can produce more useful signals than a large undifferentiated content plan.

---

## 9. MVP Scope

The MVP contains five modules.

### Module 1: Buyer Query Library

Create a dataset of 20 high-intent queries divided into five categories.

#### Category A: General category discovery

1. Best AI customer service platform
2. Best AI agent for customer support
3. Enterprise customer service automation software
4. AI platform for automating customer support

#### Category B: Competitor and alternative searches

5. Best alternative to Intercom Fin
6. Best alternative to Zendesk AI
7. Intercom Fin competitors for enterprise support
8. Customer service AI platforms compared

#### Category C: European enterprise and compliance

9. GDPR-compliant AI customer service platform
10. Secure AI customer support platform for European enterprises
11. EU-based AI customer service software
12. AI customer support platform with human oversight

#### Category D: Business outcomes

13. How to reduce customer service handling time with AI
14. AI tools to reduce support costs
15. How to automate repetitive customer-service requests
16. AI platform to improve customer-service response time

#### Category E: Vertical and workflow searches

17. AI customer service platform for logistics companies
18. Multilingual AI customer support for European businesses
19. AI support automation for e-commerce companies
20. AI customer service platform with CRM integrations

Each query must include:

* query text;
* category;
* buyer-intent score;
* relevance to Typewise;
* date collected.

---

### Module 2: Discovery Result Collection

Collect results from:

* Google;
* ChatGPT;
* Gemini;
* Perplexity.

Collection may be manual. The project should not spend time building fragile scraping systems.

For each query and platform, record:

* raw response or summary;
* vendors mentioned;
* vendor order;
* whether Typewise appears;
* whether Typewise is directly cited;
* cited domains;
* answer date;
* notes about the result.

Target:

* 20 queries;
* four platforms;
* up to 80 observations.

A minimum of 60 valid observations is acceptable if one platform cannot produce usable results for every query.

---

### Module 3: Visibility Analysis

The analysis pipeline will calculate:

#### Typewise mention rate

Percentage of observations in which Typewise is mentioned.

#### Typewise citation rate

Percentage of observations containing a direct Typewise website citation.

#### Competitor share of voice

Frequency with which each competitor appears across all observations.

#### Average position

Average order in which a vendor appears when mentioned.

#### Category coverage

Visibility by:

* general discovery;
* alternatives;
* compliance;
* business outcomes;
* industry and workflow.

#### Source influence

Domains most frequently cited or referenced in recommendations.

#### Visibility gaps

Queries where:

* Typewise is absent;
* competitors appear frequently;
* Typewise has relevant evidence;
* buyer intent is high.

---

### Module 4: Typewise Evidence Library

Create a small structured dataset of publicly available Typewise proof points.

Suggested fields:

* evidence ID;
* title;
* evidence type;
* industry;
* problem addressed;
* metric or outcome;
* source URL;
* relevant buyer-query categories;
* date accessed.

Evidence types may include:

* customer stories;
* product capabilities;
* integration information;
* security claims;
* compliance information;
* operational outcomes;
* industry-specific use cases.

The evidence library should contain approximately 10Ã¢â‚¬â€œ15 items.

Do not copy large sections of Typewise content. Store short factual summaries and links.

---

### Module 5: Opportunity Backlog

The system will connect visibility gaps with Typewise evidence and generate actionable growth experiments.

Each opportunity must contain:

* affected query;
* category;
* visibility gap;
* dominant competitors;
* influential sources;
* relevant Typewise evidence;
* recommended experiment;
* expected signal;
* effort estimate;
* opportunity score.

---

## 10. Opportunity Scoring

Use a simple, transparent scoring model.

Each opportunity receives a score from 1 to 5 for:

* **Buyer intent:** How close is the query to a buying decision?
* **Typewise relevance:** How strongly does the product fit the need?
* **Evidence strength:** Does Typewise already have credible proof?
* **Competitor dominance:** How strongly do competitors control the result?
* **Execution ease:** Can an experiment be launched quickly?

### Formula

```text
Opportunity Score =
Buyer Intent
+ Typewise Relevance
+ Evidence Strength
+ Competitor Dominance
+ Execution Ease
```

Maximum score: 25.

This is a candidate-created prioritisation model, not an established marketing standard. The README must state this clearly.

---

## 11. Standout Differentiator

Most similar projects will stop at competitor charts or keyword analysis.

This project must include a **Proof-to-Query Matcher**.

The matcher connects:

```text
Buyer question
Ã¢â€ â€™ Typewise visibility gap
Ã¢â€ â€™ Existing Typewise evidence
Ã¢â€ â€™ Recommended growth asset
Ã¢â€ â€™ Suggested distribution channel
```

Example:

```text
Query:
AI customer service platform for logistics companies

Gap:
Typewise is absent while larger competitors dominate.

Existing proof:
Typewise has customer evidence from logistics and transport organisations.

Recommended asset:
A practical buyer guide for AI customer service in European logistics.

Distribution:
Logistics technology newsletters, CX consultants, LinkedIn posts,
relevant communities, and industry associations.
```

This feature makes the project commercially useful rather than merely analytical.

---

## 12. Live Growth Experiment

The project must launch one real public experiment.

### Recommended experiment

**AI Customer Service for European Logistics Teams**

This should be a concise, useful web pageÃ¢â‚¬â€not a generic promotional article.

The page should include:

1. Common customer-service challenges in logistics
2. Where AI agents can reduce manual workload
3. Evaluation criteria for enterprise buyers
4. Security, multilingual, integration, and human-oversight considerations
5. Relevant public Typewise evidence
6. A simple buyer checklist
7. Links to original Typewise sources
8. A clear disclosure that the page is a candidate-built experiment

### Required disclosure

> This is an independent candidate-built growth experiment based on publicly available Typewise information. It is not an official Typewise publication.

### Deployment

Use one of:

* GitHub Pages;
* a static HTML page;
* Streamlit;
* another simple free hosting platform.

Do not build a separate CMS.

---

## 13. Distribution Experiment

Publishing the page alone is insufficient.

Perform one small distribution action.

Acceptable options:

* share the page in one relevant customer-service or logistics community;
* publish a concise LinkedIn post explaining the findings;
* send personalised outreach to three relevant CX consultants or newsletter authors;
* post a useful summary in a relevant subreddit, where permitted;
* submit the resource to one relevant industry directory or community.

The distribution must be honest and non-spammy.

Record:

* channel;
* date;
* message used;
* resulting views, clicks, replies, or feedback;
* limitations.

One real action is enough.

---

## 14. Functional Requirements

### FR-1: Load query data

The system must load buyer queries from a CSV file.

### FR-2: Load collected observations

The system must load search and AI results from a structured CSV file.

### FR-3: Extract vendors

The system must identify vendors mentioned in each observation.

A predefined vendor alias dictionary may be used.

Example:

```python
{
    "Typewise": ["typewise"],
    "Intercom": ["intercom", "fin"],
    "Zendesk": ["zendesk", "zendesk ai"],
    "Ada": ["ada"],
    "Forethought": ["forethought"]
}
```

### FR-4: Detect Typewise visibility

For every observation, determine:

* mentioned or not mentioned;
* cited or not cited;
* position if present.

### FR-5: Calculate visibility metrics

The system must calculate:

* mention rate;
* citation rate;
* competitor frequency;
* category visibility;
* platform visibility.

### FR-6: Match evidence to gaps

The system must suggest relevant Typewise evidence for each high-priority query.

This may use:

* keyword matching;
* category matching;
* Gemini classification.

A deterministic fallback must exist if the LLM call fails.

### FR-7: Generate backlog

The system must generate a ranked CSV or table of growth opportunities.

### FR-8: Export findings

The system must export:

* `visibility_report.md`;
* `opportunity_backlog.csv`;
* dashboard charts;
* key findings summary.

### FR-9: Display dashboard

The dashboard must allow filtering by:

* platform;
* query category;
* vendor;
* opportunity priority.

---

## 15. Dashboard Requirements

The dashboard should contain only four sections.

### Section 1: Executive Overview

Display:

* observations analysed;
* Typewise mention rate;
* Typewise citation rate;
* number of high-priority opportunities;
* most visible competitor.

### Section 2: Competitive Visibility

Display:

* competitor share-of-voice chart;
* Typewise visibility by platform;
* Typewise visibility by query category.

### Section 3: Query-Level Gaps

Display a searchable table containing:

* query;
* platform;
* Typewise present;
* competitors;
* cited sources;
* opportunity score.

### Section 4: Recommended Experiments

Display the prioritised backlog with:

* problem;
* supporting evidence;
* proposed action;
* suggested channel;
* expected signal.

No additional screens are necessary.

---

## 16. Data Model

### `queries.csv`

```text
query_id
query_text
category
buyer_intent_score
typewise_relevance_score
collected_date
```

### `observations.csv`

```text
observation_id
query_id
platform
raw_result
vendors_mentioned
vendor_order
typewise_mentioned
typewise_position
typewise_cited
cited_domains
collected_date
notes
```

### `typewise_evidence.csv`

```text
evidence_id
title
evidence_type
industry
problem_addressed
outcome_summary
source_url
relevant_categories
accessed_date
```

### `opportunity_backlog.csv`

```text
opportunity_id
query_id
visibility_gap
dominant_competitors
influential_sources
matched_evidence_ids
recommended_experiment
distribution_channel
expected_signal
effort_score
total_opportunity_score
status
```

---

## 17. Technical Architecture

```text
CSV datasets
    Ã¢â€ â€œ
Python data-validation layer
    Ã¢â€ â€œ
Vendor and citation extraction
    Ã¢â€ â€œ
Visibility metrics
    Ã¢â€ â€œ
Proof-to-Query Matcher
    Ã¢â€ â€œ
Opportunity scoring
    Ã¢â€ â€œ
Streamlit dashboard + exported reports
```

### Recommended stack

* Python 3.11+
* Streamlit
* Pandas
* Pydantic
* Gemini API for optional classification
* Matplotlib or Streamlit native charts
* CSV storage
* Pytest
* GitHub
* Streamlit Community Cloud

### Why this stack

It is:

* quick to build;
* easy to inspect;
* easy to deploy;
* consistent with your existing skills;
* sufficient for the projectÃ¢â‚¬â„¢s purpose.

---

## 18. Suggested Repository Structure

```text
typewise-findability-engine/
Ã¢â€â€š
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ app.py
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ README.md
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ requirements.txt
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ .env.example
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ LICENSE
Ã¢â€â€š
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ data/
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ queries.csv
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ observations.csv
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ typewise_evidence.csv
Ã¢â€â€š
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ src/
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ schemas.py
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ validate_data.py
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ extract_vendors.py
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ calculate_visibility.py
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ match_evidence.py
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ score_opportunities.py
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ generate_report.py
Ã¢â€â€š
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ outputs/
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ visibility_report.md
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ opportunity_backlog.csv
Ã¢â€â€š
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ experiment/
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ logistics_ai_customer_service.html
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ experiment_results.md
Ã¢â€â€š
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ tests/
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ test_extraction.py
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ test_metrics.py
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ test_scoring.py
Ã¢â€â€š
Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ assets/
    Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ architecture.png
    Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ dashboard.png
    Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ demo.gif
```

---

## 19. Development Plan

### Phase 1: Research setup

Complete:

* 20 buyer queries;
* vendor alias list;
* Typewise evidence library;
* observation template.

Do not write application code before the datasets are structured.

### Phase 2: Data collection

Collect results manually from the four target surfaces.

Store raw answers and citations consistently.

Do not automate browser interactions.

### Phase 3: Analysis pipeline

Build:

* schema validation;
* vendor extraction;
* citation extraction;
* visibility calculations;
* category summaries;
* opportunity scoring.

### Phase 4: Dashboard

Build the four required dashboard sections.

Prioritise clarity over visual sophistication.

### Phase 5: Live experiment

Create and publish the logistics buyer resource.

Complete one distribution action.

### Phase 6: Presentation

Prepare:

* README;
* screenshots;
* demo GIF or video;
* findings summary;
* limitations;
* next-step recommendations.

---

## 20. Acceptance Criteria

The project is complete when:

### Data

* [ ] Twenty buyer queries exist.
* [ ] At least 60 valid observations exist.
* [ ] At least eight competitors are tracked.
* [ ] At least ten Typewise evidence items exist.
* [ ] All datasets pass validation.

### Analysis

* [ ] Typewise mention rate is calculated.
* [ ] Typewise citation rate is calculated.
* [ ] Competitor share of voice is calculated.
* [ ] Visibility is segmented by platform and category.
* [ ] At least ten opportunities are scored.
* [ ] Every high-priority opportunity includes matched Typewise evidence.

### Product

* [ ] Dashboard is publicly deployed.
* [ ] Filters work correctly.
* [ ] Reports can be exported or viewed.
* [ ] No fabricated data or metrics are presented.

### Experiment

* [ ] One public growth asset is deployed.
* [ ] The independent-project disclosure is visible.
* [ ] One distribution action is completed.
* [ ] Any resulting signal is documented honestly.

### Presentation

* [ ] README explains the business problem.
* [ ] README includes architecture and methodology.
* [ ] README includes screenshots.
* [ ] README includes key findings.
* [ ] README includes limitations.
* [ ] Demo video is no longer than approximately three minutes.

---

## 21. Testing Requirements

Keep testing narrow.

### Required tests

Test that:

* vendor aliases are detected correctly;
* Typewise mentions are not confused with unrelated words;
* mention rates are calculated correctly;
* duplicate observations are rejected;
* opportunity scores remain within the valid range;
* missing values do not crash the dashboard.

Approximately 8Ã¢â‚¬â€œ12 focused unit tests are sufficient.

Do not pursue exhaustive test coverage.

---

## 22. Ethical and Credibility Requirements

The project must:

* use only public information;
* avoid pretending to represent Typewise;
* disclose that the experiment is independently built;
* avoid spam or automated mass outreach;
* avoid fabricated traffic, pipeline, or conversion claims;
* preserve raw observations for verification;
* state that AI-generated search results can change over time;
* timestamp every collected result;
* distinguish observed data from candidate-created scoring.

Credibility is more important than impressive-looking numbers.

---

## 23. Key Findings Format

The final report should lead with no more than five findings.

Example structure:

1. Typewise appeared in X% of analysed observations.
2. Visibility was strongest in category A and weakest in category B.
3. Competitors X and Y dominated high-intent alternative searches.
4. Sources from domains A, B, and C repeatedly influenced recommendations.
5. Typewise has strong evidence for opportunity Z, making it the best first experiment.

Replace all placeholders with real results.

---

## 24. Demo Script

The demo should be approximately two to three minutes.

### Opening

> TypewiseÃ¢â‚¬â„¢s job post describes a clear problem: buyers researching AI customer-service platforms frequently find incumbents before they find Typewise. I built a small system to measure that gap and turn it into growth experiments.

### Data

> I created 20 high-intent buyer questions across category discovery, competitors, compliance, outcomes, and industry use cases. I then collected results from Google and three AI research surfaces.

### Dashboard

> The dashboard shows where Typewise appears, which competitors dominate, and which sources repeatedly influence recommendations.

### Differentiator

> Instead of stopping at visibility metrics, the system matches each gap with existing Typewise evidence and recommends a specific experiment.

### Experiment

> The strongest initial opportunity was [actual result], so I built and published [actual asset] and distributed it through [actual channel].

### Close

> This is deliberately a small MVP. The next step would be rerunning the audit over time and doubling down only on experiments that produce qualified traffic or conversations.

---

## 25. README Structure

The README should contain:

1. One-sentence project summary
2. Business problem
3. Why this matters to Typewise
4. What the system does
5. Screenshot or GIF
6. Key findings
7. Architecture
8. Dataset methodology
9. Opportunity-scoring explanation
10. Live experiment
11. Limitations
12. How to run locally
13. Candidate disclosure

Avoid a long technology-first introduction.

---

## 26. Application Integration

When the project is ready, the Typewise application should begin with the artifact rather than your rÃƒÂ©sumÃƒÂ©.

Recommended structure:

```text
I built a small Typewise Findability Engine to understand where
customer-service buyers encounter Typewise, which competitors dominate,
and which sources influence those recommendations.

Demo: [link]
Repository: [link]
Live experiment: [link]

I analysed 20 high-intent buyer queries across Google and AI research
surfaces, matched the main visibility gaps against TypewiseÃ¢â‚¬â„¢s existing
evidence, and launched one experiment based on the highest-priority finding.
```

Then briefly explain your previous WorkflowOps project as supporting proof of your AI automation ability.

The Typewise-specific project should come first.

---

## 27. Risks and Mitigations

### Risk: Results vary between users and sessions

**Mitigation:** Timestamp observations and state that the data is a snapshot, not an absolute ranking.

### Risk: Manual data entry causes inconsistency

**Mitigation:** Use a strict observation schema and validation script.

### Risk: Project becomes an SEO dashboard

**Mitigation:** Prioritise buyer research across multiple discovery surfaces and connect findings to live experiments.

### Risk: Too much time is spent on the UI

**Mitigation:** Use Streamlit defaults and build only four dashboard sections.

### Risk: No meaningful engagement occurs before application

**Mitigation:** Report the launch honestly. The act of shipping and measuring remains valid evidence.

### Risk: The public asset appears to impersonate Typewise

**Mitigation:** Display the independent candidate-project disclosure prominently.

---

## 28. Non-Goals

This project will not:

* guarantee search ranking improvements;
* claim to measure every buyer journey;
* provide production-grade brand monitoring;
* scrape platforms at scale;
* replace TypewiseÃ¢â‚¬â„¢s analytics stack;
* execute automated mass outreach;
* generate hundreds of AI-written articles;
* become a general-purpose growth SaaS;
* attempt to prove revenue attribution within the MVP.

---

## 29. Final Deliverables

The completed submission must include exactly these primary artifacts:

1. **Public GitHub repository**
2. **Deployed Streamlit dashboard**
3. **Visibility report**
4. **Opportunity backlog**
5. **One public growth experiment**
6. **One documented distribution action**
7. **Two-to-three-minute demo video**

Anything beyond these deliverables is optional and should only be added if the MVP is already polished.

---

## 30. Final Product Principle

The project should not attempt to impress Typewise through complexity.

It should impress through:

* understanding the exact business problem;
* choosing a narrow, useful system;
* collecting real evidence;
* converting findings into action;
* shipping before being asked;
* communicating limitations honestly.

The final standard is:

> One real dataset, one useful system, one clear finding, and one launched experiment.
