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


async def test_ubo_and_aml_penalties() -> None:
    ubo = (await tools.ubo_filing_guide())["data"]
    assert ubo["initial_filing_window_days"] == 60
    assert ubo["additional_information_window_days"] == 14
    assert "voting rights" in ubo["threshold_notes"]
    aml = (await tools.aml_requirements("dpms"))["data"]
    assert aml["fines_aed"]["criminal_property_value_if_higher"] is True
    assert "71 of 2024" in aml["fines_aed"]["notes"]
    assert "outside DIFC" in aml["vara_separate_note"]


async def test_expired_emiratisation_deadline_is_not_returned_as_next(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import date

    monkeypatch.setattr(tools, "uae_today", lambda: date(2027, 1, 1))
    future = (await tools.emiratisation_requirements())["data"]
    assert future["firms_50_plus"]["next_deadline"] is None
    monkeypatch.setattr(tools, "uae_today", lambda: date(2026, 12, 30))
    current = (await tools.emiratisation_requirements())["data"]
    assert current["firms_50_plus"]["next_deadline"] == "2026-12-31"


async def test_moet_circular_and_ubo_date() -> None:
    aml = (await tools.aml_requirements("precious metals dealer"))["data"]
    assert aml["moet_reporting_and_training"]["effective_from"] == "2026-12-08"
    assert "DPMSR" in aml["matching_categories"][0]["source_note"]
    assert (await tools.ubo_filing_guide())["data"]["law_in_force_since"] == "2023-11-16"


async def test_regulator_transition_and_separate_difc_certification(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import date

    monkeypatch.setattr(tools, "uae_today", lambda: date(2026, 12, 31))
    assert (await tools.pdpl_compliance())["data"]["regulator"] == "UAE Data Office"
    monkeypatch.setattr(tools, "uae_today", lambda: date(2027, 1, 1))
    assert "Artificial Intelligence" in (await tools.pdpl_compliance())["data"]["regulator"]
    difc = (await tools.pdpl_compliance("difc"))["data"]["regulations_2026"]
    assert difc["enacted_on"] == "2026-12-22"
    assert difc["certification_compliance_from"] == "2028-01-01"
