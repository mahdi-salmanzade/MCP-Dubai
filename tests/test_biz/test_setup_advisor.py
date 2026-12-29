"""Tests for the headline biz/* setup_advisor feature."""

from __future__ import annotations

import pytest

from mcp_dubai.biz.setup_advisor import tools


class TestSetupAdvisorHappyPaths:
    @pytest.mark.asyncio
    async def test_local_trade_exposes_conditional_det_routes(self) -> None:
        result = await tools.setup_advisor(
            activity="restaurant",
            budget_aed=50000,
            needs_local_trade=True,
            needs_visa=True,
            visa_count=2,
            industry="fb",
        )
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert data["jurisdiction"] == "mainland_or_eligible_free_zone"
        reasoning = data["reasoning"]
        assert isinstance(reasoning, list)
        assert any("DET" in r for r in reasoning)
        assert any("not automatically required" in r for r in reasoning)
        route = data["local_trade_route"]
        assert isinstance(route, dict)
        assert route["det_fees_aed"] == {
            "branch_licence_annual": None,
            "remote_branch_licence_annual": 10000,
            "temporary_permit": 5000,
        }
        assert any("dlp.dubai.gov.ae" in url for url in route["source_urls"])
        serialized = str(data).lower()
        assert "co-shareholder" not in serialized
        assert "softens the bank profile" not in serialized

    @pytest.mark.asyncio
    async def test_no_visa_low_budget_offshore(self) -> None:
        result = await tools.setup_advisor(
            activity="holding company for european assets",
            budget_aed=10000,
            needs_visa=False,
            industry="general",
        )
        data = result["data"]
        assert isinstance(data, dict)
        assert data["jurisdiction"] == "offshore"

    @pytest.mark.asyncio
    async def test_low_budget_steers_to_cheap_free_zone(self) -> None:
        result = await tools.setup_advisor(
            activity="general consulting",
            budget_aed=15000,
            needs_visa=True,
            industry="consulting",
        )
        data = result["data"]
        assert isinstance(data, dict)
        assert data["jurisdiction"] == "free_zone"
        candidates = data["candidate_free_zones"]
        assert isinstance(candidates, list)
        assert "IFZA" in candidates
        warnings = data["warnings"]
        assert isinstance(warnings, list)
        assert any("Meydan" in w for w in warnings)

    @pytest.mark.asyncio
    async def test_fintech_premium_routes_to_difc_innovation(self) -> None:
        result = await tools.setup_advisor(
            activity="b2b fintech tooling",
            budget_aed=40000,
            needs_visa=True,
            visa_count=3,
            industry="fintech",
        )
        data = result["data"]
        assert isinstance(data, dict)
        assert data["jurisdiction"] == "free_zone"
        candidates = data["candidate_free_zones"]
        assert isinstance(candidates, list)
        assert any("DIFC" in c for c in candidates)
        # Must surface the Innovation Licence restrictions explicitly.
        warnings = data["warnings"]
        assert isinstance(warnings, list)
        assert any("DFSA" in w or "regulated" in w for w in warnings)

    @pytest.mark.asyncio
    async def test_crypto_goes_to_vara_path(self) -> None:
        result = await tools.setup_advisor(
            activity="crypto exchange",
            budget_aed=100000,
            needs_visa=True,
            industry="crypto",
        )
        data = result["data"]
        assert isinstance(data, dict)
        reasoning = data["reasoning"]
        assert isinstance(reasoning, list)
        assert any("VARA" in r for r in reasoning)
        warnings = data["warnings"]
        assert isinstance(warnings, list)
        assert any("crypto" in w.lower() or "VARA" in w for w in warnings)

    @pytest.mark.asyncio
    async def test_saas_surfaces_qfzp_warning(self) -> None:
        """SaaS is NOT a Qualifying Activity. setup_advisor must say so."""
        result = await tools.setup_advisor(
            activity="b2b saas",
            budget_aed=25000,
            needs_visa=True,
            industry="saas",
        )
        data = result["data"]
        assert isinstance(data, dict)
        assert data["jurisdiction"] == "free_zone"
        warnings = data["warnings"]
        assert isinstance(warnings, list)
        assert any("QFZP" in w or "Qualifying Activity" in w for w in warnings)
        assert any("9%" in w for w in warnings)

    @pytest.mark.asyncio
    async def test_default_path_is_free_zone(self) -> None:
        result = await tools.setup_advisor(
            activity="trading company",
            budget_aed=30000,
            needs_visa=True,
            industry="trading",
        )
        data = result["data"]
        assert isinstance(data, dict)
        assert data["jurisdiction"] == "free_zone"


class TestSetupAdvisorEnvelope:
    @pytest.mark.asyncio
    async def test_returns_knowledge_metadata(self) -> None:
        result = await tools.setup_advisor(
            activity="test",
            budget_aed=20000,
            needs_visa=True,
        )
        knowledge = result["knowledge"]
        assert isinstance(knowledge, dict)
        assert knowledge["volatility"] == "high"
        assert knowledge["verify_at"] == "https://www.investindubai.gov.ae/"
        assert knowledge["knowledge_date"] == "2026-12-29"
        assert knowledge["full_review_date"] == "2026-12-29"
        assert knowledge["previous_knowledge_date"] == "2026-11-26"
        assert "Resolution 11 of 2025" in knowledge["last_refresh_scope"]
        assert "disclaimer" in knowledge

    @pytest.mark.asyncio
    async def test_always_returns_next_steps(self) -> None:
        result = await tools.setup_advisor(
            activity="random",
            budget_aed=20000,
        )
        data = result["data"]
        assert isinstance(data, dict)
        next_steps = data["next_steps"]
        assert isinstance(next_steps, list)
        assert len(next_steps) >= 3
        # The UAE Pass step is universally important.
        assert any("UAE Pass" in step for step in next_steps)

    @pytest.mark.asyncio
    async def test_always_returns_cost_range(self) -> None:
        result = await tools.setup_advisor(
            activity="random",
            budget_aed=20000,
        )
        data = result["data"]
        assert isinstance(data, dict)
        cost = data["estimated_setup_cost_aed"]
        assert isinstance(cost, dict)
        assert "min" in cost
        assert "max" in cost
        assert cost["min"] < cost["max"]


class TestSetupAdvisorValidation:
    @pytest.mark.asyncio
    async def test_negative_budget_returns_error(self) -> None:
        result = await tools.setup_advisor(activity="x", budget_aed=-1)
        assert result["success"] is False
        error = result["error"]
        assert isinstance(error, str)
        assert "budget" in error

    @pytest.mark.asyncio
    async def test_negative_visa_count_returns_error(self) -> None:
        result = await tools.setup_advisor(activity="x", budget_aed=20000, visa_count=-1)
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_invalid_industry_returns_error(self) -> None:
        result = await tools.setup_advisor(
            activity="x", budget_aed=20000, industry="aerospace_defense"
        )
        assert result["success"] is False
        error = result["error"]
        assert isinstance(error, str)
        assert "industry" in error


class TestSetupAdvisorDiscovery:
    def test_registers_with_discovery(self) -> None:
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.biz.setup_advisor import server as sa_server

        importlib.reload(sa_server)
        names = {t.name for t in get_tool_discovery().get_by_feature("setup_advisor")}
        assert names == {"setup_advisor"}

    def test_registers_knowledge(self) -> None:
        import importlib

        from mcp_dubai._shared.knowledge import get_knowledge_registry
        from mcp_dubai.biz.setup_advisor import tools as sa_tools

        importlib.reload(sa_tools)
        registry = get_knowledge_registry()
        meta = registry.get("setup_advisor")
        assert meta is not None
        assert meta.knowledge_date == "2026-12-29"
        assert meta.full_review_date == "2026-12-29"
        assert meta.previous_knowledge_date == "2026-11-26"
        assert meta.last_refresh_scope is not None
        assert meta.volatility == "high"

    def test_recommend_for_setup_query(self) -> None:
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.biz.setup_advisor import server as sa_server

        importlib.reload(sa_server)
        results = get_tool_discovery().recommend(
            "where should i incorporate my saas company in dubai", top_k=3
        )
        assert results
        assert results[0].name == "setup_advisor"


class TestSeptemberRouteChecks:
    @pytest.mark.asyncio
    async def test_low_budget_cannot_bypass_crypto_regulation(self) -> None:
        result = await tools.setup_advisor(
            activity="crypto exchange", budget_aed=10000, needs_visa=False, industry="crypto"
        )
        assert any("VARA" in reason for reason in result["data"]["reasoning"])
        assert result["data"]["budget_assessment"]["below_indicative_minimum"] is True

    @pytest.mark.asyncio
    async def test_saas_warning_survives_low_budget_branch(self) -> None:
        result = await tools.setup_advisor(activity="software", budget_aed=15000, industry="saas")
        assert any(
            "QFZP" in warning and "without" in warning for warning in result["data"]["warnings"]
        )


class TestOctoberFullReviewRegressions:
    @pytest.mark.asyncio
    async def test_crypto_local_trade_keeps_vara_warning(self) -> None:
        result = await tools.setup_advisor(
            activity="crypto broker", budget_aed=200000, needs_local_trade=True, industry="crypto"
        )
        data = result["data"]
        assert data["jurisdiction"] == "mainland_or_eligible_free_zone"
        assert any("VARA" in w for w in data["warnings"])

    @pytest.mark.asyncio
    async def test_low_budget_blockchain_keeps_vara_warning(self) -> None:
        result = await tools.setup_advisor(
            activity="token platform", budget_aed=10000, needs_visa=False, industry="blockchain"
        )
        assert any("VARA" in w and "DIFC" in w for w in result["data"]["warnings"])

    @pytest.mark.asyncio
    async def test_offshore_minimum_matches_rak_icc_pack_price(self) -> None:
        from mcp_dubai.biz._data.loader import load_data_file

        offshore = load_data_file("free_zones.json")["offshore"]
        rak = next(o for o in offshore if o["id"] == "rak_icc")
        result = await tools.setup_advisor(
            activity="holding", budget_aed=10000, needs_visa=False, industry="general"
        )
        data = result["data"]
        assert data["jurisdiction"] == "offshore"
        assert any("member residency" in w for w in data["warnings"])
        assert abs(data["estimated_setup_cost_aed"]["min"] - rak["setup_cost_usd"] * 3.6725) < 500
        assert data["budget_assessment"]["below_indicative_minimum"] is True
        assert not any("Ejari" in step or "visa quota" in step for step in data["next_steps"])

    @pytest.mark.asyncio
    async def test_visa_count_above_zone_quota_is_flagged(self) -> None:
        result = await tools.setup_advisor(
            activity="consulting", budget_aed=15000, visa_count=7, industry="consulting"
        )
        warnings = result["data"]["warnings"]
        assert any(w.startswith("Meydan") and "up to 6 visas" in w for w in warnings)
        assert any(w.startswith("IFZA requires confirmation") for w in warnings)

    @pytest.mark.asyncio
    async def test_saas_warning_mentions_de_minimis_and_sbr(self) -> None:
        result = await tools.setup_advisor(activity="saas", budget_aed=30000, industry="saas")
        warning = next(w for w in result["data"]["warnings"] if "QFZP" in w)
        assert "de minimis" in warning
        assert "Small Business Relief" in warning


@pytest.mark.asyncio
@pytest.mark.parametrize("industry", ["general", "retail", "fb", "trading", "consulting"])
async def test_dtec_not_shortlisted_without_a_tech_industry(industry: str) -> None:
    data = (await tools.setup_advisor("Local business", 22000, industry=industry))["data"]
    assert "DSO Dtec" not in data["candidate_free_zones"]
    assert all(option["zone"] != "DSO Dtec" for option in data["package_options"])


@pytest.mark.asyncio
@pytest.mark.parametrize("industry", ["tech", "saas", "ai", "fintech", "blockchain"])
async def test_dtec_price_requires_activity_approval_and_desk_use(industry: str) -> None:
    data = (await tools.setup_advisor("Technology startup", 22000, industry=industry))["data"]
    assert "DSO Dtec" in data["candidate_free_zones"]
    assert "https://dtec.ae/faqs/" in data["source_urls"]
    warning = next(w for w in data["warnings"] if "Dtec" in w)
    assert "accepts your activity" in warning
    assert "36 hours per month" in warning


@pytest.mark.asyncio
async def test_difc_budget_counts_required_desk_and_registration() -> None:
    data = (await tools.setup_advisor(activity="AI tools", budget_aed=25000, industry="ai"))["data"]
    assert data["estimated_setup_cost_aed"]["min"] == 27911
    assert data["budget_assessment"]["indicative_shortfall_aed"] == 2911
    assert any("difc.com" in url for url in data["source_urls"])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("budget", "industry", "quota", "minimum"),
    [
        (13000, "consulting", 6, 23600),
        (20000, "saas", 3, 18050),
        (30000, "ai", 5, None),
    ],
)
async def test_quota_cost_consistent_with_free_zone_comparison(
    budget: int, industry: str, quota: int, minimum: int | None
) -> None:
    from mcp_dubai.biz.free_zones.tools import compare_free_zones

    data = (await tools.setup_advisor("Software", budget, industry=industry, visa_count=quota))[
        "data"
    ]
    assert data["estimated_setup_cost_aed"]["min"] == minimum
    if minimum is None:
        assert data["budget_assessment"]["indicative_shortfall_aed"] is None
        assert "DIFC Innovation Licence" not in data["candidate_free_zones"]
    else:
        assert data["budget_assessment"]["indicative_shortfall_aed"] == max(0, minimum - budget)
        zones = (await compare_free_zones(visa_count=quota, budget_aed=minimum))["data"][
            "free_zones"
        ]
        assert any(z["known_first_year_subtotal_aed"] == minimum for z in zones)
