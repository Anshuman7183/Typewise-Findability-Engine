from datetime import date

import pytest
from pydantic import ValidationError

from src.schemas import QueryRecord
from src.score_opportunities import calculate_opportunity_score


def valid_query() -> dict[str, object]:
    return {"query_id": "Q001", "query_text": "Best AI customer service platform", "category": "general_discovery", "buyer_intent_score": 5, "typewise_relevance_score": 4, "collected_date": date(2026, 7, 27)}


def test_valid_query_record_passes() -> None:
    assert QueryRecord(**valid_query()).query_id == "Q001"


def test_query_scores_outside_range_are_rejected() -> None:
    payload = valid_query()
    payload["buyer_intent_score"] = 6
    with pytest.raises(ValidationError):
        QueryRecord(**payload)


def test_invalid_query_id_is_rejected() -> None:
    payload = valid_query()
    payload["query_id"] = "Q21"
    with pytest.raises(ValidationError):
        QueryRecord(**payload)


def test_opportunity_score_returns_component_sum() -> None:
    assert calculate_opportunity_score(5, 4, 3, 2, 1) == 15


def test_invalid_opportunity_component_is_rejected() -> None:
    with pytest.raises(ValueError):
        calculate_opportunity_score(5, 4, 0, 2, 1)
