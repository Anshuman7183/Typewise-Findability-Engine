"""Canonical platform tiers and analysis-scope helpers."""

from __future__ import annotations

from typing import Literal

PrimaryPlatform = Literal["google", "chatgpt", "gemini", "perplexity"]
ExtendedPlatform = Literal["claude", "copilot"]
Platform = Literal["google", "chatgpt", "gemini", "perplexity", "claude", "copilot"]
AnalysisScope = Literal["primary", "extended", "all"]

PRIMARY_PLATFORMS: tuple[PrimaryPlatform, ...] = ("google", "chatgpt", "gemini", "perplexity")
EXTENDED_PLATFORMS: tuple[ExtendedPlatform, ...] = ("claude", "copilot")
ALL_PLATFORMS: tuple[Platform, ...] = (*PRIMARY_PLATFORMS, *EXTENDED_PLATFORMS)
ANALYSIS_SCOPES: tuple[AnalysisScope, ...] = ("primary", "extended", "all")


def platforms_for_scope(scope: AnalysisScope) -> tuple[Platform, ...]:
    """Return the canonical platforms included in one labelled scope."""
    if scope == "primary":
        return PRIMARY_PLATFORMS
    if scope == "extended":
        return EXTENDED_PLATFORMS
    if scope == "all":
        return ALL_PLATFORMS
    raise ValueError("scope must be one of: primary, extended, all")
