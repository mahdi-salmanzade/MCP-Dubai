"""Phase 3b batch 3: ip_trademark, halal, createapps smoke tests."""

from __future__ import annotations

import pytest

from mcp_dubai.biz.createapps import tools as createapps_tools
from mcp_dubai.biz.halal import tools as halal_tools
from mcp_dubai.biz.ip_trademark import tools as ip_tools


class TestIpTrademark:
    @pytest.mark.asyncio
    async def test_trademark_registration_basic(self) -> None:
        result = await ip_tools.trademark_registration()
        data = result["data"]
        assert isinstance(data, dict)
        cost = data["estimated_total_aed"]
        assert isinstance(cost, dict)
        assert cost == {"min": 6500, "max": 6500}
        assert data["government_fee_breakdown_aed"]["regular_total"] == 6500
        assert data["examination_service_target_working_days"] == 20
        assert data["opposition_period_days"] == 30

    @pytest.mark.asyncio
    async def test_trademark_sme_discount(self) -> None:
        normal = await ip_tools.trademark_registration(is_sme=False)
        sme = await ip_tools.trademark_registration(is_sme=True)
        n = normal["data"]
        s = sme["data"]
        assert isinstance(n, dict)
        assert isinstance(s, dict)
        assert s["estimated_total_aed"]["min"] < n["estimated_total_aed"]["min"]
        assert s["sme_discount_applied_pct"] == 50

    @pytest.mark.asyncio
    async def test_trademark_expedited_adds_2250(self) -> None:
        result = await ip_tools.trademark_registration(expedited=True)
        data = result["data"]
        assert isinstance(data, dict)
        # AED 2,250 expedited examination replaces the AED 750 regular fee.
        assert data["estimated_total_aed"]["min"] == 8000
        assert data["expedited_examination_surcharge_aed"] == 1500
        assert data["expedited_examination"] is True

    @pytest.mark.asyncio
    async def test_authority_is_moet(self) -> None:
        result = await ip_tools.trademark_registration()
        data = result["data"]
        assert isinstance(data, dict)
        authority = data["authority"]
        assert isinstance(authority, dict)
        assert authority["short_name"] == "MOET"

    @pytest.mark.asyncio
    async def test_ip_protection_trademark(self) -> None:
        result = await ip_tools.ip_protection(ip_type="trademark")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["ip_type"] == "trademark"
        assert "fee_exemptions" not in data["details"]

    @pytest.mark.asyncio
    async def test_new_unitary_gcc_patent_filings_are_unavailable(self) -> None:
        result = await ip_tools.ip_protection(ip_type="patent")
        data = result["data"]
        assert isinstance(data, dict)
        gcc = data["details"]["gcc_patent"]
        assert gcc["new_unitary_gcc_applications_accepted"] is False
        assert gcc["unitary_filing_stopped_on"] == "2021-01-06"
        assert "UAE national route" in gcc["uae_filing_note"]
        assert ip_tools.KNOWLEDGE.full_review_date == "2026-12-29"

    @pytest.mark.parametrize("ip_type", ["patent", "industrial_design"])
    async def test_industrial_property_exemptions(self, ip_type: str) -> None:
        result = await ip_tools.ip_protection(ip_type=ip_type)
        assert result["success"] is True
        details = result["data"]["details"]
        exemptions = details["fee_exemptions"]
        assert exemptions["effective_from"] == "2026-09-14"
        assert exemptions["eligible_groups"] == ["Student inventors", "People of Determination"]
        assert "136-of-2026" in exemptions["source_urls"][0]
        if ip_type == "industrial_design":
            assert "drawings" in details["registration"]["documents"]
            assert details["locarno_agreement"]["in_force_from"] == "2026-10-06"

    @pytest.mark.asyncio
    async def test_ip_protection_invalid_type(self) -> None:
        result = await ip_tools.ip_protection(ip_type="design")
        assert result["success"] is False


class TestHalal:
    @pytest.mark.asyncio
    async def test_halal_certification_authority_is_moiat(self) -> None:
        result = await halal_tools.halal_certification()
        data = result["data"]
        assert isinstance(data, dict)
        authority = data["authority"]
        assert isinstance(authority, dict)
        assert authority["short_name"] == "MOIAT"
        assert "ESMA" in authority["absorbed"]

    @pytest.mark.asyncio
    async def test_halal_filter_by_product(self) -> None:
        result = await halal_tools.halal_certification(product_category="food")
        data = result["data"]
        assert isinstance(data, dict)
        products = data["products_requiring_certification"]
        assert isinstance(products, list)
        assert len(products) >= 1

    @pytest.mark.asyncio
    async def test_halal_standards_count(self) -> None:
        result = await halal_tools.halal_certification()
        data = result["data"]
        assert isinstance(data, dict)
        standards = data["standards"]
        assert isinstance(standards, list)
        assert len(standards) == 4  # 2055-1, 2055-2, 2055-4, UAE.S 993

    @pytest.mark.asyncio
    async def test_moiat_requirements_fees(self) -> None:
        result = await halal_tools.moiat_requirements()
        data = result["data"]
        assert isinstance(data, dict)
        hcb = data["hcb_registration"]
        assert isinstance(hcb, dict)
        assert hcb["total_aed"] == 2000


class TestCreateApps:
    @pytest.mark.asyncio
    async def test_championship_returns_prize_pool(self) -> None:
        result = await createapps_tools.createapps_championship()
        data = result["data"]
        assert isinstance(data, dict)
        championship = data["championship"]
        assert isinstance(championship, dict)
        assert championship["prize_pool_usd"] == 720000

    @pytest.mark.asyncio
    async def test_championship_4_categories(self) -> None:
        result = await createapps_tools.createapps_championship()
        data = result["data"]
        assert isinstance(data, dict)
        championship = data["championship"]
        assert isinstance(championship, dict)
        categories = championship["categories"]
        assert isinstance(categories, list)
        assert len(categories) == 4
        assert all("winner_prize_usd" not in cat for cat in categories)
        assert championship["previous_cycle_2025"]["winner_prize_usd_per_category"] == 150000
        record = data["initiative"]["track_record"]
        assert record["applications_total"] == 15564
        assert record["apps_launched_qualifier"] == "more_than"
        assert record["apps_launched"] == 140

    @pytest.mark.asyncio
    async def test_cycle_3_structured_timeline(self) -> None:
        result = await createapps_tools.createapps_championship()
        data = result["data"]
        assert isinstance(data, dict)
        championship = data["championship"]
        assert isinstance(championship, dict)
        key_dates = championship["cycle_3_timeline"]
        assert isinstance(key_dates, dict)
        assert key_dates["registration_close"] == "2025-12-28"
        assert key_dates["finalists_announced"] == "2026-04-14"
        assert key_dates["finals"] == "2026-10-07"

    @pytest.mark.asyncio
    async def test_cycle_3_concluded_with_winners(self) -> None:
        result = await createapps_tools.createapps_championship()
        data = result["data"]
        assert isinstance(data, dict)
        championship = data["championship"]
        assert isinstance(championship, dict)
        assert "concluded" in championship["cycle_status"].lower()
        assert championship["current_cycle"]["status"] == "concluded"
        results = championship["cycle_3_results"]
        assert results["finals_held_on"] == "2026-10-07"
        assert results["dubai_app_of_the_year"] == "POP by Kwelio"
        assert len(results["winners"]) == 4
        assert championship["current_cycle"]["registration_status"] == "closed"
        assert "next_cycle" not in championship
        assert "stale FAQ" in championship["official_page_consistency_note"]

    @pytest.mark.asyncio
    async def test_submission_guide_includes_evaluation_criteria(self) -> None:
        result = await createapps_tools.submission_guide()
        data = result["data"]
        assert isinstance(data, dict)
        guide = data["submission_guide"]
        assert isinstance(guide, dict)
        criteria = guide["evaluation_criteria"]
        assert isinstance(criteria, list)
        assert len(criteria) >= 3

    @pytest.mark.asyncio
    async def test_guide_links_to_successor_championship(self) -> None:
        result = await createapps_tools.submission_guide()
        data = result["data"]
        assert isinstance(data, dict)
        successor = next(
            p for p in data["all_programs"] if p["id"] == "create_ai_agents_championship"
        )
        assert data["submission_guide"]["application_url"] == successor["url"]
        assert successor["registration_close_official_page"] == "2026-12-28"
        assert successor["registration_status"] == "closed"
        assert successor["submission_window"]["end"] == "2027-01-04"
        assert successor["indicative_timeline"]["tech_accelerator_starts"] == "2027-01"
        assert "fully functional" in successor["grand_final_requirement"]


class TestKnowledgeRegistration:
    def test_three_features_register(self) -> None:
        import importlib

        from mcp_dubai._shared.knowledge import get_knowledge_registry
        from mcp_dubai.biz.createapps import tools as ct
        from mcp_dubai.biz.halal import tools as ht
        from mcp_dubai.biz.ip_trademark import tools as it

        importlib.reload(it)
        importlib.reload(ht)
        importlib.reload(ct)

        registry = get_knowledge_registry()
        assert registry.get("ip_trademark") is not None
        assert registry.get("halal") is not None
        assert registry.get("createapps") is not None
