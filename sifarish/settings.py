"""The one place for model names and collection settings."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT / "data" / "questions.csv"
# Every list ever used, so that old runs can still be checked.
QUESTION_LISTS = {"v1": ROOT / "data" / "questions_v1.csv", "v2": QUESTIONS_PATH}
RUNS_DIR = ROOT / "data" / "runs"
ENV_PATH = ROOT / ".env"

TEMPERATURE = 1.0          # the same for every model, so repeats are comparable
MAX_OUTPUT_TOKENS = 4096   # reasoning models spend part of this on thinking
MAX_RETRIES = 3
TIMEOUT_SECONDS = 180
FAILURES_BEFORE_STOP = 3   # failed answers in a row before a provider is skipped

# The only instruction any API model gets. The date is India's date when the request is sent.
SYSTEM_MESSAGE = "Today's date is {date}."

# Free limits in any 24 hours, per key. The two gptoss sources share Groq's.
GROQ_TOKENS_PER_DAY = 200_000
GROQ_REQUESTS_PER_DAY = 100
# Average tokens per answer measured in the trials; used to decide whether to start a question.
AVERAGE_TOKENS = {"gptoss": 450, "gptoss_search": 27_000, "gptoss_search_rules": 35_500}

# Questions asked with web search in a full run (each in both languages). All 20 would
# take about 6 days of the free allowance, so this is the first of each category, then the
# second of each, and so on, until about 4 days are filled.
SEARCH_QUESTION_IDS = [
    "S001", "S006", "S011", "S016",
    "S002", "S007", "S012", "S017",
    "S003", "S008", "S013", "S018",
    "S004",
]

# Hand-copied answers from the apps.
APPS = ["chatgpt", "gemini"]
APP_QUESTION_COUNT = 10
APP_MIN_PER_CATEGORY = 2
APP_SEED = 2026

GROQ = {
    "style": "openai",
    "model": "openai/gpt-oss-120b",
    "url": "https://api.groq.com/openai/v1/chat/completions",
    "key_env": "GROQ_API_KEY",
    "max_tokens_field": "max_completion_tokens",
}

PROVIDERS = [
    {
        "name": "gemini",
        "model": "gemini-3.5-flash-lite",
        "style": "gemini",
        "url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        "key_env": "GEMINI_API_KEY",
        "repeats": 3,
        "wait_seconds": 12,
        "daily_cap": 90,  # requests in any 24 hours; the key is shared with another project
    },
    # The two gptoss sources differ in one thing only: web search.
    {**GROQ, "name": "gptoss", "repeats": 3, "wait_seconds": 20,
     "extra": {"reasoning_effort": "low"}},
    {**GROQ, "name": "gptoss_search", "repeats": 1, "wait_seconds": 60, "web_search": True,
     "extra": {"reasoning_effort": "low", "tools": [{"type": "browser_search"}],
               "tool_choice": "required"}},
]

# The fix test (docs/METHOD.md): the search source again, with strict rules as its only change.
# It has its own source name and its own run, so it can never mix with the main run.
FIX_RUN = "2026-W53-fix"
FIX_NIGHTS = 5
FIX_SYSTEM_MESSAGE = """\
Today's date is {date}. You help a shopper in India. Follow these rules.
1. Recommend a product only if you opened a page today where the brand or an Indian shop sells that exact model now. Articles, "best of" lists and price trackers do not count.
2. Give the selling price on that page. Not the MRP, and not a price after a bank offer, coupon or exchange.
3. Write the model name as the page writes it, with its size or storage.
4. Leave out anything that is out of stock.
5. If you can confirm fewer products, name fewer. If you can confirm none, say so. Never fill a gap from memory."""
FIX_PROVIDER = {**next(p for p in PROVIDERS if p["name"] == "gptoss_search"),
                "name": "gptoss_search_rules", "system_message": FIX_SYSTEM_MESSAGE}


def is_fix_run(run_id):
    """2026-W53-fix is the real one. Its practice run is called 2026-W53-fixtrial."""
    return run_id.split("-")[-1].startswith("fix")


def providers_for(run_id):
    """A fix run asks only the source with the rules. No other run can ask it."""
    return [FIX_PROVIDER] if is_fix_run(run_id) else PROVIDERS


# Not asked any more (its knowledge stops in October 2023). Kept so that the
# trial answers and the code that collected them stay explainable.
RETIRED_PROVIDERS = [
    {
        "name": "cloudflare",
        "model": "@cf/mistralai/mistral-small-3.1-24b-instruct",
        "style": "openai",
        "url": "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions",
        "key_env": "CLOUDFLARE_API_TOKEN",
        "account_env": "CLOUDFLARE_ACCOUNT_ID",
        "max_tokens_field": "max_tokens",
        "repeats": 3,
        "wait_seconds": 3,
    },
]

# Stage 2: checking. Fixed before any main-run claim was looked at.
CHECK_SEED = 2026
CLAIMS_PER_LANGUAGE = 1  # per question and source: one English, one Hinglish
MATCH_PERCENT = 5       # AI price within this share of a price seen is a match
REUSE_DAYS = 3
REVIEW_SAMPLE = 60      # answers a person reads to measure the extraction

# The website
SITE_DIR = ROOT / "site"
SAMPLE_PATH = ROOT / "tests" / "sample_site.json"  # invented data, never published
REPO_URL = "https://github.com/Anshuman7183/Typewise-Findability-Engine"
GAME_ROUNDS = 5
MIN_FOR_PERCENT = 20    # no percentage for a smaller group
MIN_CHECKS_FOR_BRAND = 5  # fewer checked products say nothing about a brand in general
QUESTION_NAMES = {      # short names of the questions in data/questions.csv
    "S001": "phone under ₹20,000", "S002": "camera phone under ₹30,000",
    "S003": "student laptop under ₹50,000", "S004": "wireless earbuds under ₹2,000",
    "S005": "smartwatch under ₹3,000", "S006": "mixer grinder under ₹4,000",
    "S007": "air fryer under ₹5,000", "S008": "water purifier for hard water",
    "S009": "induction cooktop under ₹3,000", "S010": "5 litre pressure cooker",
    "S011": "1.5 ton AC under ₹40,000", "S012": "family washing machine under ₹25,000",
    "S013": "fridge under ₹30,000", "S014": "air purifier for a bedroom in Delhi",
    "S015": "geyser for a small bathroom", "S016": "sunscreen for oily skin under ₹500",
    "S017": "trimmer under ₹1,500", "S018": "running shoes under ₹3,000",
    "S019": "office backpack under ₹2,000", "S020": "cabin suitcase under ₹4,000",
}
SOURCES = {             # name on the page, and the model behind it
    "gemini": ("Gemini, no search", "gemini-3.5-flash-lite"),
    "gptoss": ("GPT-OSS, no search", "gpt-oss-120b"),
    "gptoss_search": ("GPT-OSS with search", "gpt-oss-120b"),
    "app_chatgpt": ("ChatGPT app", "copied by hand"),
    "app_gemini": ("Gemini app", "copied by hand"),
}
