"""Tests for the cost_of_living biz/* feature."""

from __future__ import annotations

import pytest

from mcp_dubai.biz.cost_of_living import tools


class TestOverview:
    @pytest.mark.asyncio
    async def test_returns_all_blocks(self) -> None:
        result = await tools.cost_of_living_overview()
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        for block in ("rents", "utilities", "groceries", "transport", "schooling"):
            assert block in data
        budget = data["sample_monthly_budget_aed"]
        assert isinstance(budget, dict)
        for household in ("single", "couple", "family_of_four"):
            assert household in budget
            assert "total_monthly_aed" in budget[household]

    @pytest.mark.asyncio
    async def test_citywide_average(self) -> None:
        result = await tools.cost_of_living_overview()
        data = result["data"]
        assert isinstance(data, dict)
        rents = data["rents"]
        assert isinstance(rents, dict)
        assert rents["citywide_1br_average_aed"] == 63300


class TestRentEstimate:
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        result = await tools.rent_estimate(area="Dubai Marina", bedrooms="1BR")
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert data["area"] == "Dubai Marina"
        assert data["annual_rent_aed"] == [82064, 88551]

    @pytest.mark.asyncio
    async def test_case_insensitive_area(self) -> None:
        result = await tools.rent_estimate(area="dubai marina", bedrooms="2BR")
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert data["area"] == "Dubai Marina"
        assert data["annual_rent_aed"] == [124739, 138563]

    @pytest.mark.asyncio
    async def test_unknown_area_fails(self) -> None:
        result = await tools.rent_estimate(area="Atlantis Moon Base")
        assert result["success"] is False
        assert isinstance(result["error"], str)
        assert "Valid areas" in result["error"]

    @pytest.mark.asyncio
    async def test_unknown_bedrooms_fails(self) -> None:
        result = await tools.rent_estimate(area="JLT", bedrooms="penthouse")
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_all_area_and_unit_pairs_have_sourced_lease_medians(self) -> None:
        for area in tools._DATA["rents"]["areas"]:
            for bedrooms in tools.VALID_BEDROOMS:
                data = (await tools.rent_estimate(area, bedrooms))["data"]
                assert isinstance(data, dict)
                assert data["median_month"] == "2026-11"
                assert data["annual_rent_aed"] == sorted(
                    [data["new_contract_median_aed"], data["renewal_median_aed"]]
                )
                assert data["source_urls"][0].startswith("https://www.propertyfinder.ae/")
        studio = (await tools.rent_estimate("Downtown Dubai", "studio"))["data"]
        assert isinstance(studio, dict)
        assert studio["new_contract_median_aed"] == 65999


class TestDewaBillEstimate:
    @pytest.mark.asyncio
    async def test_happy_path_summer(self) -> None:
        result = await tools.dewa_bill_estimate(unit_size="2BR", season="summer")
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert data["typical_monthly_bill_aed"] == [400, 700]
        assert "Summer" in data["season_note"]
        slabs = data["electricity_slabs_fils_per_kwh"]
        assert isinstance(slabs, list)
        assert len(slabs) == 4

    @pytest.mark.asyncio
    async def test_residential_water_slabs_and_monthly_surcharge(self) -> None:
        result = await tools.dewa_bill_estimate()
        data = result["data"]
        assert isinstance(data, dict)
        assert data["water_slabs_aed_per_m3"] == [
            {"up_to_m3": 27, "aed_per_m3": 7.7},
            {"up_to_m3": 54, "aed_per_m3": 8.8},
            {"up_to_m3": None, "aed_per_m3": 10.12},
        ]
        assert data["fuel_surcharge"] == {
            "month": "2026-12",
            "electricity_aed_per_kwh": 0.06,
            "water_aed_per_m3": 1.1,
        }
        assert data["tariffs_verified_as_of"] >= data["verified_unchanged_as_of"]
        assert "UAE nationals" in data["sewerage_rule"]

    @pytest.mark.asyncio
    async def test_housing_fee_present(self) -> None:
        result = await tools.dewa_bill_estimate(unit_size="1BR")
        data = result["data"]
        assert isinstance(data, dict)
        fee = data["housing_fee"]
        assert isinstance(fee, dict)
        assert fee["residential_pct_of_annual_rent"] == 5
        assert "villas alike" in fee["note"]

    @pytest.mark.asyncio
    async def test_invalid_unit_size_fails(self) -> None:
        result = await tools.dewa_bill_estimate(unit_size="mansion")
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_invalid_season_fails(self) -> None:
        result = await tools.dewa_bill_estimate(unit_size="1BR", season="monsoon")
        assert result["success"] is False


class TestSalikTollEstimate:
    @pytest.mark.asyncio
    async def test_peak_weekday(self) -> None:
        # VAT-inclusive from 2026-06-01: dynamic peak AED 6.00 -> 6.30.
        result = await tools.salik_toll_estimate(time_of_day="08:00", day="weekday")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["toll_aed"] == 6.3
        assert data["window_applied"] == "peak"

    @pytest.mark.asyncio
    async def test_off_peak_weekday(self) -> None:
        # VAT-inclusive from 2026-06-01: standard gate AED 4.00 -> 4.20.
        result = await tools.salik_toll_estimate(time_of_day="12:00", day="weekday")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["toll_aed"] == 4.2
        assert data["window_applied"] == "off-peak"

    @pytest.mark.asyncio
    async def test_free_window(self) -> None:
        result = await tools.salik_toll_estimate(time_of_day="03:00")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["toll_aed"] == 0
        assert "free" in data["window_applied"]

    @pytest.mark.asyncio
    async def test_sunday_flat(self) -> None:
        result = await tools.salik_toll_estimate(time_of_day="12:00", day="sunday")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["toll_aed"] == 4.2
        assert data["window_applied"] == "sunday flat"

    @pytest.mark.asyncio
    async def test_sunday_inside_free_window_is_zero(self) -> None:
        result = await tools.salik_toll_estimate(time_of_day="03:00", day="sunday")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["toll_aed"] == 0

    @pytest.mark.asyncio
    async def test_late_evening_off_peak(self) -> None:
        # 20:00-01:00 is off-peak.
        result = await tools.salik_toll_estimate(time_of_day="22:30", day="weekday")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["toll_aed"] == 4.2

    @pytest.mark.asyncio
    async def test_vat_fields_present(self) -> None:
        result = await tools.salik_toll_estimate(time_of_day="08:00", day="weekday")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["vat_pct"] == 5
        assert data["vat_effective_from"] == "2026-06-01"
        assert isinstance(data["vat_note"], str)
        assert "VAT-inclusive" in data["vat_note"]

    @pytest.mark.asyncio
    async def test_bad_format_fails(self) -> None:
        result = await tools.salik_toll_estimate(time_of_day="8 oclock")
        assert result["success"] is False

    @pytest.mark.parametrize(
        "value", ["²:00", "8:3", "0" * 5000 + ":00"], ids=["digit", "minutes", "long"]
    )
    @pytest.mark.asyncio
    async def test_malformed_time_returns_an_error(self, value: str) -> None:
        result = await tools.salik_toll_estimate(time_of_day=value)
        assert result["success"] is False
        assert "HH:MM" in str(result["error"])

    @pytest.mark.asyncio
    async def test_arabic_decimal_digits(self) -> None:
        result = await tools.salik_toll_estimate(time_of_day="٨:٣٣")
        assert result["success"] is True
        assert isinstance(result["data"], dict)
        assert result["data"]["window_applied"] == "peak"

    @pytest.mark.asyncio
    async def test_out_of_range_time_fails(self) -> None:
        result = await tools.salik_toll_estimate(time_of_day="25:99")
        assert result["success"] is False


class TestGroceryEstimate:
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        result = await tools.grocery_estimate(household_size="family_of_four")
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert data["monthly_aed"] == [2817, 5200]
        assert data["weekly_aed"] == [650, 1200]
        staples = data["staples_aed"]
        assert isinstance(staples, dict)
        assert staples["milk_1l"] == [4.5, 4.75]

    @pytest.mark.asyncio
    async def test_single_does_not_quote_an_unsupported_import_premium(self) -> None:
        result = await tools.grocery_estimate(household_size="single")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["branded_imported_monthly_aed"] is None

    @pytest.mark.asyncio
    async def test_invalid_household_fails(self) -> None:
        result = await tools.grocery_estimate(household_size="commune")
        assert result["success"] is False


class TestSchoolFeeEstimate:
    @pytest.mark.asyncio
    async def test_primary_maps_to_foundation_band(self) -> None:
        result = await tools.school_fee_estimate(stage="primary")
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert data["annual_fee_aed"] == [14276, 87030]

    @pytest.mark.asyncio
    async def test_secondary(self) -> None:
        result = await tools.school_fee_estimate(stage="secondary")
        data = result["data"]
        assert isinstance(data, dict)
        assert data["annual_fee_aed"] == [19763, 110305]
        assert "KHDA" in data["fee_increase_cap_rule"]

    @pytest.mark.asyncio
    async def test_fee_freeze_2026_27(self) -> None:
        result = await tools.school_fee_estimate(stage="primary")
        data = result["data"]
        assert isinstance(data, dict)
        freeze = data["fee_freeze_2026_27"]
        assert isinstance(freeze, dict)
        assert freeze["announced"] == "2026-05-22"
        assert "NO increase" in freeze["rule"]
        # The ECI cap rule is kept as background but flagged as suspended.
        assert "suspended for 2026-27" in data["fee_increase_cap_rule"]

    @pytest.mark.asyncio
    async def test_invalid_stage_fails(self) -> None:
        result = await tools.school_fee_estimate(stage="kindergarten")
        assert result["success"] is False


class TestFuelPriceGuide:
    @pytest.mark.asyncio
    async def test_happy_path(self) -> None:
        result = await tools.fuel_price_guide()
        assert result["success"] is True
        data = result["data"]
        assert isinstance(data, dict)
        assert "Fuel Price Committee" in data["mechanism"]
        assert data["update_frequency"] == "monthly"
        assert data["volatility"] == "high"
        assert data["unit"] == "aed_per_litre"
        assert "u.ae" in data["verify_at"]

    @pytest.mark.asyncio
    async def test_latest_month_matches_most_recent_snapshot(self) -> None:
        result = await tools.fuel_price_guide()
        data = result["data"]
        assert isinstance(data, dict)
        latest = data[data["latest_snapshot_key"]]
        assert latest["effective_from"] == max(
            value["effective_from"] for key, value in data.items() if key.endswith("_snapshot")
        )
        assert latest["effective_from"] == data["latest_month"] + "-01"
        assert data["december_2026_snapshot"] == {
            "effective_from": "2026-12-01",
            "super_98": 3.28,
            "special_95": 3.16,
            "e_plus_91": 3.09,
            "diesel": 4.24,
        }
        assert data["november_2026_snapshot"]["diesel"] == 4.75

    @pytest.mark.asyncio
    async def test_august_2026_snapshot_figures(self) -> None:
        result = await tools.fuel_price_guide()
        data = result["data"]
        assert isinstance(data, dict)
        snapshot = data["august_2026_snapshot"]
        assert isinstance(snapshot, dict)
        assert snapshot["effective_from"] == "2026-08-01"
        assert snapshot["super_98"] == 3.6
        assert snapshot["special_95"] == 3.49
        assert snapshot["e_plus_91"] == 3.41
        assert snapshot["diesel"] == 3.8

    @pytest.mark.asyncio
    async def test_august_increased_from_july_reference(self) -> None:
        result = await tools.fuel_price_guide()
        data = result["data"]
        assert isinstance(data, dict)
        august = data["august_2026_snapshot"]
        july = data["july_2026_reference"]
        assert isinstance(august, dict)
        assert isinstance(july, dict)
        for grade in ("super_98", "special_95", "e_plus_91", "diesel"):
            assert august[grade] == pytest.approx(july[grade] + 0.2)


class TestKnowledge:
    @pytest.mark.asyncio
    async def test_envelope_includes_knowledge(self) -> None:
        result = await tools.cost_of_living_overview()
        knowledge = result["knowledge"]
        assert isinstance(knowledge, dict)
        assert knowledge["knowledge_date"] == "2026-12-29"
        assert knowledge["previous_knowledge_date"] == "2026-12-12"
        assert knowledge["full_review_date"] == "2026-12-29"
        assert knowledge["volatility"] == "high"

    def test_registers_with_knowledge_registry(self) -> None:
        import importlib

        from mcp_dubai._shared.knowledge import get_knowledge_registry
        from mcp_dubai.biz.cost_of_living import tools as col_tools

        importlib.reload(col_tools)
        meta = get_knowledge_registry().get("cost_of_living")
        assert meta is not None


class TestDiscovery:
    def test_tools_registered(self) -> None:
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.biz.cost_of_living import server as col_server

        importlib.reload(col_server)
        names = {t.name for t in get_tool_discovery().get_by_feature("cost_of_living")}
        assert names == {
            "cost_of_living_overview",
            "rent_estimate",
            "dewa_bill_estimate",
            "salik_toll_estimate",
            "grocery_estimate",
            "school_fee_estimate",
            "fuel_price_guide",
        }

    def test_recommends_for_query(self) -> None:
        import importlib

        from mcp_dubai._shared.discovery import get_tool_discovery
        from mcp_dubai.biz.cost_of_living import server as col_server

        importlib.reload(col_server)
        recs = get_tool_discovery().recommend("cost of living rent dubai")
        names = {t.name for t in recs}
        assert "cost_of_living_overview" in names or "rent_estimate" in names


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("time", "day", "rate"),
    [
        ("01:59", "Monday", 4.2),
        ("02:00", "Sunday", 0.0),
        ("06:59", "Monday", 0.0),
        ("07:00", "Monday", 4.2),
        ("09:00", "Monday", 6.3),
        ("09:00", "Sunday", 4.2),
        ("17:00", "Monday", 4.2),
    ],
)
async def test_ramadan_pricing(time: str, day: str, rate: float) -> None:
    data = (await tools.salik_toll_estimate(time, day, ramadan=True))["data"]
    assert isinstance(data, dict)
    assert data["toll_aed"] == rate
    assert data["free_window"] == "02:00-07:00"


@pytest.mark.asyncio
async def test_monthly_snapshots_do_not_claim_january_prices(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import date

    monkeypatch.setattr(tools, "uae_today", lambda: date(2027, 1, 1))
    fuel = (await tools.fuel_price_guide())["data"]
    dewa = (await tools.dewa_bill_estimate())["data"]
    assert isinstance(fuel, dict) and not fuel["is_current_month"]
    assert isinstance(dewa, dict) and not dewa["fuel_surcharge_is_current_month"]


@pytest.mark.asyncio
async def test_budget_uses_current_samples_and_housing_fee() -> None:
    data = (await tools.cost_of_living_overview())["data"]
    assert isinstance(data, dict)
    assert data["inflation_context"]["dubai_cpi_yoy_pct"]["2026-11"] == 5.47
    assert data["health_insurance"]["essential_benefits_plan"]["index_rate_range_aed"] == [643, 826]
    example = data["sample_monthly_budget_aed"]["couple"]
    assert example["rent_aed"][0] == round(82064 / 12)
    assert example["housing_fee_aed"][0] == round(82064 * 0.05 / 12)
    for i in (0, 1):
        assert example["total_monthly_aed"][i] == (
            sum(
                example[k][i]
                for k in ("rent_aed", "utilities_aed", "housing_fee_aed", "groceries_aed")
            )
            + example["transport_aed"]
        )
