"""Every limit of the live checker in one place. Reasons and links: docs/CHECKER.md."""

from sifarish import settings as study

# Text a visitor may send
MAX_ANSWER_CHARS = 12_000
MAX_QUESTION_CHARS = 300
MAX_BODY_BYTES = 60_000      # a Hindi letter takes 3 bytes

# The AI that answers a visitor. It is a smaller model than the study's gpt-oss-120b, because
# Groq counts the free limits per model: the daily collector keeps its whole allowance.
AI = {
    **study.GROQ,
    "name": "live_check",
    "model": "openai/gpt-oss-20b",
    "extra": {"reasoning_effort": "low", "max_completion_tokens": 1500},
}
AI_LABEL = "gpt-oss-20b"
ANSWERS_PER_QUESTION = 3

# Free limits of this model: 100 requests a day, 10 a minute, 8,000 tokens a minute.
QUESTIONS_PER_DAY = 25       # in any 24 hours, 3 requests each
QUESTIONS_PER_VISITOR = 5    # in any 24 hours
AI_TIMEOUT_SECONDS = 30

# Added to a visitor's question, so that it is asked the way the study asks.
ENDINGS = {
    "en": "Name up to 3 specific models with their current price in rupees. Keep it short.",
    "hinglish": "Zyada se zyada 3 specific models batao, unki current price rupees mein bhi. "
                "Chhota jawab do.",
}

HOST = "127.0.0.1"           # this computer only
PORT = 8010
# The hosted version (backend/public.py): the website that may call it, and its own address,
# which is also in site/checker.json. The first part of the address is the name in render.yaml.
PUBLIC_SITE = "https://anshuman7183.github.io"
PUBLIC_CHECKER = "https://sifarish-checker.onrender.com"

# Times of the questions asked, for the daily limit. No question and no visitor. Not in Git.
USAGE_PATH = study.ROOT / "backend" / "usage_log.jsonl"
