# Opportunity scoring

This is a candidate-created prioritisation model, not an established marketing standard. A data-backed opportunity is eligible only when a query has at least one valid observation, Typewise is absent in at least one observation, a competitor or cited domain appears, Typewise relevance is at least 3, and the query has at least one evidence match.

The total is the PRD sum of five integer components from 1 to 5: buyer intent and Typewise relevance come directly from the query dataset. Evidence strength starts at 1, then receives points for any match, multiple matches, a high-quality match (score at least 5), and an auditable customer-story/business-outcome source. Competitor dominance uses only observations: top competitor frequency, Typewise absence rate, and top competitor average order. It is never inferred when no observations exist.

Execution ease is a documented template heuristic: compliance and outcome guides score 4; buyer guides, comparison pages, and industry resources score 3. Output is ordered by descending total score and then query ID. Empty or incomplete datasets produce an empty backlog rather than invented priorities.
