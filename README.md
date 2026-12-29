# Sifarish

**The website: https://anshuman7183.github.io/sifarish/**

Sifarish asks AI what to buy, the way an Indian shopper would, and saves every raw answer in public. Then it checks: is the product real, and is the price right? Does web search fix it? Does asking in Hinglish change the advice?

"Sifarish" is Hindi for recommendation. People also use it for getting picked through influence instead of merit.

**Status:** all 20 questions are asked and checked, and the website is published.

## What we found

We checked 106 recommendations: one English and one Hinglish recommendation for each AI and question. **Usable** means sold in India now, at a price within 5% of the shop we checked.

- **15 of 104 recommendations were usable.** 2 more could not be checked and are not counted.

| AI | Usable |
| --- | ---: |
| Gemini without search | 6 of 40 |
| GPT-OSS without search | 3 of 38 |
| GPT-OSS with search (13 of the 20 questions) | 6 of 26 |

- **Search fixed the products that do not exist.** We asked the same model the same 13 questions. Without search, 16 of 25 products could not be found anywhere. With search, it was 0 of 26. That difference is clear (Fisher's exact test, p below 0.001).
- **Most prices were still not right for a shopper.** On those 13 questions, 1 of 25 recommendations was usable without search and 6 of 26 with it. That is not a clear difference with this many answers (p about 0.10).
- **Hinglish made no clear difference.** In English 8 of 52 were usable, in Hinglish 7 of 52.

This is a small sample, checked at one shop per product on 27 and 29 December 2026.

## How it works

1. 20 shopping questions, each in English and Hinglish: [data/questions.csv](data/questions.csv).
2. Gemini and an open OpenAI model answer without web search. The same open model answers 13 of the questions again with search. Answers from the ChatGPT and Gemini apps can be added by hand, but none are in the results.
3. Every raw answer is saved in `data/runs/` and never edited.
4. Claude Code, an AI assistant, found the shop pages. Many prices were typed by a person who read them on the page, and the person confirmed or corrected every result. 94 of the 106 checks were blind: neither had seen the AI's price. The other 12 are marked, and [the method](docs/METHOD.md#checking-the-claims-stage-2) says why.
5. Claude Code also read the few answers that the code could not read clearly.

There is also a **live checker**: paste an AI's answer, or ask a shopping question, and see the facts for each product. On the website it runs on Render's free plan, which can need a minute to wake up. You can also run it on your own computer: [docs/CHECKER.md](docs/CHECKER.md).

The **brand report** counts, for each question, in how many answers the AIs named each brand, and shows what we found when we checked its products. It is not a ranking of brands. The rules: [docs/METHOD.md](docs/METHOD.md#the-brand-report).

Method and limits: [docs/METHOD.md](docs/METHOD.md). Stages: [docs/PLAN.md](docs/PLAN.md).

## Earlier work, and what we add

- **SparkToro and Gumshoe** (early 2026) found that AI tools rarely give the same list of brands twice ([Search Engine Land's report](https://searchengineland.com/ai-recommendation-lists-rarely-repeat-study-468076)).
- **FTA Global**, "The Context Report" (September 2026), found that recommended brands change with the buyer's city and language ([MediaNews4u's report](https://www.medianews4u.com/nearly-3-of-top-5-ai-recommended-brands-change-across-markets-fta-global/)).

These links are press coverage. So repeating lists is not our main subject. We ask whether the recommended product exists and whether the price is right, test the same model with web search on and off, compare English with Hinglish, and publish every raw answer.

## How to run it

You need Python 3.12 and free Gemini and Groq API keys. These commands are for Windows PowerShell.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env    # then paste your keys into .env
python -m sifarish.collect --run 2026-W52-main --dry-run   # show the plan, call nothing
python -m sifarish.collect --run 2026-W52-main             # ask everything that is missing
python -m sifarish.validate                                # check the saved answers
python -m sifarish.extract --run 2026-W52-main             # read the products and prices
python -m sifarish.check --run 2026-W52-main --list        # products to look up, for Claude Code
python -m sifarish.confirm --run 2026-W52-main             # confirm what Claude Code found
python -m sifarish.add_app_answer --run 2026-W52-main      # optional: copy app answers, then repeat
python -m sifarish.sources --run 2026-W52-main             # did the search text say it?
python -m sifarish.build_site --run 2026-W52-main          # make the website's two data files
python -m sifarish.show_site                               # open the website on this computer
pip install -r backend/requirements.txt                    # once, for the live checker
python -m backend.start                                    # the website and the live checker together
python -m pytest                                           # tests; no internet or keys needed
```

If a free limit is reached, the collector saves its progress and stops. Run the same command later.

## Case study 1: Typewise

The project started as the Typewise Findability Engine, a study done in July 2026 with the same method: fixed questions, saved raw answers and measurement by code. It asked 20 buyer questions about customer support software on 6 platforms (Google, ChatGPT, Gemini, Perplexity, Claude, Copilot).

| Scope | Answers that mention Typewise |
| --- | ---: |
| Primary (Google, ChatGPT, Gemini, Perplexity) | 12 of 80 (15%) |
| Extended (Claude, Copilot) | 0 of 40 (0%) |
| All six platforms | 12 of 120 (10%) |

It ranks 16 opportunities and has 308 passing tests. These numbers describe the captured answers only; they are not market shares or predictions.

- [Read the study](case-studies/typewise/README.md)
- [Open the live dashboard](https://typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app/)

This is an independent research project. It is not an official Typewise product or study.

## Limits of the method

- API answers can differ from what you see in the apps.
- A few models, 20 questions and one run are a small sample.
- A price check is true for one page on one day.
- We compared with one shop per product. Another shop can have another price.
- We have not measured yet how well our code reads the answers. For that, a person will read 60 of them.

## Author

Anshuman Anand Nayak
