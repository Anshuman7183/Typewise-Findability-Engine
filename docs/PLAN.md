# Plan

**Question:** When AI tells Indian shoppers what to buy, does the advice deserve trust?

## Stage 1: collect (current)

- Keep the Typewise study unchanged as case study 1.
- A fixed list of 30 questions, three free models, three repeats each.
- A collector that keeps every raw answer, and a checker.
- The first full run.

## Stage 2: measure

- Find the brands in each answer with code.
- Hand-check 60 answers and publish how accurate the code is.
- Calculate four things:
  - how often each brand is recommended;
  - how often it is the first pick;
  - how often a model repeats its own first pick;
  - how often the models agree.
- Always show the number of answers behind each figure.

## Stage 3: publish

- Rename the repository to `sifarish`.
- Put the Typewise dashboard back online under the new repository.
- Build a bold, interactive public website on GitHub Pages.
- Collect automatically every week with GitHub Actions.

## Stage 4: check the claims

- Check prices and product claims against the brand's own page, with a link and a date for each check.
- Add a small monthly set of answers copied by hand from the ChatGPT, Gemini and Perplexity apps, always kept separate from the API answers.
