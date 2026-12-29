"""Tests for the free_zones biz/* feature."""

from __future__ import annotations

import pytest

from mcp_dubai.biz.free_zones import tools


class TestListFreeZones:
    @pytest.mark.asyncio
    async def test_returns_all_free_zones(self) -> None:
        result = await tools.list_free_zones()
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] >= 10
        free_zones = data["free_zones"]
        assert isinstance(free_zones, list)
        ids = {fz["id"] for fz in free_zones}
        assert "ifza" in ids
        assert "dmcc" in ids
        assert "difc_innovation" in ids
        assert "jafza" in ids
        assert all(fz["source_urls"] for fz in free_zones)


class TestFreeZoneDetails:
    @pytest.mark.asyncio
    async def test_lookup_by_id(self) -> None:
        result = await tools.free_zone_details("dmcc")
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert data["id"] == "dmcc"
        assert data["name"] == "DMCC"

    @pytest.mark.asyncio
    async def test_difc_innovation_includes_restrictions(self) -> None:
        result = await tools.free_zone_details("difc_innovation")
        data = result["data"]
        assert isinstance(data, dict)
        restrictions = data["restrictions"]
        assert isinstance(restrictions, list)
        assert any("DFSA" in r for r in restrictions)
        assert any("crypto" in r.lower() for r in restrictions)
        license_ = data["license"]
        assert isinstance(license_, dict)
        assert license_["renewal_usd"] == 12000
        assert "DIFC-CS-GL-12 Rev.06" in str(license_["subsidy_notes"])
        assert data["visas"]["max"] == 4  # type: ignore[index]

    @pytest.mark.asyncio
    async def test_unknown_id_returns_error(self) -> None:
        result = await tools.free_zone_details("nonexistent_zone")
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_empty_id_returns_error(self) -> None:
        result = await tools.free_zone_details("")
        assert result["success"] is False


class TestCompareFreeZones:
    @pytest.mark.asyncio
    async def test_budget_filter(self) -> None:
        result = await tools.compare_free_zones(budget_aed=15000, limit=10)
        data = result["data"]
        assert isinstance(data, dict)
        free_zones = data["free_zones"]
        assert isinstance(free_zones, list)
        for fz in free_zones:
            cost = fz["initial_license_aed"]
            assert cost is not None and 0 < cost <= 15000
            assert fz["price_requires_quote"] is False

    @pytest.mark.asyncio
    async def test_zero_budget_does_not_treat_unknown_prices_as_free(self) -> None:
        result = await tools.compare_free_zones(budget_aed=0, limit=20)
        assert result["data"]["free_zones"] == []
        result = await tools.list_free_zones()
        dtec = next(z for z in result["data"]["free_zones"] if z["id"] == "dso_dtec")
        assert dtec["initial_license_aed"] == 18000

    @pytest.mark.asyncio
    async def test_free_text_activity_does_not_exclude_suitable_zones(self) -> None:
        result = await tools.compare_free_zones(activity="software development", limit=20)
        assert any(z["id"] == "ifza" for z in result["data"]["free_zones"])

    @pytest.mark.asyncio
    async def test_negative_budget_fails(self) -> None:
        assert (await tools.compare_free_zones(budget_aed=-1))["success"] is False

    @pytest.mark.asyncio
    async def test_no_budget_returns_all_within_limit(self) -> None:
        result = await tools.compare_free_zones(limit=20)
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] >= 5

    @pytest.mark.asyncio
    async def test_needs_physical_office_filter(self) -> None:
        result = await tools.compare_free_zones(needs_physical_office=True, limit=20)
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] >= 1

    @pytest.mark.asyncio
    async def test_sector_filter(self) -> None:
        result = await tools.compare_free_zones(sector="tech", limit=20)
        data = result["data"]
        assert isinstance(data, dict)
        free_zones = data["free_zones"]
        assert isinstance(free_zones, list)
        assert len(free_zones) >= 1

    @pytest.mark.asyncio
    async def test_results_ranked_by_cost(self) -> None:
        result = await tools.compare_free_zones(limit=5)
        data = result["data"]
        assert isinstance(data, dict)
        free_zones = data["free_zones"]
        assert isinstance(free_zones, list)
        # The cheapest options (IFZA, Meydan) should be in the top 5.
        names = {fz["name"] for fz in free_zones}
        assert "IFZA" in names or "Meydan Free Zone" in names

    @pytest.mark.asyncio
    async def test_invalid_visa_count_returns_error(self) -> None:
        result = await tools.compare_free_zones(visa_count=-1)
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_invalid_limit_returns_error(self) -> None:
        result = await tools.compare_free_zones(limit=100)
        assert result["success"] is False


class TestFreezoneToMainland:
    @pytest.mark.asyncio
    async def test_list_free_zones_surfaces_mainland_permit_block(self) -> None:
        result = await tools.list_free_zones()
        data = result["data"]
        assert isinstance(data, dict)
        mainland = data["freezone_to_mainland"]
        assert isinstance(mainland, dict)
        assert mainland["legislation"] == "Dubai Executive Council Resolution No. 11 of 2025"
        assert mainland["regularisation_deadline"] == "2026-03-21"
        assert "Director General may grant one extension" in mainland["regularisation_status"]
        assert any("OGD-2025-707.pdf" in url for url in mainland["source_urls"])
        permit_types = mainland["permit_types"]
        assert isinstance(permit_types, list)
        fees = {p["type"]: p["fee_aed"] for p in permit_types}
        # Article 12 sets AED 10,000 only for a branch operating out of the free
        # zone; the in-Emirate branch licence fee is left to applicable legislation.
        assert fees["remote_branch_licence"] == 10000
        assert fees["branch_licence"] is None
        assert fees["temporary_permit"] == 5000
        assert "Invest in Dubai" in str(mainland["apply_via"])

    @pytest.mark.asyncio
    async def test_list_free_zones_surfaces_2026_developments(self) -> None:
        result = await tools.list_free_zones()
        data = result["data"]
        assert isinstance(data, dict)
        developments = data["developments_2026"]
        assert isinstance(developments, list)
        ids = {d["id"] for d in developments}
        assert "dso_district_io" in ids
        assert "dmcc_26000_members_tether" in ids
        # The zone markets assistance, but approval belongs to the bank.
        meydan = next(d for d in developments if d["id"] == "meydan_remote_setup")
        assert "final decision" in meydan["caveat"]
        # Announcement dates differ from commencement.
        for law_id in ("financial_free_zones_decree_law", "non_financial_free_zones_common_law"):
            law = next(d for d in developments if d["id"] == law_id)
            assert law["effective_date"] == "2027-01-01"
            assert any("wam.ae" in url for url in law["source_urls"])

    @pytest.mark.asyncio
    async def test_developments_do_not_add_zone_matrix_entries(self) -> None:
        result = await tools.list_free_zones()
        data = result["data"]
        assert isinstance(data, dict)
        zone_ids = {fz["id"] for fz in data["free_zones"]}
        assert "al_selmiyyah_defence_fz" not in zone_ids


class TestListOffshore:
    @pytest.mark.asyncio
    async def test_returns_offshore_options(self) -> None:
        result = await tools.list_offshore()
        data = result["data"]
        assert isinstance(data, dict)
        offshore = data["offshore"]
        assert isinstance(offshore, list)
        ids = {o["id"] for o in offshore}
        assert "rak_icc" in ids
        assert "jafza_offshore" in ids
        assert all(o["source_urls"] for o in offshore)


class TestKnowledgeMetadata:
    @pytest.mark.asyncio
    async def test_envelope_includes_knowledge(self) -> None:
        result = await tools.list_free_zones()
        knowledge = result["knowledge"]
        assert isinstance(knowledge, dict)
        assert knowledge["knowledge_date"] == "2026-12-29"
        assert knowledge["full_review_date"] == "2026-12-29"
        assert knowledge["previous_knowledge_date"] == "2026-12-21"
        assert "Federal Decree-Laws 6 and 17" in knowledge["last_refresh_scope"]
        assert knowledge["volatility"] == "high"


class TestDiscovery:
    def test_tools_registered(self) -> None:
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.biz.free_zones import server as fz_server

        importlib.reload(fz_server)
        names = {t.name for t in get_tool_discovery().get_by_feature("free_zones")}
        assert names == {
            "list_free_zones",
            "free_zone_details",
            "compare_free_zones",
            "list_offshore",
        }


@pytest.mark.asyncio
async def test_costs_follow_quota_and_published_terms() -> None:
    async def choices(budget: int, visas: int) -> dict:
        result = await tools.compare_free_zones(budget_aed=budget, visa_count=visas, limit=20)
        return {z["id"]: z for z in result["data"]["free_zones"]}

    assert await choices(12500, 1) == {}
    assert set(await choices(12500, 0)) == {"meydan"}
    assert "dso_dtec" not in await choices(18000, 3)
    assert (await choices(24200, 3))["dso_dtec"]["package"] == "Fixed desk"
    assert "dmcc" not in await choices(35484, 2)
    assert (await choices(43780, 3))["dmcc"]["package"] == "Jump Start"
    assert "dmcc" not in await choices(999999, 4)
    assert "difc_innovation" not in await choices(25000, 1)
    assert "ifza" not in await choices(999999, 1)
    assert (await choices(30000, 1))["difc_innovation"]["known_first_year_subtotal_aed"] == 27911


@pytest.mark.asyncio
async def test_dtec_requirements_and_funding_terms_agree() -> None:
    from mcp_dubai.biz._data.loader import load_data_file

    zone = (await tools.free_zone_details("dso_dtec"))["data"]
    funding = load_data_file("funding.json")
    campus = next(item for item in funding["accelerators"] if item["id"] == "dtec")
    for record in (zone, campus):
        assert "https://dtec.ae/faqs/" in record["source_urls"]
        assert "https://dtec.ae/coworking/" in record["source_urls"]
    terms = " ".join(zone["restrictions"])
    comparison = await tools.compare_free_zones(sector="tech", visa_count=2, budget_aed=18000)
    match = next(x for x in comparison["data"]["free_zones"] if x["id"] == "dso_dtec")
    assert match["restrictions"] == zone["restrictions"]
    assert "innovative technology" in terms
    assert "36 hours per month" in terms
    assert "cancel the licence and lease" in terms
    assert "subsidy ends after five years" in terms
    fees = campus["pricing_snapshot"]
    assert {p["name"]: p["initial_aed"] for p in zone["license"]["packages"]} == {
        "Flexi desk": fees["flexi_desk_aed_year_1"],
        "Fixed desk": fees["fixed_desk_aed_year_1"],
    }


@pytest.mark.asyncio
async def test_dmcc_cutoffs_do_not_change_standard_price(monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import date

    for day, first, second in [
        ("2026-12-31", False, False),
        ("2027-01-01", True, False),
        ("2027-03-01", True, True),
    ]:
        monkeypatch.setattr(tools, "uae_today", lambda day=day: date.fromisoformat(day))
        licence = (await tools.free_zone_details("dmcc"))["data"]["license"]
        assert licence["initial_aed"] == 35484
        assert licence["promotion"]["first_stage_deadline_passed"] is first
        assert licence["promotion"]["second_stage_deadline_passed"] is second
