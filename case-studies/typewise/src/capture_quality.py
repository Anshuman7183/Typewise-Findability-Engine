"""Deterministic quality metadata derived from retained raw captures."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from .platforms import Platform

CitationCompleteness = Literal["complete", "partial", "none_visible", "unknown"]
UrlCompleteness = Literal["complete", "partial", "unavailable"]
MetadataCompleteness = Literal["complete", "partial", "unknown"]

HEADER_FIELDS = (
    "Collection date",
    "Platform",
    "Query ID",
    "Query",
    "Model or mode",
    "Login status",
    "Region",
    "Search or browsing enabled",
)
UNAVAILABLE_VALUES = {"", "unknown", "not identifiable", "unavailable"}
BLOCKED_PATTERNS = (
    re.compile(r"\bverify (?:that )?you are human\b", re.IGNORECASE),
    re.compile(r"\bcaptcha\b", re.IGNORECASE),
    re.compile(r"\bunusual traffic\b", re.IGNORECASE),
    re.compile(r"\baccess denied\b", re.IGNORECASE),
    re.compile(r"\b(?:page|request) (?:was )?blocked\b", re.IGNORECASE),
)


class CaptureQuality(BaseModel):
    """Derived capture usability and completeness labels."""

    observation_candidate: bool
    capture_usable: bool
    citation_completeness: CitationCompleteness
    url_completeness: UrlCompleteness
    metadata_completeness: MetadataCompleteness
    quality_notes: list[str]


def parse_capture_metadata(raw_result: str) -> dict[str, str]:
    """Parse the normalized ``Key: Value`` header before the body separator."""
    header = raw_result.split("\n---", 1)[0]
    metadata: dict[str, str] = {}
    for line in header.splitlines():
        key, separator, value = line.partition(":")
        if separator and key.strip() in HEADER_FIELDS + ("Notes",):
            metadata[key.strip()] = value.strip()
    return metadata


def capture_body(raw_result: str) -> str:
    """Return response content without treating metadata or follow-ups as queries."""
    parts = raw_result.split("\n---", 1)
    return parts[1].lstrip("-\r\n ") if len(parts) == 2 else raw_result


def _citation_completeness(platform: Platform, body: str) -> CitationCompleteness:
    if platform == "google":
        result_count = len(re.findall(r"^Result \d+\s*$", body, re.MULTILINE))
        title_count = len(re.findall(r"^Title:\s*\S", body, re.MULTILINE))
        if result_count and title_count >= result_count:
            return "complete"
        if result_count or title_count:
            return "partial"
        if "No AI Overview sources were shown." in body:
            return "none_visible"
        return "unknown"
    marker = re.search(r"^Visible citations:\s*$", body, re.MULTILINE | re.IGNORECASE)
    if not marker:
        return "unknown"
    citation_text = body[marker.end():]
    titles = len(re.findall(r"^\d+\.\s+Title:\s*\S", citation_text, re.MULTILINE))
    urls = len(re.findall(r"^URL:\s*\S", citation_text, re.MULTILINE))
    if titles and urls == titles:
        return "complete"
    if titles or urls:
        return "partial"
    return "none_visible"


def _url_completeness(body: str) -> tuple[UrlCompleteness, int, int]:
    values = [value.strip() for value in re.findall(r"^URL:\s*(.*)$", body, re.MULTILINE)]
    known = sum(value.casefold().startswith(("http://", "https://")) for value in values)
    unavailable = sum(value.casefold() in UNAVAILABLE_VALUES for value in values)
    if known and unavailable:
        return "partial", known, unavailable
    if known and known == len(values):
        return "complete", known, unavailable
    return "unavailable", known, unavailable


def assess_capture_quality(raw_result: str, platform: Platform) -> CaptureQuality:
    """Assess a capture without inventing unavailable citation URLs or metadata."""
    metadata = parse_capture_metadata(raw_result)
    body = capture_body(raw_result)
    blocked = any(pattern.search(body) for pattern in BLOCKED_PATTERNS)
    usable = len(body.strip()) >= 100 and not blocked
    citation = _citation_completeness(platform, body)
    url_status, known_urls, unavailable_urls = _url_completeness(body)
    present = [metadata.get(field, "") for field in HEADER_FIELDS]
    if not any(present):
        metadata_status: MetadataCompleteness = "unknown"
    elif all(value.casefold() not in UNAVAILABLE_VALUES for value in present):
        metadata_status = "complete"
    else:
        metadata_status = "partial"

    notes: list[str] = []
    if blocked:
        notes.append("Capture contains blocked, verification, or CAPTCHA content.")
    elif usable:
        notes.append("Genuine response/result content is retained.")
    else:
        notes.append("Capture body is too short to establish a usable response.")
    if unavailable_urls:
        notes.append(f"{unavailable_urls} visible source URL(s) were unavailable; none were fabricated.")
    if known_urls:
        notes.append(f"{known_urls} captured HTTP(S) source URL(s) are available.")
    unknown_fields = [field for field in HEADER_FIELDS if metadata.get(field, "").casefold() in UNAVAILABLE_VALUES]
    if unknown_fields:
        notes.append(f"Unknown metadata retained for: {', '.join(unknown_fields)}.")
    return CaptureQuality(
        observation_candidate=usable,
        capture_usable=usable,
        citation_completeness=citation,
        url_completeness=url_status,
        metadata_completeness=metadata_status,
        quality_notes=notes,
    )
