"""Talk to the three APIs: build a request, send it, read the reply or the error."""

import json
import re
import urllib.error
import urllib.request

from . import settings

LONGEST_WAIT_SECONDS = 300
DAILY_LIMIT = re.compile(
    r"PerDay|per day|\(RPD\)|\(TPD\)|daily free allocation|\b3036\b", re.IGNORECASE
)


class DailyLimit(Exception):
    """The free allowance is used up. Stop and try again later."""


class RateLimited(Exception):
    """Too fast. Wait and try again."""

    def __init__(self, message, wait_seconds):
        super().__init__(message)
        self.wait_seconds = wait_seconds


class TemporaryError(Exception):
    """A network or server problem that may pass."""


class RequestError(Exception):
    """This request failed and repeating it will not help."""


class SetupError(Exception):
    """Wrong key, wrong model name or no access. Nothing will work until fixed."""


def build_request(provider, question, env, system_message):
    """One fresh request: the date message and the question, with no history."""
    key = env[provider["key_env"]]
    account = env.get(provider.get("account_env", ""), "")
    url = provider["url"].format(model=provider["model"], account_id=account)
    headers = {"Content-Type": "application/json", "User-Agent": "sifarish/0.1"}
    if provider["style"] == "gemini":
        headers["x-goog-api-key"] = key
        body = {
            "systemInstruction": {"parts": [{"text": system_message}]},
            "contents": [{"role": "user", "parts": [{"text": question}]}],
            "generationConfig": {
                "temperature": settings.TEMPERATURE,
                "maxOutputTokens": settings.MAX_OUTPUT_TOKENS,
            },
        }
    else:
        headers["Authorization"] = f"Bearer {key}"
        body = {
            "model": provider["model"],
            "messages": [{"role": "system", "content": system_message},
                         {"role": "user", "content": question}],
            "temperature": settings.TEMPERATURE,
            provider["max_tokens_field"]: settings.MAX_OUTPUT_TOKENS,
            **provider.get("extra", {}),
        }
    return url, headers, body


def send(url, headers, body, timeout=settings.TIMEOUT_SECONDS):
    """POST the request. Returns (status code, response headers, response text)."""
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            return reply.status, dict(reply.headers), reply.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers), error.read().decode("utf-8", "replace")
    except (OSError, ValueError) as error:  # no network, timeout, broken reply
        raise TemporaryError(f"network error: {error}") from error


def raise_for_status(status, headers, text):
    """Turn an error reply into one of the exceptions above."""
    if status == 200:
        return
    message = f"HTTP {status}: {text}"
    if status == 429:
        wait = _wait_seconds(headers, text)
        if DAILY_LIMIT.search(text) or wait > LONGEST_WAIT_SECONDS:
            raise DailyLimit(message)
        raise RateLimited(message, wait)
    if status in (401, 402, 403, 404) or "API key not valid" in text:
        raise SetupError(message)
    if status == 408 or status >= 500:
        raise TemporaryError(message)
    raise RequestError(message)


def _wait_seconds(headers, text):
    for name, value in headers.items():
        if name.lower() == "retry-after" and value.replace(".", "", 1).isdigit():
            return float(value)
    match = re.search(r'"retryDelay":\s*"([\d.]+)s"', text)
    return float(match.group(1)) if match else 60.0


def parse_reply(provider, text):
    """Pick out the answer, the exact model name, why it ended and the token counts."""
    try:
        data = json.loads(text)
        if provider["style"] == "gemini":
            return _parse_gemini(provider, data)
        return _parse_openai(provider, data)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        raise RequestError(f"unexpected reply ({error!r}): {text}") from error


def _parse_gemini(provider, data):
    candidates = data.get("candidates") or [{}]
    reason = candidates[0].get("finishReason") or data.get("promptFeedback", {}).get("blockReason")
    parts = candidates[0].get("content", {}).get("parts", [])
    usage = data.get("usageMetadata", {})
    return {
        "answer_text": "".join(p.get("text", "") for p in parts if not p.get("thought")),
        "model": data.get("modelVersion") or provider["model"],
        "finish_reason": reason,
        "cut_off": None if reason is None else reason == "MAX_TOKENS",
        "searched": False,
        "sources": [],
        "search_queries": [],
        "search_steps": [],
        "executed_tools": [],
        "tokens": {
            "input": usage.get("promptTokenCount"),
            "output": usage.get("candidatesTokenCount"),
            "thinking": usage.get("thoughtsTokenCount"),
            "total": usage.get("totalTokenCount"),
        },
    }


def _parse_openai(provider, data):
    choice = data["choices"][0]
    reason = choice.get("finish_reason")
    usage = data.get("usage") or {}
    return {
        "answer_text": choice["message"].get("content") or "",
        "model": data.get("model") or provider["model"],
        "finish_reason": reason,
        "cut_off": None if reason is None else reason == "length",
        **_search(choice["message"]),
        "tokens": {
            "input": usage.get("prompt_tokens"),
            "output": usage.get("completion_tokens"),
            "thinking": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
            "total": usage.get("total_tokens"),
        },
    }


def _search(message):
    """What the web search did. The public parts are queries, step types, links and titles.
    `executed_tools` also holds other websites' text, so it is saved only on this computer."""
    tools = message.get("executed_tools") or []
    queries, links = [], {}
    for tool in tools:
        try:
            query = json.loads(tool.get("arguments") or "{}").get("query")
        except (ValueError, AttributeError):
            query = None
        if query:
            queries.append(query)
        for result in (tool.get("search_results") or {}).get("results") or []:
            if result.get("url"):
                links.setdefault(result["url"], result.get("title") or "")
    return {
        "searched": bool(tools),
        "sources": [{"url": url, "title": title} for url, title in links.items()],
        "search_queries": queries,
        "search_steps": [tool.get("type") or tool.get("name") for tool in tools],
        "executed_tools": tools,
    }
