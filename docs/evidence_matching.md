# Evidence matching

The matcher is deterministic and does not call an LLM or external API. It compares a buyer query against each validated evidence record using category overlap, meaningful keyword overlap across title/industry/problem/summary, industry-word overlap, and category-specific evidence-type relevance.

Scores range from 0 to 9: category overlap = 3, industry overlap = 2, up to three matched keywords = 1 each, and a relevant evidence type = 1. Records below 2 are not returned. Results are sorted by descending score, then evidence ID, and limited to three by default. The source URL stays attached to every match for audit.

Matches are research preparation, not proof of a visibility gap. They can be shown with zero observations, but cannot create a data-backed opportunity by themselves.
