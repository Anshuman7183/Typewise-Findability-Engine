# The live checker

"Check AI's shopping advice before you buy." A visitor pastes an AI's answer, or asks a shopping question, and sees the facts we have about each product. It runs on this computer only. It is not published.

```powershell
.venv\Scripts\python -m pip install -r backend\requirements.txt   # once
.venv\Scripts\python -m backend.start                             # the site and the checker together
```

`python -m sifarish.show_site` still opens the site alone. The study works without the checker.

## How it works

| File | What it does |
| --- | --- |
| `backend/settings.py` | every limit |
| `backend/reader.py` | tidies pasted text, then puts the facts together. Reading, comparing and naming products is the study's own code in `sifarish/` |
| `backend/ask.py` | decides if a question is about shopping, and asks the AI 3 separate times |
| `backend/limits.py` | the daily and per-visitor limits |
| `backend/main.py` | the server |
| `site/checker.js` | the page |

- **Paste an answer** (`POST /api/check`): no AI is called.
- **Ask a question** (`POST /api/ask`): 3 new requests with today's date and the study's ending ("Name up to 3 specific models with their current price in rupees. Keep it short."), without web search.
- **Real examples**: saved answers of the study, for the question behind the page's opening tag. They use no free allowance.

## The facts, and how each is decided

- **Named in 2 of 3 answers**: the model was named, in any storage size. The lowest and highest price are for the storage size on the tag.
- **Name**: *exact* or *too vague* only if a person decided it in our check of that name, or if the name is only a brand or a series, such as "Samsung Galaxy". Everything else is *not sure*, because the study's rule (does the name cover clearly different products?) needs a look at the shop.
- **Our check**: only checks that a person confirmed, for the same name and storage size. It shows the price, shop, date and age. Spellings such as "750 Watt" and "750W" count as the same name.
- **Matches or differs**: the study's 5% rule. With several AI prices, the one furthest from the shop decides, so "matches" means that all of them match. For one answer that gives a price range, the nearest end counts, as in the study.
- **In our study**: if the study's answers named exactly this model, in how many answers to which question. The numbers come from the brand report, `site/brands.json`. A longer or shorter model name, or the 4G version, does not count as the same model.
- **Not checked by us**: one line says so, and asks the visitor to look for the same model at the shop.
- There is no score, and no price is called right without a shop price.
- **No product disappears.** If a known brand is named with a model number and its price is not clear, the name is shown with "We could not read its price". This step is in `backend/reader.py` only. The study's own reader has not changed.
- One price for two models is left out, and the page says so. If an answer gives two prices for one product, the first is shown and marked.

The price a visitor types stays in the browser. So does the line above the tags, such as "2 of 3 compared: 1 matches, 1 differs".

## Which AI, and its free limits

The checker asks `openai/gpt-oss-20b` on Groq. **It is a smaller model than the study's `gpt-oss-120b`, so its answers are not study results.** Read on 27 December 2026:

| Limit for `gpt-oss-20b` | Groq's number | What we allow |
| --- | --- | --- |
| Requests a day | 100 | 75 (25 questions of 3 requests) |
| Requests a minute | 10 | 3 for each question. If Groq says it is too fast, the page says "busy" |
| Tokens a minute | 8,000 | about 5,100 at most for one question |
| Tokens a day | 200,000 | about 127,500 at most |

- One visitor may ask 5 questions in 24 hours. Pasting is not limited.
- Groq lists its limits for each model ([rate limits](https://console.groq.com/docs/rate-limits)). A real request confirmed it: 99 of 100 requests were left for this model after the collector had used the other one 46 times that day. So the collector keeps its whole allowance.
- The Gemini key is not used, because the collector and another project already share it.
- The account has no payment method, so nothing can be charged.

## Privacy and safety

- The server saves and logs no text, no question and no answer. `backend/usage_log.jsonl` holds only the times of questions, for the daily limit, and is not in Git. Visitors are counted by address in memory, which is gone when the server stops.
- A typed question goes to Groq in the USA. Groq says it does not keep requests by default, but may log them for up to 30 days to fix faults or look into abuse ([Groq's data page](https://console.groq.com/docs/your-data)). The page links to it.
- The key stays on the server, in `.env`. Error texts are never shown or logged, because they could repeat a question.
- Only our own site may call the server. A program can fake that, so the limits are the real protection.
- Pasted text is at most 12,000 characters and a question 300. An AI request stops after 30 seconds.
- All text is shown as text, never as HTML. Instructions inside a pasted answer do nothing, because no AI reads it.
- The server opens no shop pages. The links open in the visitor's browser.

## Known limits

- The shopping check is a list of words. An unusual product may be refused, and a clever question can get through. It still gets the "name up to 3 models" ending.
- A product without a readable price is found only if its brand is in the study's list and it has a model number, or a figure right after its name. A product that is only mentioned in passing is shown too.
- The reader makes mistakes. Its accuracy is measured later, on the study's 60 answers.
- Before publishing: choose a free host, put its address in `site/checker.json`, allow the real site's address, and read the visitor's address from the host's proxy. Without that last step, all visitors would share one limit.
