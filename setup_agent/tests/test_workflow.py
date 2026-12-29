"""End-to-end checks against the installed, read-only MCP-Dubai knowledge pack."""

from __future__ import annotations

import json
from typing import Any

import pytest
from pydantic import ValidationError
from setup_agent import workflow
from setup_agent.workflow import Brief, run

from mcp_dubai.biz.setup_advisor.tools import VALID_INDUSTRIES


def case(**changes: Any) -> Brief:
    return Brief.model_validate(
        {
            "activity": "B2B subscription software",
            "industry": "saas",
            "budget_aed": 25000,
            "budget_scope": "licence",
            "visa_count": 2,
            "needs_local_trade": False,
            "needs_physical_office": False,
            **changes,
        }
    )


@pytest.mark.parametrize("industry", ["tech", "saas"])
async def test_two_visas(industry: str) -> None:
    brief = case(industry=industry)
    result = await run(brief)
    assert json.loads(json.dumps(result))["brief"] == brief.model_dump()
    assert result["route"] == "free_zone"
    assert result["diagnosis"] is None
    assert result["timeline"].endswith("weeks")
    matches = {row["id"]: row for row in result["matches"]}
    assert set(matches) == {"meydan", "dso_dtec"}
    assert matches["meydan"]["price"] == 12500 + 2 * 1850
    assert "3,700" in matches["meydan"]["notes"]
    assert "Visa issuance is extra" in matches["meydan"]["notes"]
    assert matches["dso_dtec"]["price"] == 18000
    assert matches["dso_dtec"]["visas"] == 2
    assert "36 hours" in matches["dso_dtec"]["notes"]
    assert "financial services" not in matches["dso_dtec"]["notes"]
    assert all(0 < m["price"] <= 25000 and 2 <= m["visas"] < 999 for m in matches.values())
    assert {m["url"] for m in matches.values()} <= {s["url"] for s in result["sources"]}
    assert [event["tool"] for event in result["trace"]] == [
        "setup_advisor",
        "compare_free_zones",
        *(["free_zone_details"] * 2),
        "business_letter_template",
    ]


async def test_changed_visa_count_invalidates_shortlist() -> None:
    result = await run(case(visa_count=7))
    assert not result["matches"]
    assert "without the budget" in result["diagnosis"]
    assert "7 visas" in result["diagnosis"]
    assert "cannot confirm capacity" in result["diagnosis"]
    checks = [item["detail"] for item in result["trace"] if item["tool"] == "compare_free_zones"]
    assert len(checks) == 2
    assert "7 visas" in checks[0] and "25,000" in checks[0]
    assert "7 visas" in checks[1] and "no price filter" in checks[1]
    assert "7 visas" in result["quote_en"]
    assert "25,000" in result["quote_ar"]
    assert result["brief"] == case(visa_count=7).model_dump()
    six = (await run(case(visa_count=6)))["matches"]
    assert [(m["id"], m["price"]) for m in six] == [("meydan", 23600)]


async def test_onshore_first_year_office_and_quotes() -> None:
    result = await run(
        case(
            visa_count=1,
            budget_scope="first_year",
            needs_physical_office=True,
            needs_local_trade=True,
        )
    )
    assert result["route"] == "mainland_or_eligible_free_zone"
    assert "first-year cost still needs a quote" in result["summary"]
    assert any("mainland" in caution for caution in result["cautions"])
    assert any("dlp.dubai.gov.ae" in source["url"] for source in result["sources"])
    assert any("workspace required" in entry["detail"] for entry in result["trace"])
    for token in ("physical office", "1 visa.", "entire first year", "mainland", "25,000", "B2B"):
        assert token in result["quote_en"]
    for token in ("مكتب فعلي", "السنة الأولى", "البر الرئيسي", "25,000", "B2B"):
        assert token in result["quote_ar"]
    assert "[Body paragraph" not in result["quote_en"]
    assert "[الفقرة" not in result["quote_ar"]


async def test_low_budget_and_quotes_are_separate() -> None:
    result = await run(case(budget_aed=100))
    assert not result["matches"]
    assert "16,200" in result["diagnosis"]
    assert "require a quote" in result["diagnosis"]
    assert result["brief"]["budget_aed"] == 100


async def test_published_price_without_quota_is_not_a_match() -> None:
    result = await run(case(industry="healthcare", activity="Clinic"))
    assert not result["matches"]
    assert "cannot confirm capacity" in result["diagnosis"]
    assert "above your budget" not in result["diagnosis"]
    assert "require a quote" not in result["diagnosis"]
    assert "regulator" in result["checklist"][0]
    assert any(s["label"] == "DHCC" for s in result["sources"])


async def test_selected_packages_include_required_components() -> None:
    result = await run(case(visa_count=3, budget_aed=27911, budget_scope="first_year"))
    matches = {m["id"]: m for m in result["matches"]}
    assert matches["dso_dtec"]["price"] == 24200
    assert "Fixed desk" in matches["dso_dtec"]["notes"]
    assert matches["difc_innovation"]["price"] == 27911
    assert "USD 100 registration" in matches["difc_innovation"]["notes"]
    assert "12 months at USD 500" in matches["difc_innovation"]["notes"]
    assert "DFSA" in matches["difc_innovation"]["notes"]


async def test_unpublished_quota_does_not_imply_unlimited_visas() -> None:
    result = await run(
        case(industry="trading", activity="Import goods", budget_aed=100000, visa_count=12)
    )
    assert "999" not in json.dumps(result)
    assert not result["matches"]
    assert "visa limits depend" in result["diagnosis"]


async def test_legacy_licence_snapshots_need_quotes(monkeypatch: pytest.MonkeyPatch) -> None:
    async def legacy(**kwargs: Any) -> dict[str, Any]:
        rows = [
            {"id": "meydan", "name": "Meydan", "initial_license_aed": 12500, "visa_quota_max": 6},
            {"id": "ifza", "name": "IFZA", "initial_license_aed": 12900, "visa_quota_max": 999},
        ]
        return {"success": True, "data": {"free_zones": rows}}

    monkeypatch.setattr(workflow, "compare_free_zones", legacy)
    result = await run(case())
    assert not result["matches"]
    assert "require a quote" in result["diagnosis"]
    assert "above your budget" not in result["diagnosis"]


async def test_offshore_cannot_satisfy_physical_office() -> None:
    assert (await run(case(budget_aed=13000, visa_count=0)))["route"] == "offshore"
    office = await run(case(budget_aed=13000, visa_count=0, needs_physical_office=True))
    assert office["route"] != "offshore"
    assert any("offshore" in note for note in office["cautions"])


@pytest.mark.parametrize("industry", sorted(VALID_INDUSTRIES))
async def test_all_industries_have_sourced_results_or_explanations(industry: str) -> None:
    result = await run(case(industry=industry))
    assert bool(result["matches"]) != bool(result["diagnosis"])
    assert result["sources"]
    assert all(s["url"].startswith("https://") and s["date"] for s in result["sources"])


@pytest.mark.parametrize(
    "changes",
    [
        {"activity": "   "},
        {"activity": "A\nB"},
        {"activity": "x" * 141},
        {"activity": "\u202eX"},
        {"industry": "unknown"},
        {"budget_aed": True},
        {"budget_aed": 0},
        {"budget_aed": 1.25},
        {"budget_scope": "all_in"},
        {"visa_count": "2"},
        {"visa_count": -1},
        {"visa_count": 101},
        {"needs_physical_office": 1},
        {"needs_local_trade": "true"},
        {"other": "extra"},
    ],
)
def test_reject_bad_input(changes: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        case(**changes)


async def test_tool_failure_is_not_zero_matches(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fail(**kwargs: Any) -> dict[str, Any]:
        return {"success": False, "error": "internal details"}

    monkeypatch.setattr(workflow, "compare_free_zones", fail)
    with pytest.raises(RuntimeError, match="could not complete"):
        await run(case())
