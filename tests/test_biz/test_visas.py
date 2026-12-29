"""Tests for the visas biz/* feature."""

from __future__ import annotations

import pytest

from mcp_dubai.biz.visas import tools


class TestListVisaTypes:
    @pytest.mark.asyncio
    async def test_returns_all_visa_types(self) -> None:
        result = await tools.list_visa_types()
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] >= 10
        ids = {v["id"] for v in data["visas"]}  # type: ignore[union-attr, index]
        assert "investor_partner" in ids
        assert "golden_specialized_talent" in ids
        assert "green_freelancer" in ids
        assert "green_skilled_employee" in ids
        assert "property_investor_2yr" in ids
        assert "visa_on_arrival" in ids


class TestVisaDetails:
    @pytest.mark.asyncio
    async def test_icp_arrival_distinguishes_visas_from_residence_permits(self) -> None:
        data = (await tools.visa_details("visa_on_arrival"))["data"]
        assert isinstance(data, dict)
        assert "valid residence permit" in " ".join(data["eligibility"])
        assert data["smart_services_fee_aed"] == 100
        assert "dubai_medical_fitness" not in data

    @pytest.mark.asyncio
    async def test_medical_fitness_package_and_levies(self) -> None:
        data = (await tools.visa_details("employment"))["data"]
        assert isinstance(data, dict)
        fitness = data["dubai_medical_fitness"]
        assert fitness["effective_from"] == "2026-11-30"
        assert fitness["package_aed"]["standard_24_hours"] == 250
        assert fitness["additional_aed"]["knowledge_and_innovation_total"] == 20

    @pytest.mark.asyncio
    async def test_green_partner_route_for_five_year_investor(self) -> None:
        data = (await tools.visa_recommend("investor", duration_years_min=5))["data"]
        assert isinstance(data, dict)
        ids = {c["id"] for c in data["candidates"]}
        assert "green_investor_partner" in ids
        assert "investor_partner" not in ids

    @pytest.mark.asyncio
    async def test_retirement_sources_disagree_on_age_and_assets(self) -> None:
        data = (await tools.visa_details("retirement"))["data"]
        assert isinstance(data, dict)
        assert "Article 51" in data["eligibility"][0]
        assert "Official sources conflict" in data["eligibility_note"]

    @pytest.mark.asyncio
    async def test_tourist_visa_current_channel_and_fees(self) -> None:
        data = (await tools.visa_details("tourist_30"))["data"]
        assert isinstance(data, dict)
        assert data["issuance_fee_incl_vat_aed"] == 210
        assert data["cost_aed_max"] == 730
        assert "forthcoming" in data["channel_note"]
        assert any("insurance" in doc for doc in data["documents"])

    @pytest.mark.asyncio
    async def test_lookup_green_skilled(self) -> None:
        result = await tools.visa_details("green_skilled_employee")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["id"] == "green_skilled_employee"
        eligibility = data["eligibility"]
        assert isinstance(eligibility, list)
        assert any("AED 15,000" in e for e in eligibility)

    @pytest.mark.asyncio
    async def test_green_freelancer_360k_two_year_rule(self) -> None:
        result = await tools.visa_details("green_freelancer")
        data = result["data"]
        assert isinstance(data, dict)
        eligibility = data["eligibility"]
        assert isinstance(eligibility, list)
        assert any("360,000" in e and "two years" in e for e in eligibility)

    @pytest.mark.asyncio
    async def test_golden_specialized_talent_30k_rule(self) -> None:
        result = await tools.visa_details("golden_specialized_talent")
        data = result["data"]
        assert isinstance(data, dict)
        eligibility = data["eligibility"]
        assert isinstance(eligibility, list)
        assert any("30,000" in e and "6 months" in e for e in eligibility)
        assert any("nomination" in e for e in eligibility)
        assert all("24 months" not in e for e in eligibility)

    @pytest.mark.asyncio
    async def test_entrepreneur_discloses_article_10_and_dubai_evidence(self) -> None:
        data = (await tools.visa_details("golden_entrepreneur"))["data"]
        assert isinstance(data, dict)
        criteria = " ".join(data["eligibility"])
        assert "one of three alternatives" in criteria
        assert "accredited business incubator" in criteria
        assert "Dubai Future Foundation" in criteria
        assert "health coverage" in criteria
        assert "Arabic" in data["jurisdiction_note"]
        assert any("/ar/legislations/1601/download#page=32" in s for s in data["source_urls"])
        assert any("/en/legislations/1601/download#page=39" in s for s in data["source_urls"])

    @pytest.mark.asyncio
    async def test_property_investor_2yr_july_2026_rules(self) -> None:
        result = await tools.visa_details("property_investor_2yr")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["id"] == "property_investor_2yr"
        assert data["duration_years"] == 2
        eligibility = data["eligibility"]
        assert isinstance(eligibility, list)
        assert any("fully owned" in e for e in eligibility)
        assert any("10,000" in e and "solvency" in e for e in eligibility)
        assert "400,000" in data["change_note"]
        # No formal decree: thresholds flagged as subject to confirmation.
        change_note = data["change_note"]
        assert isinstance(change_note, str)
        assert "subject to confirmation" in change_note
        # GDRFA single-channel process note (GDRFA-DLD MoU of 11 April 2026).
        process_note = data["process_note"]
        assert isinstance(process_note, str)
        assert "GDRFA" in process_note

    @pytest.mark.asyncio
    async def test_golden_real_estate_offplan_note_is_caveated(self) -> None:
        result = await tools.visa_details("golden_investor_real_estate")
        data = result["data"]
        assert isinstance(data, dict)
        eligibility = data["eligibility"]
        assert isinstance(eligibility, list)
        assert any("AED 2 million" in e for e in eligibility)
        # The Oqood / 50% payment rule removal must stay flagged, not stated as fact.
        note = data["unverified_note"]
        assert isinstance(note, str)
        assert "UNCONFIRMED" in note
        assert "Oqood" in note
        assert "GDRFA" in str(data["process_note"])

    @pytest.mark.asyncio
    async def test_visa_on_arrival_2026_expansion(self) -> None:
        result = await tools.visa_details("visa_on_arrival")
        data = result["data"]
        assert isinstance(data, dict)
        eligibility = data["eligibility"]
        assert isinstance(eligibility, list)
        expansion = [e for e in eligibility if "25 June 2026" in e]
        assert len(expansion) == 1
        for nationality in (
            "Indonesia",
            "Vietnam",
            "Thailand",
            "Philippines",
            "Kenya",
            "South Africa",
        ):
            assert nationality in expansion[0]
        assert data["cost_aed_min"] == 100
        assert data["cost_aed_max"] == 250
        assert data["overstay_fine_aed_per_day"] == 50

    @pytest.mark.asyncio
    async def test_employment_visa_mohre_and_ai_screening_notes(self) -> None:
        result = await tools.visa_details("employment")
        data = result["data"]
        assert isinstance(data, dict)
        work_permit_note = data["work_permit_system_note"]
        assert isinstance(work_permit_note, str)
        assert "13 permit types" in work_permit_note
        ai_note = data["ai_screening_note"]
        assert isinstance(ai_note, str)
        assert "May 2026" in ai_note

    @pytest.mark.asyncio
    async def test_virtual_working_uses_published_evidence_and_entry_fees(self) -> None:
        result = await tools.visa_details("virtual_working")
        data = result["data"]
        assert isinstance(data, dict)
        eligibility = data["eligibility"]
        assert isinstance(eligibility, list)
        assert "does not specify" in data["income_evidence_note"]
        assert data["cost_aed_min"] == 210
        assert "entry visa" in data["cost_notes"]
        # Income floor stays at the officially published USD 3,500.
        assert any("USD 3,500" in e for e in eligibility)
        # Higher-threshold claims stay flagged as unconfirmed.
        note = data["unverified_note"]
        assert isinstance(note, str)
        assert "UNCONFIRMED" in note

    @pytest.mark.asyncio
    async def test_unknown_id_returns_error(self) -> None:
        result = await tools.visa_details("not_a_visa")
        assert result["success"] is False


class TestVisaRecommend:
    @pytest.mark.asyncio
    async def test_founder_with_license(self) -> None:
        result = await tools.visa_recommend(profile="founder", has_uae_trade_license=True)
        data = result["data"]
        assert isinstance(data, dict)
        candidates = data["candidates"]
        assert isinstance(candidates, list)
        ids = {c["id"] for c in candidates}
        assert "investor_partner" in ids
        why = next(c["why"] for c in candidates if c["id"] == "golden_entrepreneur")
        assert "approved venture idea or" in why
        assert "Dubai Future Foundation" in why

    @pytest.mark.asyncio
    async def test_high_salary_founder_gets_golden(self) -> None:
        result = await tools.visa_recommend(
            profile="founder",
            monthly_salary_aed=35000,
            has_uae_trade_license=True,
        )
        data = result["data"]
        assert isinstance(data, dict)
        candidates = data["candidates"]
        assert isinstance(candidates, list)
        ids = {c["id"] for c in candidates}
        assert "golden_specialized_talent" in ids

    @pytest.mark.asyncio
    async def test_employee_15k_salary_gets_green(self) -> None:
        result = await tools.visa_recommend(
            profile="salaried_employee",
            monthly_salary_aed=15000,
            has_uae_employer=True,
        )
        data = result["data"]
        assert isinstance(data, dict)
        candidates = data["candidates"]
        assert isinstance(candidates, list)
        ids = {c["id"] for c in candidates}
        assert "green_skilled_employee" in ids
        assert "employment" in ids

    @pytest.mark.asyncio
    async def test_freelancer_recommendations(self) -> None:
        result = await tools.visa_recommend(profile="freelancer", annual_income_aed=400000)
        data = result["data"]
        assert isinstance(data, dict)
        candidates = data["candidates"]
        assert isinstance(candidates, list)
        ids = {c["id"] for c in candidates}
        assert "freelance_permit" in ids
        assert "green_freelancer" in ids

    @pytest.mark.asyncio
    async def test_freelancer_below_green_visa_threshold(self) -> None:
        """AED 360,000 is required in EACH of the prior two years, not cumulative."""
        result = await tools.visa_recommend(profile="freelancer", annual_income_aed=200000)
        data = result["data"]
        assert isinstance(data, dict)
        candidates = data["candidates"]
        assert isinstance(candidates, list)
        ids = {c["id"] for c in candidates}
        assert "freelance_permit" in ids
        assert "green_freelancer" not in ids

    @pytest.mark.asyncio
    async def test_remote_worker_aed_usd_conversion_not_inverted(self) -> None:
        """AED 1,000/month is USD ~272 and must NOT clear the USD 3,500 floor."""
        low = await tools.visa_recommend(profile="remote_worker", monthly_salary_aed=1000)
        low_data = low["data"]
        assert isinstance(low_data, dict)
        low_candidates = low_data["candidates"]
        assert isinstance(low_candidates, list)
        assert low_candidates == []
        assert "below" in low_data["warnings"][0]

        high = await tools.visa_recommend(profile="remote_worker", monthly_salary_aed=20000)
        high_data = high["data"]
        assert isinstance(high_data, dict)
        high_candidates = high_data["candidates"]
        assert isinstance(high_candidates, list)
        assert any("meets" in c["why"].lower() for c in high_candidates)

    @pytest.mark.asyncio
    async def test_real_estate_investor(self) -> None:
        result = await tools.visa_recommend(profile="real_estate_investor")
        data = result["data"]
        assert isinstance(data, dict)
        candidates = data["candidates"]
        assert isinstance(candidates, list)
        ids = {c["id"] for c in candidates}
        assert "golden_investor_real_estate" in ids
        assert "property_investor_2yr" in ids

    @pytest.mark.asyncio
    async def test_retiree_under_55(self) -> None:
        result = await tools.visa_recommend(profile="retiree", age=50)
        data = result["data"]
        assert isinstance(data, dict)
        warnings = data["warnings"]
        assert isinstance(warnings, list)
        assert any("55" in w for w in warnings)

    @pytest.mark.asyncio
    async def test_invalid_profile_returns_error(self) -> None:
        result = await tools.visa_recommend(profile="alien")
        assert result["success"] is False


class TestGoldenVisaCheck:
    @pytest.mark.asyncio
    async def test_high_salary_eligible(self) -> None:
        result = await tools.golden_visa_check(monthly_salary_aed=35000)
        data = result["data"]
        assert isinstance(data, dict)
        assert data["any_eligible"] is True
        eligible = data["eligible"]
        assert isinstance(eligible, list)
        cats = {e["category"] for e in eligible}
        assert "specialized_talent" in cats

    @pytest.mark.asyncio
    async def test_low_salary_not_eligible_with_specific_reason(self) -> None:
        result = await tools.golden_visa_check(monthly_salary_aed=20000)
        data = result["data"]
        assert isinstance(data, dict)
        assert data["any_eligible"] is False
        not_eligible = data["not_eligible"]
        assert isinstance(not_eligible, list)
        assert any("skilled-professional" in n["criterion"] for n in not_eligible)
        assert data["requires_authority_approval"] is True

    @pytest.mark.asyncio
    async def test_property_eligible(self) -> None:
        result = await tools.golden_visa_check(real_estate_value_aed=2500000)
        data = result["data"]
        assert isinstance(data, dict)
        assert data["any_eligible"] is True

    @pytest.mark.asyncio
    async def test_property_below_2m_points_to_2yr_visa(self) -> None:
        result = await tools.golden_visa_check(real_estate_value_aed=900000)
        data = result["data"]
        assert isinstance(data, dict)
        assert data["any_eligible"] is False
        not_eligible = data["not_eligible"]
        assert isinstance(not_eligible, list)
        assert any("2-year Property Investor Visa" in n["criterion"] for n in not_eligible)

    @pytest.mark.asyncio
    async def test_project_value_is_no_longer_screened(self) -> None:
        # Article 10 does not have a project-valuation input.
        result = await tools.golden_visa_check(project_value_aed=750000)
        data = result["data"]
        assert isinstance(data, dict)
        assert data["any_eligible"] is False
        assert data["thresholds_met"] == {}
        assert data["eligible"] == []
        notes = data["notes"]
        assert isinstance(notes, list)
        assert any("annual_revenue_aed" in n for n in notes)

    @pytest.mark.asyncio
    async def test_entrepreneur_revenue_threshold(self) -> None:
        met = (await tools.golden_visa_check(annual_revenue_aed=1_000_000))["data"]
        assert isinstance(met, dict)
        assert [e["category"] for e in met["eligible"]] == ["entrepreneur"]
        short = (await tools.golden_visa_check(annual_revenue_aed=999_999))["data"]
        assert isinstance(short, dict)
        assert short["any_eligible"] is False
        assert "1,000,000" in short["not_eligible"][0]["criterion"]

    @pytest.mark.asyncio
    async def test_entrepreneur_exit_threshold(self) -> None:
        met = (await tools.golden_visa_check(prior_exit_value_aed=7_000_000))["data"]
        assert isinstance(met, dict)
        assert met["any_eligible"] is True
        short = (await tools.golden_visa_check(prior_exit_value_aed=6_999_999))["data"]
        assert isinstance(short, dict)
        assert short["any_eligible"] is False

    @pytest.mark.parametrize(
        ("revenue", "sales", "revenue_met", "sales_met"),
        [
            (1_000_000, 6_999_999, True, False),
            (999_999, 7_000_000, False, True),
            (1_000_000, 7_000_000, True, True),
            (999_999, 6_999_999, False, False),
        ],
    )
    @pytest.mark.asyncio
    async def test_entrepreneur_federal_alternatives_do_not_screen_dubai(
        self, revenue: int, sales: int, revenue_met: bool, sales_met: bool
    ) -> None:
        data = (
            await tools.golden_visa_check(annual_revenue_aed=revenue, prior_exit_value_aed=sales)
        )["data"]
        assert isinstance(data, dict)
        assert data["thresholds_met"] == {
            "annual_revenue_aed": revenue_met,
            "prior_exit_value_aed": sales_met,
        }
        assert data["any_eligible"] is (revenue_met or sales_met)
        assert data["visa_eligibility_assessed"] is False
        assert data["requires_authority_approval"] is True
        assert len(data["eligible"]) + len(data["not_eligible"]) == 1
        outcome = data["eligible" if revenue_met or sales_met else "not_eligible"][0]
        assert outcome["jurisdiction"] == "federal"
        assert "1,000,000" in outcome["criterion"] and "7,000,000" in outcome["criterion"]
        assert "incubator" not in outcome["criterion"]
        notes = " ".join(data["notes"])
        assert "approved venture idea" in notes
        assert "Dubai eligibility is unassessed" in notes

    @pytest.mark.asyncio
    async def test_amounts_in_other_categories_do_not_clear_entrepreneur_screen(self) -> None:
        data = (
            await tools.golden_visa_check(
                monthly_salary_aed=30_000,
                real_estate_value_aed=2_000_000,
                prior_exit_value_aed=1_000_000,
            )
        )["data"]
        assert isinstance(data, dict)
        assert data["thresholds_met"] == {
            "monthly_salary_aed": True,
            "real_estate_value_aed": True,
            "prior_exit_value_aed": False,
        }
        assert [n["category"] for n in data["not_eligible"]] == ["entrepreneur"]
        salary, property_value = data["eligible"]
        assert "MOHRE level 1 or 2" in salary["criterion"]
        assert "6 months" in salary["criterion"]
        assert "own share" in property_value["criterion"]
        assert "off-plan" in property_value["criterion"]
        assert data["visa_eligibility_assessed"] is False


class TestKnowledgeRegistration:
    @pytest.mark.asyncio
    async def test_envelope_includes_knowledge(self) -> None:
        result = await tools.list_visa_types()
        knowledge = result["knowledge"]
        assert isinstance(knowledge, dict)
        assert knowledge["knowledge_date"] == "2026-12-29"

    def test_registers_with_knowledge_registry(self) -> None:
        import importlib

        from mcp_dubai._shared.knowledge import get_knowledge_registry
        from mcp_dubai.biz.visas import tools as visas_tools

        importlib.reload(visas_tools)
        meta = get_knowledge_registry().get("visas")
        assert meta is not None
        assert meta.knowledge_date == "2026-12-29"


class TestCuratedPackSections:
    def test_myth_buster_lifetime_golden_visa_denied(self) -> None:
        myths = tools._DATA["myth_busters"]
        assert isinstance(myths, list)
        lifetime = [m for m in myths if "AED 100,000" in m["claim"]]
        assert len(lifetime) == 1
        assert lifetime[0]["status"] == "officially_denied"
        assert "ICP" in lifetime[0]["note"]
        assert lifetime[0]["source_urls"]

    def test_gcc_grand_tours_stays_provisional(self) -> None:
        upcoming = tools._DATA["upcoming"]
        assert isinstance(upcoming, list)
        grand_tours = [u for u in upcoming if u["id"] == "gcc_grand_tours"]
        assert len(grand_tours) == 1
        assert grand_tours[0]["status"] == "expected_not_live"
        assert "Q4 2026" in grand_tours[0]["note"]


class TestSeptemberValidation:
    @pytest.mark.asyncio
    async def test_duration_minimum_excludes_shorter_residencies(self) -> None:
        result = await tools.visa_recommend(
            profile="founder",
            has_uae_trade_license=True,
            monthly_salary_aed=35000,
            duration_years_min=10,
        )
        # ICP and GDRFA now list the entrepreneur Golden route at 10 years (ICP page updated 2026-09-10).
        assert [v["id"] for v in result["data"]["candidates"]] == [
            "golden_specialized_talent",
            "golden_entrepreneur",
        ]

    @pytest.mark.asyncio
    async def test_negative_optional_inputs_rejected(self) -> None:
        assert (await tools.visa_recommend(profile="freelancer", annual_income_aed=-1))[
            "success"
        ] is False
        assert (await tools.visa_recommend(profile="tourist", duration_years_min=-1))[
            "success"
        ] is False
        assert (await tools.golden_visa_check(project_value_aed=-1))["success"] is False
        assert (await tools.golden_visa_check(annual_revenue_aed=-1))["success"] is False
        assert (await tools.golden_visa_check(prior_exit_value_aed=-1))["success"] is False
