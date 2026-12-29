# Plan

**Question:** When an Indian shopper asks AI what to buy, is the product real and the price right? Does web search fix it? And does asking in Hinglish change the advice?

The Typewise study stays unchanged as case study 1.

## Order of work from 27 December 2026

Steps A, B, C and E are done. The fix test (step D) is next. The website is at https://anshuman7183.github.io/sifarish/. The owner decides when something is merged or published.

| Step | What | State |
| --- | --- | --- |
| A | **Live checker**: paste an AI's answer or ask a question, and see the facts for each product. [How it works](CHECKER.md) | Done: built on 27 December 2026, online since 29 December 2026 on Render's free plan, which can need a minute to wake up |
| B | **Brand report**: for each question, how many answers named each brand, and what our checks found. [Counting rules](METHOD.md#the-brand-report) | Done: built on 27 December 2026, with all 20 questions since 29 December 2026. It updates with each `build_site` |
| C | **All 20 questions** collected and checked (stages 1 to 3 below) | Done on 29 December 2026: all 20 are collected and checked. [What we found](../README.md#what-we-found) |
| D | **Fix test**: strict rules for the AI, and our own code check. [The plan](METHOD.md#the-fix-test) | **Next.** Built, and tried on one practice question. The real run has not started. Its result is added to the site as an update |
| E | **Launch** (stage 4 below), before the fix test has a result | Done on 29 December 2026: the website, the live checker and the Typewise dashboard are online. [The steps](LAUNCH.md) |

## Stage 1: Collect (done)

- 20 questions, each in English and Hinglish, asking for up to 3 models with their price.
- Sources: Gemini and gpt-oss without web search (3 repeats), gpt-oss with web search (1 repeat). Answers copied by hand from the ChatGPT and Gemini apps are optional, and none were added.
- A collector that keeps every raw answer, a copy tool for app answers, and a checker.
- Trial runs are marked and never used in results.

## Stage 2: Check the claims (done, except the 60 answers)

Rules in full: `docs/METHOD.md`. They were written on trial answers, before any main-run claim was checked.

- Code pulls out each product and price; what it cannot read clearly is read by Claude Code, an AI assistant.
- Its accuracy is measured on 60 answers read by a person. This is still to do.
- Code picks one English and one Hinglish claim per source per question. Claude Code, an AI assistant, found the shop pages. Many prices were typed by a person who read them on the page, and the person confirmed or corrected every result. 94 of the 106 checks were blind. The other 12 are marked. App answers are optional, added later, and not blind.
- Price result: **matches** (within 5%), **differs** (and by how much) or **no current price**. Product status is recorded separately.
- Main result: **usable** claims (sold in India now, price within 5%) out of claims checked, per source.
- Source check for search answers: **supported**, **product only**, **not in the source** (confirmed by hand) or **could not check**.

## Stage 3: Compare

- Web search on against off (the same model).
- English against Hinglish.
- One model against another.
- Always show the number of answers behind each figure, and say so when a difference is too small to mean anything.

## Stage 4: Launch (done on 29 December 2026)

The website in `site/` shows the real data. It is published at https://anshuman7183.github.io/sifarish/. How it was launched, and how to update or undo it: [LAUNCH.md](LAUNCH.md).

- A bold, interactive website that opens with the main finding.
- A visitor picks a question and sees what the AI said next to the price we found.
- The live checker (step A) replaces the earlier idea of an "Ask it live" box with two models. On the published site it runs on Render's free plan.
- The repository is renamed to `sifarish`, and the Typewise dashboard is back online.
- A scheduled run was planned too. It is not set up.
