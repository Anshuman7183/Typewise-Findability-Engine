"""The one place for model names and collection settings."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT / "data" / "questions.csv"
RUNS_DIR = ROOT / "data" / "runs"
ENV_PATH = ROOT / ".env"

REPEATS = 3
TEMPERATURE = 1.0          # the same for every model, so repeats are comparable
MAX_OUTPUT_TOKENS = 4096   # reasoning models spend part of this on thinking
MAX_RETRIES = 3
TIMEOUT_SECONDS = 120
FAILURES_BEFORE_STOP = 3   # failed answers in a row before a provider is skipped

PROVIDERS = [
    {
        "name": "gemini",
        "model": "gemini-3.8-flash",
        "style": "gemini",
        "url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        "key_env": "GEMINI_API_KEY",
        "wait_seconds": 12,
    },
    {
        "name": "groq",
        "model": "openai/gpt-oss-120b",
        "style": "openai",
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "key_env": "GROQ_API_KEY",
        "max_tokens_field": "max_completion_tokens",
        "wait_seconds": 20,  # the free plan allows few tokens per minute
    },
    {
        "name": "cloudflare",
        "model": "@cf/mistralai/mistral-small-3.1-24b-instruct",
        "style": "openai",
        "url": "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions",
        "key_env": "CLOUDFLARE_API_TOKEN",
        "account_env": "CLOUDFLARE_ACCOUNT_ID",
        "max_tokens_field": "max_tokens",
        "wait_seconds": 3,
    },
]
