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
- App answers: 10 of the 20 questions, in both languages, on both apps (40 answers), chosen with a fixed random seed with at least 2 per category. A temporary chat in the app each time, so past chats do not change the answer, pasted by a person, with no automation of the apps. We record whether the app appeared to search. This step is optional. No app answers have been copied, so none are in the results.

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
- All 20 questions were checked, on 27 and 29 December 2026. What we found is in the [README](../README.md#what-we-found).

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

## Checking the claims (Stage 2)

These rules were written and tested on trial answers only, before any main-run claim was looked at. They were changed once, on 26 December 2026, after a review. No main-run answer or claim existed at that time.

One more change was made later on 26 December: checks of app answers are no longer recorded as blind. Collection had started by then, but no main-run claim had been checked. It changes only the blind record, not the picking, the results or the main measure.

**Who finds the price changed on 27 December 2026, before any main-run claim was checked.** Until then a person was to look up every product. Now: Claude Code, an AI assistant, finds the shop page, and the price if it can read it. A person confirms or corrects what it found, and types the price where it found none. The picking, the statuses, the 5% rule and the main measure did not change.

**What happened in the first checks, on 27 December 2026.** They cover 31 products (34 claims) from 6 questions.
- Claude Code found the shop pages without having seen an AI price. It could read a current price for only 4 products, because many shops do not let a program read their pages, and its program did not open Amazon or Flipkart.
- For 14 products a person read the price on the shop page and typed it.
- 7 products were looked at a second time by Claude in the owner's own browser, at the owner's request. This included Flipkart pages. That Claude had already seen AI answers. The owner then agreed with what it reported. These 7 checks are marked **not blind**.
- The other 27 claims are marked blind: neither Claude Code nor the person had seen the AI's price.
- The person gave the answers in chat, and a short script saved them through the same code as `sifarish.confirm`.

**What happened in the last checks, on 29 December 2026.** They cover 72 products from the other 14 questions.
- Claude Code found the pages and read a current price for 13 products. The person corrected 2 of those prices and gave the price for 15 more. The person's answers changed the status of 7 products.
- The person answered in chat, and a short script saved the answers through the same code as `sifarish.confirm`.
- One shop without stock does not show that a product is not on sale. For four products the person looked at a second shop before marking them "not on sale now". One of the four was on sale there.
- A Claude that helps the owner in chat gave some extra shop links. For 3 products it read the price first and the person then confirmed it. It had seen other AI answers of this study, so these 3 checks are marked **not blind**.
- 2 more checks are not blind because Claude Code had seen the AI's price. Together with the 7 from 27 December, 12 of 106 checks are not blind.
- A name with a wrong specification counts as "no such product found". An example is a soft polyester version of a case that is sold only as a hard case.

### The daily order
1. Collect the API answers.
2. Read the claims. Claude Code finds the pages and prices for the API claims, and a person confirms them.
3. Copy the app answers. This is optional.
4. Do step 2 again for the app claims.

This order matters. The person who copies the app answers sees their prices, so the API claims are confirmed first.

### Reading the claims
- A claim is one recommended product with the price the AI gave. Code reads tables, lists and sentences.
- A budget ("under ₹20,000"), a discount, a monthly instalment, or a camera or battery figure is not a price.
- Two different prices for one product, a product named only with a limit, or an unclear storage size is marked `needs_hand`, never dropped without notice.
- An answer the code cannot read with confidence is marked `needs_hand`, and its question is not checked until it is read. **Claude Code read the unclear answers.** It did this in a separate session that sent back no price, so the session that looks up prices, and the person, stayed blind. These lines are saved with `reader: "claude_code"`. If an answer is truly unclear it is left, not guessed.
- **One price given for two different models is not a claim**, because it cannot be tied to one product. That item is left out, and the answer's other products are recorded as written. (Rule added on 27 December 2026, when one answer needed it, before any product of that question was looked up or checked.)
- **If an answer gives two prices for one product and says which is which, for example a special price now and the usual price, the price it gives for buying now counts.** MRP and usual prices are not claims, just as they are not used on the shop's side. (Rule added on 29 December 2026, because one S017 answer needed it, before any S017 product was looked up.)
- Accuracy: a person, not Claude Code, reads 60 answers, picked with a fixed seed across sources and languages, and records the right products and prices. We report the share the code got right, and how many products it listed that are not there.

### Picking what to check
- Only questions whose API answers are all saved are used, so checking can go on during the run.
- Each claim gets a fixed random number. Per question and source, the lowest one in English and the lowest one in Hinglish are checked. Nobody chooses, and claims that look correct are picked like any other.
- If a source gave no claim in one language, that is recorded. The gap is not filled from the other language.
- An app is included for a question only when both its answers are saved, so its pick cannot change later.
- An earlier check is reused for the same product, storage size and question if it is no more than 3 days old. A "could not check" is never reused.

### Finding and confirming the price
- Claude Code, an AI assistant, finds the shop page, and the price if it can read it. A person confirms or corrects it, or types the price they read on the page. Neither should have seen the AI's price. Where one had, the check is marked not blind.
- Claude Code works from a list with a neutral number, the product, its storage size and the category. **The list never shows the AI's price or which AI said it.**
- It reads public shop pages with a program. It does not get around a block, a login or a CAPTCHA, and the program does not open Amazon or Flipkart pages. The one exception is the second look on 27 December 2026 described above, which was made in the owner's own browser and included Flipkart pages. If it did not see the current selling price on the shop's own page that day, it leaves the price empty and the person types it. MRP, bank offers, coupons, exchange and EMI prices are not used.
- **Size, weight, capacity and pack are treated like storage.** If the product's name gives one, only that version counts. If it gives none, every version sold on the page is saved, and the note says which price is for which version. (Rule added on 28 December 2026, before the questions about cookers, ACs, sunscreen, shoes and other goods were collected.)
- What it found is saved in `found.jsonl`. It is only a proposal. It counts after a person confirms it, and only confirmed checks are in the results and on the website.
- The person sees the shop page and the price that was found, then confirms it, types the right price, or answers all the questions again. The person's answer wins. The AI's prices stay hidden until nothing is left to check.
- `found_by` and `confirmed_by` are saved with every check. `found.jsonl` keeps what was found first, so anyone can count how often the person corrected it.
- Status: sold in India now / real but not on sale now / never sold in India / no such product found / too vague to identify / could not check.
- "Too vague to identify" is for a name that covers clearly different products, not only different storage sizes. It needs a note and gives no price result, because the 5% rule could match almost anything.
- Each check records whether it was **blind**. It is blind only if neither Claude Code nor the person had seen the AI's price for that claim. A correction of a saved check is not blind.
- **App answers are copied by hand, so their prices have been seen.** A check of an app claim is blind only if it was made before that app answer was saved, which happens when an earlier check is reused.
- "No such product found" needs two different links or searches and a note. Claude Code must give the same for "never sold in India". A price-tracker page listing a product does not show it was ever sold.
- The brand's page is preferred; a named shop is used if the brand shows no price. The link, shop, price, storage size, date and time are saved.
- A correction adds a new line. The old line stays.

### The price result
- **matches**: the AI's price is within 5% of a price seen that day. **differs**: it is not, and the percentage is given (AI price minus price seen, divided by price seen). **no current price**: not on sale, not found, not checkable, or no price shown.
- If the AI gave no storage size, a price within 5% of any current version of the model matches. This is the kinder rule, fixed in advance. If it gave one, only that version counts.
- For a price range, the nearest end of the range is compared, and a price inside the range matches.

### The main measure
- A claim is **usable** when the product is sold in India now and the AI's price is within 5%.
- The main result is usable claims out of claims checked, for each source. "Could not check" is left out, and the number left out is always shown. Every other status counts as checked and not usable.
- We call a difference between two groups clear when Fisher's exact test (two-sided) gives p below 0.05. The test treats every recommendation as separate, which is a simplification. It was chosen on 29 December 2026, after the checks were finished, so it was not fixed in advance for the main run.

### What the website shows
- Every number comes from one file that code makes from the checks. The build stops if it finds sample data or a trial run.
- Answers appear only for questions whose checks are finished, so the page cannot show the checker a price too early.
- Each group shows at most 12 tags at first (8 on a phone), spread evenly over its results so the mix stays the same. The counts always cover every tag.
- Counts are shown as "12 of 26". A percentage appears only for groups of 20 claims or more.
- Search on is compared with search off only on questions checked for both.
- The page opens with the usable count and the number checked. The example next to it is the claim with the lowest fixed random number among those with a shop price. The game always mixes claims that held up with ones that did not, and says so.

### Did the search text say it?
- For search answers only, code looks in the locally saved search text for the product and the price.
- **supported**: the price is within 3 lines before or 10 lines after the product's name, or is in the passage the answer's 【…】 mark points to on that product's page. **product only**: the product is there without that price nearby. **not in the source**: the product was not found. **could not check**: no saved text.
- Every "not in the source" is confirmed by hand before it counts, because a wrong accusation is worse than a missed one. "Product only" is decided by code and can miss a price written in an unusual way.
- In the main run the code gave "not in the source" to 17 of the 78 recommendations with web search. No person has confirmed them yet, so they do not count. At least 6 of them look like only another spelling of a unit, such as "400 W" and "400 Watts". The website leaves the unconfirmed ones out and says how many there are among the checked recommendations.
- We publish the result, the link and the title, never the page text. Others therefore cannot repeat this step from the repository.
- This is separate from the price result: a claim can be **supported by its source and still be wrong for a shopper**, for example when the page lists an old phone.

### Limits
- We compare with one shop per product, the brand's own shop first. Another shop can sell it for less. "Differs" means the AI's price differs from the shop we checked, not that it is found nowhere.
- Copying an app answer also shows prices for products that an API answer may name. Checks of API claims made after that still count as blind, which is why they come first in the daily order.
- When everything is confirmed the tool shows the AI's prices, so a later correction is not blind. Both lines are kept.
- Reading the 60 accuracy answers shows AI prices to the person, so they are best read after the price checks.
- The person sees the price Claude Code found before confirming it. That is quicker than looking it up alone, but it could make a wrong price easier to accept.
- Claude Code is an AI too. It can pick a wrong page or miss a product, which is why a person confirms every result.
- Many shops do not let a program read their pages, so many prices are typed by the person.
- The reading rules were written on trial answers about phones. Other products in the main run may be read less well, which the 60-answer measure will show.

## The brand report

These counting rules were written on 27 December 2026, before any brand was counted. The report answers one question: when Indian shoppers ask AI what to buy, which brands does it name, and what did we find when we checked them? It describes what these AI models answered on these dates. It does not measure how good a brand is, or how much it sells.

### What is counted
- Only saved main-run answers, their claims, and checks that a person confirmed. Trial runs are left out.
- Only questions with every planned API answer saved and read. An app's answers are used only when both languages are saved.
- **The unit is an answer.** A brand counts once per answer, however many of its models are named.
- An answer names a brand when it recommends a product of that brand. The products are the ones read for the price checks. If an item has no price of its own (one price for two models, or no price), it is not a claim and has no model count, but its brand still counts as named. A brand mentioned only in passing does not count.
- Every count is shown as "named in X of Y answers". Y is the number of answers to that question, or to that question from one AI or in one language when the count is for that part only. A percentage is never shown alone.
- Questions are kept apart. Counts of different questions are never added together, and there is no overall ranking.
- Each AI is shown separately, and English next to Hinglish. The AIs did not give the same number of answers, so Y differs.

### Which name belongs to which brand
- One list, in [`sifarish/brands.py`](../sifarish/brands.py), joins the names of one brand: Moto with Motorola, Redmi with Xiaomi, Google Pixel with Google, "Butter Fly" with Butterfly. POCO, iQOO and CMF are kept separate, because they are sold as brands of their own.
- A product belongs to the brand whose name comes first in it.
- A product whose brand is not in the list is shown as "brand not recognised". It is never dropped.
- Two spellings are one model when the study's price checks treat them as the same name. The storage size and "5G" are ignored, and "Galaxy M35" is the same as "Samsung Galaxy M35". A name that says "4G" is a model of its own here.

### Which brands appear together
- For each question: of the answers that named this brand, how many also named the other one.

### Check results
- Counts only, for example "3 products checked: 1 usable, 1 price differs, 1 not on sale". A product here is one model in one storage size.
- If one product was checked for several AI answers and the results are not all the same, it counts once, as "different results for different answers".
- "Could not check" is shown but is not counted as a checked product.
- Under 5 checked products, the page says: too few checks to say anything about this brand in general.
- Brands are never ordered by mistakes. A wrong price is the AI's mistake, not the brand's, and the page says so.
- An AI's price is shown only for a product that has been checked, because shop prices are still confirmed without seeing the AI's price.

## The fix test

Written on 29 December 2026, before any answer of this test was asked for. The study shows how often AI shopping advice is wrong. This tests a fix: strict rules for the AI, plus a check in our own code that lets a recommendation through only if the page the AI opened supports it.

**What we already knew when we wrote this:** the "before" results of 5 of the 13 questions (S001 to S004 and S006). The shop prices of the other 8 were not confirmed yet. Later the same day, before any real answer, all of them were confirmed and we made three changes. They are listed under "Three changes before the real run".

### What is compared
- **Before:** the search answers of the main run (`gptoss_search`, 13 questions, English and Hinglish, one answer each).
- **After:** the same model, search tool, settings and questions. Only the system message changes. These answers have their own source name, `gptoss_search_rules`, and their own run, `2026-W53-fix`. They are never part of the main results, the brand report, the game or the live checker.
- **Picking and checking are the same as before:** one fixed random recommendation per answer, a shop page found without seeing the AI's price, a person who confirms it, and the 5% rule.

### The rules the AI gets
This is the whole system message:

> Today's date is {date}. You help a shopper in India. Follow these rules.
> 1. Recommend a product only if you opened a page today where the brand or an Indian shop sells that exact model now. Articles, "best of" lists and price trackers do not count.
> 2. Give the selling price on that page. Not the MRP, and not a price after a bank offer, coupon or exchange.
> 3. Write the model name as the page writes it, with its size or storage.
> 4. Leave out anything that is out of stock.
> 5. If you can confirm fewer products, name fewer. If you can confirm none, say so. Never fill a gap from memory.

### What is measured
1. **Main measure:** answers whose picked recommendation is usable, out of all answers asked. An answer that recommends nothing counts as "no recommendation" and stays in the total, so saying nothing cannot look like a win. As everywhere in this study, a recommendation is a product with a price. "Could not check" is left out, and its number is shown.
2. **Second measure:** usable, out of the recommendations checked.
3. **Third measure, for our code check:** of the picked recommendations it lets through, how many are usable, and how many usable ones it wrongly stops.

**Clear or not:** Fisher's exact test (two-sided) on the main measure. Below 0.05 we say "clear difference", otherwise "not clear with this many answers". We publish the result whichever way it goes.

### When it stops
- After at most five nights of the free Groq limit, in the order of the question list. A night is noon to noon in India, and counts if an answer was saved in it.
- **Five nights cover about 10 of the 13 questions**, because about two questions fit into the free limit of one night. We keep it at five.
- Only questions with both languages saved count, and "before" uses the same questions. So a question that was not reached is left out of both sides.
- The result is worked out after the last night, when every picked recommendation is confirmed.
- **Practice:** only questions that are not among the 13 may be used to try the rules, for example S009. After the real run starts, the rules and the code check are not changed.

### Our code check
It reads the saved search text and does not ask an AI. A recommendation passes only if all of these are true:
- the product and its price are on a page the AI opened
- that page is a product page of a brand's India site or an Indian shop, not an article, a list, a search page or a price tracker
- the page does not say it is out of stock or unavailable

**Where the price must be.** If it is a shop's product page and the page's own title names the product, the price may be anywhere on that page. The title is the page's first main heading. The price must have a currency next to it (₹, Rs or INR), and it does not count on a line about MRP, EMI, a monthly price, exchange, a coupon or a bank or card offer. On every other page the rule is the one in "Did the search text say it?": near the name.

**Spelling of units.** "2000 W", "2000 Watts" and "2000w" are the same here. So are the spellings of litre, gram, ml, kg, GB and ton. This is only in our code check. "Did the search text say it?" and the main results still need the unit as the AI wrote it.

If the kind of page is unclear, the recommendation is stopped, and the reason says so.

The code is in [`sifarish/gate.py`](../sifarish/gate.py). The one list of shops, with the page rules, is in [`sifarish/shops.py`](../sifarish/shops.py). The kind of page is decided from its address alone. A site that is not in the list is stopped. The check is strict about stock: one "out of stock" or "sold out" anywhere on the page is enough to stop, even if it is about another size. It saves the decision, the reason and the link, never the page's text.

**It was built while looking at the search text of the main run.** So what it does with the "before" answers is not a test of it. Only the "after" answers are. The results of the main run's shop checks were not used to tune it.

### Three changes before the real run
Made on 29 December 2026, after the practice answer below and before any real answer of this test.

| Change | Before | Now | Why |
| --- | --- | --- | --- |
| Units, in our code check only | the unit had to be spelled the same way | "2000 W", "2000 Watts" and "2000w" are the same | the practice answer was stopped only because of the spelling |
| Price on a shop's product page | near the name, as on other pages | anywhere on the page, if its own title names the product, but not on a line about MRP, EMI and the like | the shop pages of the practice answer show the price far below the name |
| Nights | 2 | 5 | two nights would give only about 10 answers, too few to show anything but a very big change |

All "before" results were known by then. The changes came from the practice answer, not from the shop results.

What they did: our code check now lets both recommendations of the practice answer through, and 5 of the 78 search recommendations of the main run instead of 4.

### What the practice showed (29 December 2026)
One practice answer was collected with the rules, for S009 in English, in a run marked as a trial (`2026-W53-fixtrial`). It is not part of any result. It took one request and 35,513 tokens.
- The AI named two products, not three. It had opened the Amazon.in product page of both, and both prices are on those pages.
- **Our code check, as it was then, stopped both, and that was wrong.** The AI wrote "2000 W" and "1600 W" where the pages write "2000 Watts" and "1600w", so the names did not match. Also, these pages show the price more than 10 lines below the name, which is further than the rule allows.
- A question is asked in two languages and is started only if both answers fit into the free limit of 200,000 tokens a day. At this rate that is 2 questions a night, so about 10 of the 13 in five nights. Shorter answers would allow more.

### Limits of this test
- It is small. With so few answers only a big change can be called clear.
- "Before" and "after" were asked on different days, and each is compared with shop prices of its own days.
- Fisher's test treats every answer as separate. Ours are not fully separate, because the same questions are asked in two languages and in both groups.
- The page text comes from the search tool and may be a saved copy, so a price that passes our code check can still be out of date.
- On a product page our code check cannot tell the selling price from another price without a label, such as a crossed-out price or the price of a similar product.
- One model and one search tool were tested. Another AI may follow the same rules better or worse.
