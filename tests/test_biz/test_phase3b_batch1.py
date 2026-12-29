"""Phase 3b batch 1: compliance, funding, gov_portals smoke tests."""

from __future__ import annotations

from datetime import date

import pytest

from mcp_dubai.biz.compliance import tools as compliance_tools
from mcp_dubai.biz.funding import tools as funding_tools
from mcp_dubai.biz.gov_portals import tools as gov_portals_tools


class TestCompliance:
    @pytest.mark.asyncio
    async def test_aml_real_estate_is_dnfbp(self) -> None:
        result = await compliance_tools.aml_requirements(business_category="real_estate")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["is_dnfbp"] is True
        assert any("goAML" in step for step in data["next_steps"])  # type: ignore[union-attr]

    @pytest.mark.asyncio
    async def test_aml_general_is_not_dnfbp(self) -> None:
        result = await compliance_tools.aml_requirements()
        data = result["data"]
        assert isinstance(data, dict)
        assert data["is_dnfbp"] is False

    @pytest.mark.asyncio
    async def test_aml_law_is_fdl_10_of_2025(self) -> None:
        result = await compliance_tools.aml_requirements()
        data = result["data"]
        assert isinstance(data, dict)
        assert data["law"] == "Federal Decree-Law 10 of 2025"
        assert data["law_in_force_since"] == "2025-10-14"
        previous = data["previous_law"]
        assert isinstance(previous, dict)
        assert previous["law"] == "Federal Decree-Law 20 of 2018"
        fines = data["fines_aed"]
        assert isinstance(fines, dict)
        assert fines["legal_persons_minimum"] == 5_000_000
        assert fines["legal_persons_maximum"] == 100_000_000
        assert any(
            "Tax evasion" in change
            for change in data["key_changes_2025"]  # type: ignore[union-attr]
        )

    @pytest.mark.asyncio
    async def test_emiratisation_50_plus_band(self) -> None:
        result = await compliance_tools.emiratisation_requirements(employee_count=120)
        data = result["data"]
        assert isinstance(data, dict)
        assert data["applicable_band"] == "firms_50_plus"
        band = data["firms_50_plus"]
        assert isinstance(band, dict)
        assert band["h1_2026_deadline"] == "2026-06-30"
        charge = band["non_compliance_charge"]
        assert isinstance(charge, dict)
        assert charge["monthly_charge_aed_per_position"] == 10_000
        assert charge["charged_from"] == "2026-07-01"

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("today", "expected"),
        [
            (date(2026, 12, 31), "The next deadline is 2026-12-31."),
            (date(2027, 1, 1), "The last recorded deadline, 2026-12-31, has also passed."),
        ],
    )
    async def test_emiratisation_deadline_note_follows_the_date(
        self, monkeypatch: pytest.MonkeyPatch, today: date, expected: str
    ) -> None:
        monkeypatch.setattr(compliance_tools, "uae_today", lambda: today)
        result = await compliance_tools.emiratisation_requirements(employee_count=120)
        data = result["data"]
        assert isinstance(data, dict)
        assert expected in str(data["band_note"])
        assert "equally" in data["firms_50_plus"]["private_healthcare_split"]["rule"]

    @pytest.mark.asyncio
    async def test_emiratisation_20_49_band(self) -> None:
        result = await compliance_tools.emiratisation_requirements(employee_count=30)
        data = result["data"]
        assert isinstance(data, dict)
        assert data["applicable_band"] == "firms_20_to_49"
        band = data["firms_20_to_49"]
        assert isinstance(band, dict)
        assert band["non_compliance_charge"]["shortfall_2025_aed"] == 108_000  # type: ignore[index]

    @pytest.mark.asyncio
    async def test_emiratisation_no_count_returns_all_bands(self) -> None:
        result = await compliance_tools.emiratisation_requirements()
        data = result["data"]
        assert isinstance(data, dict)
        assert data["applicable_band"] is None
        assert "firms_50_plus" in data
        assert "firms_20_to_49" in data
        assert data["regulator"] == "Ministry of Human Resources and Emiratisation (MOHRE)"

    @pytest.mark.asyncio
    async def test_emiratisation_negative_count_fails(self) -> None:
        result = await compliance_tools.emiratisation_requirements(employee_count=-1)
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_ubo_filing_25pct_threshold(self) -> None:
        result = await compliance_tools.ubo_filing_guide()
        data = result["data"]
        assert isinstance(data, dict)
        assert data["threshold_pct"] == 25
        assert data["update_window_days"] == 15

    @pytest.mark.asyncio
    async def test_pdpl_uae_federal(self) -> None:
        result = await compliance_tools.pdpl_compliance(jurisdiction="uae_federal")
        data = result["data"]
        assert isinstance(data, dict)
        assert "Federal Decree-Law 45 of 2021" in str(data.get("law", ""))

    @pytest.mark.asyncio
    async def test_pdpl_invalid_jurisdiction(self) -> None:
        result = await compliance_tools.pdpl_compliance(jurisdiction="mars")
        assert result["success"] is False


class TestFunding:
    @pytest.mark.asyncio
    async def test_accelerator_search_no_filter(self) -> None:
        result = await funding_tools.accelerator_search()
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] >= 5
        ids = {a["id"] for a in data["accelerators"]}  # type: ignore[union-attr]
        assert "in5" in ids
        assert "hub71" in ids

    @pytest.mark.asyncio
    async def test_accelerator_search_free_only_requires_explicit_free_status(self) -> None:
        result = await funding_tools.accelerator_search(free_only=True)
        data = result["data"]
        assert isinstance(data, dict)
        accelerators = data["accelerators"]
        assert isinstance(accelerators, list)
        ids = {a["id"] for a in accelerators}
        assert "astrolabs" not in ids
        assert "in5" not in ids
        assert "hub71" not in ids
        assert ids == {"sheraa"}
        assert all(a.get("is_free") is True for a in accelerators)
        assert "unknown" in str(data["free_only_semantics"])

    @pytest.mark.asyncio
    async def test_accelerator_search_by_sector(self) -> None:
        result = await funding_tools.accelerator_search(sector="fintech")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] >= 1

    @pytest.mark.asyncio
    async def test_vc_list_filters_by_stage(self) -> None:
        result = await funding_tools.vc_list(stage="seed")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] >= 1

    @pytest.mark.asyncio
    async def test_vc_list_includes_excluded_section(self) -> None:
        result = await funding_tools.vc_list()
        data = result["data"]
        assert isinstance(data, dict)
        excluded = data["excluded_with_reason"]
        assert isinstance(excluded, list)
        names = {e["name"] for e in excluded}
        assert "Cypress Growth Capital" in names

    @pytest.mark.asyncio
    async def test_vc_list_invalid_stage(self) -> None:
        result = await funding_tools.vc_list(stage="series_z")
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_grant_programs_includes_mbrif_warning(self) -> None:
        result = await funding_tools.grant_programs()
        data = result["data"]
        assert isinstance(data, dict)
        assert "MBRIF" in str(data["warning"])
        assert "no direct funding" in str(data["warning"])
        assert data["count"] >= 3

    @pytest.mark.asyncio
    async def test_current_hub71_and_in5_records(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(funding_tools, "uae_today", lambda: date(2026, 12, 29))
        result = await funding_tools.accelerator_search()
        data = result["data"]
        assert isinstance(data, dict)
        accelerators = {a["id"]: a for a in data["accelerators"]}  # type: ignore[union-attr]
        in5 = accelerators["in5"]
        hub71 = accelerators["hub71"]
        assert in5["application_url"] == "https://infive.ae/"
        assert in5["is_free"] is False
        assert "in5 Science" in in5["sub_programs"]
        assert hub71["application_url"].endswith("/access-programme/apply")
        assert hub71["current_cohort"]["application_deadline"] == "2027-02"
        assert hub71["current_cohort"]["application_deadline_precision"] == "month"
        assert hub71["current_cohort"]["programme_starts"] == "2027-09"
        assert hub71["previous_cohort"]["application_deadline_status"] == "deadline_passed"
        assert hub71["current_cohort"]["application_deadline_status"] == "open"
        assert hub71["current_cohort"]["post_deadline_applications_open"] is True

        excluded = {item["name"] for item in data["excluded_with_reason"]}
        assert {"AREA 2071", "AstroLabs"}.issubset(excluded)
        difc = accelerators["difc_innovation_hub"]["pricing_snapshot"]
        assert difc["registration_fee_usd"] == 100
        assert difc["flexi_desk_usd_per_month_excluding_vat"] == 500
        assert difc["innovation_licence_usd_per_year"] == 1500

    @pytest.mark.parametrize(
        ("month", "status"), [(2, "check_deadline"), (3, "deadline_passed"), (1, "open")]
    )
    async def test_hub71_month_only_deadline(
        self, month: int, status: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(funding_tools, "uae_today", lambda: date(2027, month, 1))
        data = (await funding_tools.accelerator_search(location="Abu Dhabi"))["data"]
        assert isinstance(data, dict)
        cohort = data["accelerators"][0]["current_cohort"]
        assert cohort["application_deadline_status"] == status
        assert cohort["application_deadline"] == "2027-02"

    @pytest.mark.asyncio
    async def test_mbrif_and_dfdf_are_correctly_characterized(self) -> None:
        result = await funding_tools.grant_programs()
        data = result["data"]
        assert isinstance(data, dict)
        grants = {g["id"]: g for g in data["grants"]}  # type: ignore[union-attr]
        mbrif = grants["mbrif"]
        dfdf = grants["dfdf"]
        assert mbrif["programs"]["innovation_accelerator"]["direct_funding"] is False
        assert mbrif["programs"]["guarantee_scheme"]["direct_lender"] is False
        assert mbrif["latest_cohort_snapshot"]["cohort"] == 12
        assert dfdf["fund_size_aed"] == 1_000_000_000
        assert dfdf["latest_dated_report_snapshot"]["total_investments"] == 30
        assert dfdf["latest_dated_report_snapshot"]["publication_date"] == "2026-07-20"
        listing = dfdf["current_portfolio_listing_snapshot"]
        assert listing["listed_entities"] == 41
        assert listing["direct_investments"] + listing["fund_of_funds"] == 41
        assert listing["fund_of_funds"] == 19
        assert dfdf["homepage_snapshot"]["fund_of_funds"] == 20
        assert dfdf["red_glass_ventures"]["commitment_amount_usd"] is None
        assert listing["verified_as_of"] == "2026-12-29"
        assert "commitments_aed" not in dfdf
        assert dfdf["url"] == "https://dfdf.vc/"

    @pytest.mark.asyncio
    async def test_grant_programs_rejects_unknown_type(self) -> None:
        result = await funding_tools.grant_programs(grant_type="loan_grant")
        assert result["success"] is False
        assert "business_loans_and_nonfinancial_support" in str(result["error"])

    async def test_khalifa_legacy_filter_does_not_promise_free_financing(self) -> None:
        key = "business_loans_and_nonfinancial_support"
        for lookup in (key, "interest_free_" + key):
            data = (await funding_tools.grant_programs(lookup))["data"]
            assert isinstance(data, dict)
            assert data["count"] == 1
            fund = data["grants"][0]
            assert fund["id"] == "khalifa_fund"
            assert fund["type"] == key
            assert fund["interest_rate_verified"] is False
            assert "interest-free" not in fund["funding_type"]

    @pytest.mark.asyncio
    async def test_repaired_vc_urls_and_knowledge_date(self) -> None:
        result = await funding_tools.vc_list()
        data = result["data"]
        assert isinstance(data, dict)
        vcs = {v["id"]: v for v in data["vcs"]}  # type: ignore[union-attr]
        assert vcs["wamda_capital"]["url"] == "https://wamdacapital.com/"
        assert vcs["shorooq"]["url"] == "https://www.shorooq.com/"
        assert funding_tools.KNOWLEDGE.knowledge_date == "2026-12-29"
        assert funding_tools.KNOWLEDGE.full_review_date == "2026-12-29"
        assert "Cohort 21" in str(funding_tools.KNOWLEDGE.last_refresh_scope)


class TestGovPortals:
    @pytest.mark.asyncio
    async def test_portal_lookup_uae_pass(self) -> None:
        result = await gov_portals_tools.portal_guide(portal_id="uae_pass")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["developer_api"] is True
        assert data["auth_protocol"] == "OAuth 2.0 / OpenID Connect"

    @pytest.mark.asyncio
    async def test_portal_lookup_emaratax(self) -> None:
        result = await gov_portals_tools.portal_guide(portal_id="emaratax")
        data = result["data"]
        assert isinstance(data, dict)
        assert "FTA" in str(data.get("operator", ""))

    @pytest.mark.asyncio
    async def test_portal_keyword_search(self) -> None:
        result = await gov_portals_tools.portal_guide(keyword="immigration")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] >= 2

    @pytest.mark.asyncio
    async def test_portal_no_filter_lists_all_with_disambiguation(self) -> None:
        result = await gov_portals_tools.portal_guide()
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] >= 10
        disambig = data["disambiguation"]
        assert isinstance(disambig, list)
        names = {d["name"] for d in disambig}
        assert "Sahel app" in names

    @pytest.mark.asyncio
    async def test_portal_unknown_id(self) -> None:
        result = await gov_portals_tools.portal_guide(portal_id="not_a_portal")
        assert result["success"] is False


class TestKnowledgeRegistration:
    def test_three_features_register(self) -> None:
        import importlib

        from mcp_dubai._shared.knowledge import get_knowledge_registry
        from mcp_dubai.biz.compliance import tools as ct
        from mcp_dubai.biz.funding import tools as ft
        from mcp_dubai.biz.gov_portals import tools as gt

        importlib.reload(ct)
        importlib.reload(ft)
        importlib.reload(gt)

        registry = get_knowledge_registry()
        assert registry.get("compliance") is not None
        assert registry.get("funding") is not None
        assert registry.get("gov_portals") is not None
