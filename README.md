# Sifarish

Sifarish checks AI's shopping advice for Indian buyers.

[**Open the website**](https://anshuman7183.github.io/sifarish/) · [**Open the Typewise dashboard (first study)**](https://typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app/) · [**What we found**](#what-we-found) · [**How we checked**](docs/METHOD.md)

[![Tests](https://github.com/Anshuman7183/sifarish/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Anshuman7183/sifarish/actions/workflows/tests.yml) [![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

[![The website: "We checked 104 AI recommendations. 15 were usable." A price tag shows the AI's price, ₹13,000 to ₹15,000, and the shop's price, ₹9,999.](docs/images/website.png)](https://anshuman7183.github.io/sifarish/)

## What it is

We ask AI what to buy, the way an Indian shopper would, and compare its answer with a real shop page: is the product real, and is the price right? We also test if web search or Hinglish changes the advice. "Sifarish" is Hindi for recommendation, and people also use it for getting picked through influence instead of merit.

## What we found

We checked 106 recommendations: one in English and one in Hinglish for each AI and question. **Usable** means sold in India now, at a price within 5% of the shop we checked.

**15 of 104 recommendations were usable.** 2 more could not be checked and are not counted.

| AI | Usable |
| --- | ---: |
| Gemini without search | 6 of 40 |
| GPT-OSS without search | 3 of 38 |
| GPT-OSS with search (13 of the 20 questions) | 6 of 26 |

1. **Search fixed the products that do not exist.** We asked the same model the same 13 questions. Without search, 16 of 25 products could not be found anywhere. With search, it was 0 of 26. This is a clear difference (Fisher's exact test, p below 0.001).
2. **Most prices were still not right for a shopper.** On those 13 questions, 1 of 25 recommendations was usable without search and 6 of 26 with it. This is not a clear difference (p about 0.10).
3. **Hinglish made no clear difference.** In English 8 of 52 were usable, in Hinglish 7 of 52.

This is a small sample. The AIs were asked from 26 to 29 December 2026. Each product was checked at one shop, on 27 or 29 December.

## What you can do on the site

- [Check an AI's answer](https://anshuman7183.github.io/sifarish/#check): paste it and see the facts.
- [Ask a question](https://anshuman7183.github.io/sifarish/#check): an AI answers three times, and you see if it agrees with itself.
- [Play the price game](https://anshuman7183.github.io/sifarish/#game): would you trust this price?
- [See every checked price](https://anshuman7183.github.io/sifarish/#wall): by result, search, language or AI.
- [Open a brand report](https://anshuman7183.github.io/sifarish/#brands): how often the AIs named a brand, and what the shops showed. It is not a ranking.
- [Read every raw answer](https://anshuman7183.github.io/sifarish/#answers), in English and Hinglish.

The first two use the [live checker](docs/CHECKER.md), a free server that can need a minute to wake up.

## How it works

```mermaid
flowchart LR
    A["20<br>questions"] --> B["AI answers,<br>all saved"]
    B --> C["Products<br>and prices"]
    C --> D["Shop page,<br>confirmed"]
    D --> E["Website"]
    %% An invisible box: GitHub's own buttons cover the right end of a diagram.
    E ~~~ F[" "]
    style F opacity:0
```

1. Gemini and GPT-OSS, an open OpenAI model, answer [20 questions](data/questions.csv) without web search. GPT-OSS answers 13 of them again with search.
2. Every [raw answer](data/runs) is saved and never edited.
3. Code reads the products and prices. Claude Code, an AI assistant, read the few unclear answers.
4. Code picks what is checked, with fixed random numbers. Nobody chooses.
5. Claude Code found the shop pages. A person typed many of the prices from the page, and confirmed or corrected every result.
6. 94 of the 106 checks were blind: neither had seen the AI's price. The other 12 are marked, and [the method](docs/METHOD.md#checking-the-claims-stage-2) says why.

## Built with

| What | For what |
| --- | --- |
| Python | collecting, reading and checking the answers |
| Gemini and Groq APIs | the AI answers, only on free plans |
| HTML, CSS and JavaScript | the website, without a framework |
| FastAPI | the live checker's server |
| pytest | 408 tests for Sifarish and 308 for Typewise, all passing on 29 December 2026 |
| GitHub Actions and Pages | running the tests, hosting the website |
| Render | hosting the live checker |

## Run it yourself

You need Python 3.12. In Windows PowerShell, this opens the website and the live checker on your computer:

```powershell
git clone https://github.com/Anshuman7183/sifarish.git
cd sifarish
python -m venv .venv
.venv\Scripts\python -m pip install -r backend\requirements.txt
.venv\Scripts\python -m backend.start
```

Pasting an answer needs no key. To ask a question, copy `.env.example` to `.env` and add a free Groq key.

<details>
<summary>All commands of the study</summary>

They need free Gemini and Groq keys in `.env`. At a free limit the collector saves its progress and stops.

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m sifarish.collect --run 2026-W52-main --dry-run   # show the plan, call nothing
python -m sifarish.collect --run 2026-W52-main             # ask everything that is missing
python -m sifarish.validate                                # check the saved answers
python -m sifarish.extract --run 2026-W52-main             # read the products and prices
python -m sifarish.check --run 2026-W52-main --list        # products to look up, for Claude Code
python -m sifarish.confirm --run 2026-W52-main             # confirm what Claude Code found
python -m sifarish.add_app_answer --run 2026-W52-main      # optional: copy app answers, then repeat
python -m sifarish.sources --run 2026-W52-main             # did the search text say it?
python -m sifarish.build_site --run 2026-W52-main          # make the website's two data files
python -m pytest                                           # tests; no internet or keys needed
```

</details>

## Where things are

| Folder | What is in it |
| --- | --- |
| [`data/`](data) | questions, raw answers and checks |
| [`sifarish/`](sifarish) | the study's code |
| [`site/`](site) | the website |
| [`backend/`](backend) | the live checker's server |
| [`docs/`](docs) | [method](docs/METHOD.md), [checker](docs/CHECKER.md), [plan](docs/PLAN.md), [launch](docs/LAUNCH.md) |
| [`tests/`](tests) | the tests |
| [`case-studies/typewise/`](case-studies/typewise) | the first study |

## Limits

- API answers can differ from what you see in the apps.
- A few models, 20 questions and one run are a small sample.
- A price check is true for one page on one day. Another shop can have another price.
- We have not measured yet how well our code reads the answers. A person will read 60 of them.

## Next

The fix test gives the same AI strict rules, and our own code checks each recommendation. The real run has not started, but [the plan](docs/METHOD.md#the-fix-test) is public.

## Earlier studies

- SparkToro and Gumshoe found that AI tools rarely give the same list of brands twice ([Search Engine Land's report](https://searchengineland.com/ai-recommendation-lists-rarely-repeat-study-468076)).
- FTA Global found that recommended brands change with the buyer's city and language ([MediaNews4u's report](https://www.medianews4u.com/nearly-3-of-top-5-ai-recommended-brands-change-across-markets-fta-global/)).

## Case study 1: Typewise

[**Open the dashboard**](https://typewise-findability-engine-x5ktxxemynmcpa5ds4tg6l.streamlit.app/) or [read the study](case-studies/typewise/README.md). If the free dashboard is asleep, press the wake-up button on its page.

This project started in July 2026 with 20 buyer questions about customer support software on 6 platforms. 12 of 120 answers mentioned Typewise. This is an independent project, not an official Typewise product or study.

## Author

[Anshuman Nayak](https://anshuman7183.github.io)
