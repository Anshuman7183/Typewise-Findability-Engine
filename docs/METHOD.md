# Method and limits

## What we ask

30 fixed everyday shopping questions for India, in six categories: [`data/questions.csv`](../data/questions.csv). The wording does not change within a list version. A new wording means a new `list_version`.

## Which models

Model names and settings are in one file, [`sifarish/settings.py`](../sifarish/settings.py).

| Source | Model | Cost |
| --- | --- | --- |
| Google Gemini API | `gemini-3.8-flash` | Free tier |
| Groq API | `openai/gpt-oss-120b` | Free plan |
| Cloudflare Workers AI | `@cf/mistralai/mistral-small-3.1-24b-instruct` | Free daily allocation |

The plan was to use Mistral's own API as the third source. On 24 December 2026 its [usage limits page](https://docs.mistral.ai/admin/billing-usage/usage-limits) said that Free mode includes no API usage, so we use a Mistral model hosted by Cloudflare instead.

## How we ask

- Each question is asked 3 times per model: 90 answers per model, 270 per week.
- Every request is new. It holds the question only, with no system prompt and no history.
- No web search. We do not use Gemini's "Grounding with Google Search", because its terms restrict storing and analysing those results.
- Temperature is 1.0 and the output limit is 4,096 tokens for every model. Every other setting is the provider's default.
- Questions are asked in rounds: all questions once, then all again.

## What we save

One line per answer in `data/runs/<year-week>/answers.jsonl`: run ID, question ID, repeat number, provider, the model name we asked for and the one the provider reported, settings, time in UTC, the full answer text, why it ended and whether it was cut off, token counts, status and any error. `run.json` in the same folder records what that week's run asked.

Saved lines are never edited or removed. A failed request is saved as `failed` with its error; running the collector again adds a new line with the next attempt, and the old line stays. An empty reply counts as failed, and the reason the model gave is kept.

## Limits of this method

- **These are API answers without live search.** They can differ from what people see in the ChatGPT, Gemini or Perplexity apps, which add search, personalisation and their own instructions.
- The answers reflect what each model learned before its training cut-off. Prices and products may be out of date.
- Three models are not "all AI". We report only the three named above.
- Three repeats are a small sample for judging consistency.
- A temperature of 1.0 is higher than the 0.15 default Cloudflare lists for the Mistral model. We use one value for all three so the comparison uses the same setting, but the same number does not mean the same behaviour in each model.
- One week is one snapshot. Providers can change or retire a model without notice.
- The questions are in English and were written by us. Other wording could give other answers.
- Nothing here has been checked for truth yet. That is Stage 4.

## Terms we checked (24 December 2026)

We read the pages below to check that publishing the answers is allowed. This is our reading, not legal advice, and terms change.

| Source | What we found | Links |
| --- | --- | --- |
| Gemini | Google does not claim ownership of generated content, and we found no clause against publishing it. Attribution may be required, so every answer is stored with its model name. On the free tier Google uses inputs and outputs to improve its products and people may review them. Users of the API must be 18 or older, and apps aimed at under-18s are not allowed. | [API terms](https://ai.google.dev/gemini-api/terms), [prohibited use policy](https://policies.google.com/terms/generative-ai/use-policy) (an update takes effect on 5 January 2027) |
| Groq | The customer keeps all rights in inputs and outputs. No clause against publishing them. | [Services agreement](https://console.groq.com/docs/legal/services-agreement), [AI policy](https://console.groq.com/docs/legal/ai-policy), [model licence: Apache 2.0](https://huggingface.co/openai/gpt-oss-120b) |
| Cloudflare | The customer keeps its rights in outputs, and they are not used for training. Each model's licence applies. Outputs must not be used to build a competing model. | [Developer platform terms](https://www.cloudflare.com/service-specific-terms-developer-platform/), [AI acceptable use](https://www.cloudflare.com/service-specific-terms-other-terms/), [data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/), [model licence: Apache 2.0](https://huggingface.co/mistralai/Mistral-Small-3.1-24B-Instruct-2503) |

The questions contain no personal information. Do not add any.

## Free limits

Free limits change and some are shown only inside each account, so the collector does not assume a number. It waits between requests, retries at most 3 times, and when a provider reports that its free allowance is used up it saves its progress and stops.

- [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [Groq rate limits](https://console.groq.com/docs/rate-limits)
- [Cloudflare Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
