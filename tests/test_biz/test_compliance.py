"""Regression tests for compliance category matching."""

from __future__ import annotations

import pytest

from mcp_dubai.biz.compliance import tools


@pytest.mark.parametrize(
    "category,expected",
    [
        ("notary", "Lawyers, notaries, and legal professionals"),
        ("  NoTaRiEs  ", "Lawyers, notaries, and legal professionals"),
        ("trust_company_service_provider", "Trust and company service providers"),
        ("Trust and Company Service Providers", "Trust and company service providers"),
        ("real-estate agent", "Real estate brokers"),
        ("independent_accountant", "Independent accountants"),
        ("commercial_gaming_operator", "Commercial gaming operators"),
    ],
)
async def test_aml_category_matches_one_covered_activity(category: str, expected: str) -> None:
    result = await tools.aml_requirements(category)
    data = result["data"]
    assert isinstance(data, dict)
    assert data["is_dnfbp"] is True
    assert [row["category"] for row in data["matching_categories"]] == [expected]
    assert any("cabinet-resolution-no-134" in url for url in data["source_urls"])


@pytest.mark.parametrize("category", ["", "   ", "and", "to", "udit", "unknown"])
async def test_aml_unknown_input_does_not_establish_an_exemption(category: str) -> None:
    result = await tools.aml_requirements(category)
    data = result["data"]
    assert isinstance(data, dict)
    assert data["is_dnfbp"] is False
    assert data["matching_categories"] == []
    assert "No specific category matched" in data["next_steps"][0]
