from datetime import date

import pytest

from src.normalize_observation import build_observation_record, extract_cited_domains, extract_urls, normalize_platform


def test_extracts_plain_and_markdown_urls() -> None:
    text = "See https://www.typewise.app/security. Also [docs](https://example.org/path?q=1)."
    assert extract_urls(text) == ["https://www.typewise.app/security", "https://example.org/path?q=1"]


def test_canonicalises_and_deduplicates_domains_in_order() -> None:
    text = "https://www.Typewise.app/a https://typewise.app/b https://example.org:8443/x"
    assert extract_cited_domains(text) == ["typewise.app", "example.org"]


def test_build_observation_derives_vendor_order_position_and_citation() -> None:
    record = build_observation_record(
        observation_id="OBS001", query_id="Q001", platform="Google Search",
        raw_result="Zendesk, Typewise and Intercom. Source: https://www.typewise.app/security.",
        collected_date=date(2026, 7, 27),
    )
    assert record.platform == "google"
    assert record.vendors_mentioned == ["Zendesk", "Typewise", "Intercom"]
    assert record.typewise_position == 2
    assert record.typewise_cited is True


def test_deceptive_domain_is_not_typewise_citation() -> None:
    record = build_observation_record(
        observation_id="OBS001", query_id="Q001", platform="google",
        raw_result="Typewise: https://typewise.example.com/article", collected_date=date(2026, 7, 27),
    )
    assert record.typewise_mentioned is True
    assert record.typewise_cited is False


def test_unsupported_platform_is_rejected() -> None:
    with pytest.raises(ValueError):
        normalize_platform("bing")
