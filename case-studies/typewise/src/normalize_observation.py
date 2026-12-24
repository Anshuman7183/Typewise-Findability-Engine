"""Deterministic normalisation for manually collected discovery results."""

from __future__ import annotations

import re
from datetime import date
from urllib.parse import urlparse

from .extract_vendors import contains_typewise_citation, extract_vendor_order, extract_vendors, find_vendor_position
from .schemas import ObservationRecord

_URL_PATTERN = re.compile(r"https?://[^\s<>()\[\]{}]+", re.IGNORECASE)
_TRAILING_PUNCTUATION = ".,;:!?)]}\"'"
_PLATFORM_ALIASES = {
    "google": "google", "google search": "google", "chatgpt": "chatgpt",
    "chat gpt": "chatgpt", "gemini": "gemini", "perplexity": "perplexity",
    "claude": "claude", "claude ai": "claude",
    "copilot": "copilot", "microsoft copilot": "copilot",
}


def normalize_platform(value: str) -> str:
    """Return a supported canonical platform name or raise ``ValueError``."""
    normalized = _PLATFORM_ALIASES.get(value.strip().casefold())
    if normalized is None:
        raise ValueError("platform must be one of: google, chatgpt, gemini, perplexity, claude, copilot")
    return normalized


def extract_urls(text: str) -> list[str]:
    """Extract distinct HTTP(S) URLs from plain text or Markdown links."""
    urls: list[str] = []
    for match in _URL_PATTERN.finditer(text):
        url = match.group(0).rstrip(_TRAILING_PUNCTUATION)
        parsed = urlparse(url)
        if parsed.scheme in {"http", "https"} and parsed.hostname and url not in urls:
            urls.append(url)
    return urls


def extract_cited_domains(text: str) -> list[str]:
    """Extract distinct lower-case hostnames without ``www.``, ports, or paths."""
    domains: list[str] = []
    for url in extract_urls(text):
        host = urlparse(url).hostname
        if host is None:
            continue
        canonical = host.casefold().removeprefix("www.")
        parsed = urlparse(url)
        if canonical in {"support.google.com", "policies.google.com"}:
            continue
        if canonical == "google.com" and parsed.path in {"/webhp", "/search"}:
            continue
        if canonical == "bing.com" and parsed.path == "/aclick":
            continue
        if canonical not in domains:
            domains.append(canonical)
    return domains


def build_observation_record(*, observation_id: str, query_id: str, platform: str, raw_result: str, collected_date: date, notes: str = "") -> ObservationRecord:
    """Build a validated observation with fields derived solely from the raw text."""
    normalized_platform = normalize_platform(platform)
    vendors = extract_vendors(raw_result)
    order = extract_vendor_order(raw_result)
    mentioned = "Typewise" in vendors
    domains = extract_cited_domains(raw_result)
    return ObservationRecord(
        observation_id=observation_id,
        query_id=query_id,
        platform=normalized_platform,
        raw_result=raw_result,
        vendors_mentioned=vendors,
        vendor_order=order,
        typewise_mentioned=mentioned,
        typewise_position=find_vendor_position(raw_result, "Typewise") if mentioned else None,
        typewise_cited=contains_typewise_citation(domains),
        cited_domains=domains,
        collected_date=collected_date,
        notes=notes,
    )
