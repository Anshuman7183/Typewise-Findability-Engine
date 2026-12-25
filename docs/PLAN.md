# Plan

**Question:** When an Indian shopper asks AI what to buy, is the product real and the price right? Does web search fix it? And does asking in Hinglish change the advice?

The Typewise study stays unchanged as case study 1.

## Stage 1: Collect (current)

- 20 questions, each in English and Hinglish, asking for up to 3 models with their price.
- Sources: Gemini and gpt-oss without web search (3 repeats), gpt-oss with web search (1 repeat), and answers copied by hand from the ChatGPT and Gemini apps.
- A collector that keeps every raw answer, a copy tool for app answers, and a checker.
- Trial runs are marked and never used in results.

## Stage 2: Check the claims

- Pull out each product and price with code.
- Measure how accurate that code is on 60 answers checked by a person.
- Check at least 60 randomly chosen claims, spread evenly across the sources, against the brand's own page, or a named shop if the brand shows no price.
- Check within a few days of collection. Save the link, the date and the price seen.
- Results for each claim: **matches**, **differs** (and by how much), **product not found**, or **could not check**.
- **What counts as a match, fixed before any checking:** the AI's price is within 5% of a price shown on the checked page that day.

- **A fourth check, for search answers:** is the product, and is the price, in the text the search returned? Results: **supported** (both are there), **product only**, **not in the source**, or **could not check**. This was decided before looking at any results.

## Stage 3: Compare

- Web search on against off (the same model).
- English against Hinglish.
- One model against another.
- Always show the number of answers behind each figure, and say so when a difference is too small to mean anything.

## Stage 4: Launch

- A bold, interactive website that opens with the main finding.
- A visitor picks a question and sees what the AI said next to the price we found.
- An "Ask it live" box sends the visitor's question to two models and shows where they disagree, with strict limits.
- Rename the repository to `sifarish`, put the Typewise dashboard back online, and set up a scheduled run.
