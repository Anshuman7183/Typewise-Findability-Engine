# Sifarish

Every week Sifarish asks several AI models the same everyday Indian shopping questions and saves every raw answer in public. It asks one thing: when AI tells Indian shoppers what to buy, does the advice deserve trust?

"Sifarish" is Hindi for recommendation. People also use it for getting picked through influence instead of merit.

**Status: first data collection in progress.** There are no results yet.

## What it will show

1. Which brands get recommended most.
2. Whether a model gives the same answer when asked the same question again.
3. Whether different models agree with each other.
4. Whether the claims are true, for example whether a product costs what the AI said.

It is for ordinary shoppers, not for brands. The stages are in [docs/PLAN.md](docs/PLAN.md).

## How it works

1. 30 fixed questions in [data/questions.csv](data/questions.csv): gadgets, kitchen, home, personal care, fashion and travel, groceries.
2. Three models, asked without web search: Gemini, an open OpenAI model on Groq, and a Mistral model on Cloudflare.
3. Each question is asked 3 times per model, so 270 answers a week.
4. Every raw answer is saved in `data/runs/` and never edited.
5. A checker looks for duplicates, missing fields and missing answers.

Details are in [docs/METHOD.md](docs/METHOD.md).

## How to run it

You need Python 3.12 and free API keys. These commands are for Windows PowerShell.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env    # then paste your keys into .env
python -m sifarish.collect --dry-run   # show the plan, call nothing
python -m sifarish.collect --limit 2   # trial with 2 questions
python -m sifarish.collect             # ask everything that is still missing
python -m sifarish.validate            # check the saved answers
python -m pytest                       # tests; no internet or keys needed
```

If a free limit is reached, the collector saves its progress and stops. Run the same command later. To finish an earlier week, add `--run` with its label, for example `--run 2026-W52`.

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

- The answers come from APIs without live search. They can differ from what you see in the ChatGPT, Gemini or Perplexity apps.
- Models may give out-of-date prices and products.
- Three models and three repeats are a small sample.
- One week is one snapshot.
- Nothing has been checked for truth yet.

## Author

Anshuman Anand Nayak
