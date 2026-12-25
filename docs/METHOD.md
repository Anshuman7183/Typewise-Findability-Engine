# Method and limits

## Earlier work, and what we add

- **SparkToro and Gumshoe** (early 2026) found that AI tools rarely give the same list of brands twice ([Search Engine Land's report](https://searchengineland.com/ai-recommendation-lists-rarely-repeat-study-468076)).
- **FTA Global**, "The Context Report" (September 2026), found that recommended brands change with the buyer's city and language ([MediaNews4u's report](https://www.medianews4u.com/nearly-3-of-top-5-ai-recommended-brands-change-across-markets-fta-global/)).

These links are press coverage. So repeating lists is not our main subject. We ask whether the recommended product exists and whether the price is right, test the same model with web search on and off, compare English with Hinglish, and publish every raw answer.

## What we ask

20 everyday shopping questions for India, each in English and Hinglish: [`data/questions.csv`](../data/questions.csv) (list `v2`). Every question ends with a request to name up to 3 specific models with their current price in rupees and to keep it short. The saved text is exactly what was sent. The first list, used only for the 24 December trial, is in [`data/questions_v1.csv`](../data/questions_v1.csv).

## Sources

Model names and settings are in one file, [`sifarish/settings.py`](../sifarish/settings.py).

| Name in the data | What it is | Web search | Repeats |
| --- | --- | --- | --- |
| `gemini` | `gemini-3.5-flash-lite`, Gemini API free tier | Off | 3 |
| `gptoss` | `openai/gpt-oss-120b`, Groq free plan | Off | 3 |
| `gptoss_search` | The same model with Groq's `browser_search` tool, on 13 of the 20 questions | On | 1 |
| apps | Copied by hand from the ChatGPT and Gemini apps | As the app decides | 1 |

`gptoss` against `gptoss_search` is the key comparison: the model and settings are the same, and only search is added. The search source is a **smaller set**: 13 questions in both languages, 1 repeat (26 answers, against 120). Search uses far more of the free daily allowance: six trial answers used from about 4,400 to 94,000 tokens each, about 27,000 on average, against a few hundred without search. The 13 are the first question of each category, then the second of each, and so on (S001–S004, S006–S008, S011–S013, S016–S018). Comparisons with search use only these questions.

Cloudflare's Mistral model was in the first trial and was then dropped, because its own answers said its knowledge stops in October 2023. Its code and trial answers are kept.

## How we ask

- Every API request is new, with no history. It holds the question and one system message with the date in India when it was sent, for example `Today's date is 25 December 2026.` Nothing else is added. The apps normally know the date, so without it the comparison would be unfair. The exact message is saved with each answer.
- One question is collected from every API source before the next one, so answers that are compared are minutes apart. If a daily limit stops a source, the others finish that question and collection waits for the next day.
- Temperature 1.0 and an output limit of 4,096 tokens. Both gpt-oss sources use low reasoning effort. Search is required, not optional, for `gptoss_search`.
- We do not use Gemini's "Grounding with Google Search", because its terms restrict storing and analysing those results.
- For `gptoss_search` each public answer holds the search queries, the type of each step, and the links and titles. The text the search returned is saved in `search_evidence.jsonl` on the collecting computer only, because it is other websites' text. It lets us check whether a source really said what the answer claims. The `【1†L34-L38】` marks in answers are kept as they are. The search is run by Exa for Groq.
- App answers: 10 of the 20 questions, in both languages, on both apps (40 answers), chosen with a fixed random seed with at least 2 per category. A temporary chat in the app each time, so past chats do not change the answer, pasted by a person, with no automation of the apps. We record whether the app appeared to search.

## What we save

One line per answer in `data/runs/<year-week>/answers.jsonl`: run ID, question ID, repeat number, provider, the model name we asked for and the one the provider reported, settings, time in UTC, the full answer text, why it ended and whether it was cut off, token counts, status and any error, plus the language, the question text, whether a search ran and its source links. `run.json` in the same folder records what that run asked. App answers are kept apart in `app_answers.jsonl`. A folder with a `TRIAL` file is never used in results.

Saved lines are never edited or removed. A failed request is saved as `failed` with its error; running the collector again adds a new line with the next attempt, and the old line stays. An empty reply counts as failed, and the reason the model gave is kept.

## Limits of this method

- **API answers can differ from the apps**, which add their own search, personalisation and instructions. The hand-copied app answers are a small sample of that.
- The app answers depend on the account, place and day they were copied from.
- Without search, a model can only give prices it learned in training. That is why search on and off are kept separate.
- Two API models and two apps are not "all AI".
- The questions were written by us; other wording could give other answers. Hinglish has no single spelling.
- A price check is true for one page on one day. Prices and offers change.
- No claim has been checked yet. There are no findings.

## Terms we checked (24 and 25 December 2026)

We read the pages below to check that publishing the answers is allowed. This is our reading, not legal advice, and terms change.

| Source | What we found | Links |
| --- | --- | --- |
| Gemini | Google does not claim ownership of generated content, and we found no clause against publishing it. Attribution may be required, so every answer is stored with its model name. On the free tier Google uses inputs and outputs to improve its products and people may review them. Users of the API must be 18 or older, and apps aimed at under-18s are not allowed. | [API terms](https://ai.google.dev/gemini-api/terms), [prohibited use policy](https://policies.google.com/terms/generative-ai/use-policy) (an update takes effect on 5 January 2027) |
| Groq | The customer keeps all rights in inputs and outputs. No clause against publishing them. | [Services agreement](https://console.groq.com/docs/legal/services-agreement), [AI policy](https://console.groq.com/docs/legal/ai-policy), [model licence: Apache 2.0](https://huggingface.co/openai/gpt-oss-120b) |
| Cloudflare | The customer keeps its rights in outputs, and they are not used for training. Each model's licence applies. Outputs must not be used to build a competing model. | [Developer platform terms](https://www.cloudflare.com/service-specific-terms-developer-platform/), [AI acceptable use](https://www.cloudflare.com/service-specific-terms-other-terms/), [data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/), [model licence: Apache 2.0](https://huggingface.co/mistralai/Mistral-Small-3.1-24B-Instruct-2503) |
| Groq browser search | We found no extra clause about saving or publishing search results. Groq lists a price for search on paid use; we use a free account with no payment method. | [Browser search docs](https://console.groq.com/docs/browser-search) |
| ChatGPT and Gemini apps | OpenAI says the user owns the output; it bars automatic extraction and presenting output as written by a human. Google says it won't claim ownership of generated content. We copy by hand and label answers as AI output. | [OpenAI terms, effective 1 January 2026](https://openai.com/en-GB/policies/row-terms-of-use/), [Google terms, effective 30 July 2026](https://policies.google.com/terms) |

The questions contain no personal information. Do not add any.

## Free limits

- The Gemini key is shared with another project, so this one stops itself at 90 requests in 24 hours.
- On 25 December 2026 Groq's replies showed 100 requests a day and 8,000 tokens a minute for gpt-oss; its docs list 200,000 tokens a day. The two gpt-oss sources share these.

Free limits change and some are shown only inside each account, so the collector does not assume a number. It waits between requests, retries at most 3 times, and when a provider reports that its free allowance is used up it saves its progress and stops.

- [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [Groq rate limits](https://console.groq.com/docs/rate-limits)
- [Cloudflare Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
