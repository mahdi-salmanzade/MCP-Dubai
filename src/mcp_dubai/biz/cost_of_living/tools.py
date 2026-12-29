"""cost_of_living tool functions."""

from __future__ import annotations

from typing import Any

from mcp_dubai._shared.constants import uae_today
from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("cost_of_living.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("cost_of_living", KNOWLEDGE)


def _block(name: str) -> dict[str, Any]:
    item = _DATA.get(name, {})
    return item if isinstance(item, dict) else {}


VALID_BEDROOMS = ("studio", "1BR", "2BR")
VALID_UNIT_SIZES = ("studio", "1BR", "2BR", "3BR")
VALID_SEASONS = ("summer", "winter")
VALID_HOUSEHOLDS = ("single", "couple", "family_of_four")
VALID_STAGES = ("foundation_primary", "primary", "secondary")


def _fail(error: str) -> dict[str, object]:
    return ToolResponse[dict[str, object]].fail(error=error).model_dump()


def _ok(data: dict[str, object]) -> dict[str, object]:
    return ToolResponse[dict[str, object]].ok(data, knowledge=KNOWLEDGE).model_dump()


def _resolve_area(area: str) -> str | None:
    """Resolve an area name case-insensitively to its canonical JSON key."""
    areas = _block("rents").get("areas", {})
    if not isinstance(areas, dict):
        return None
    target = area.strip().lower()
    for key in areas:
        if str(key).lower() == target:
            return str(key)
    return None


def _median_range(row: dict[str, Any]) -> list[int]:
    """Order the two annual medians without assuming new leases cost more."""
    return sorted([row["new_aed"], row["renewal_aed"]])


async def cost_of_living_overview() -> dict[str, object]:
    """Headline ranges across every block plus a sample monthly budget."""
    rents = _block("rents")
    utilities = _block("utilities")
    groceries = _block("groceries")
    transport = _block("transport")
    schooling = _block("schooling")

    bills = utilities.get("typical_monthly_bill_aed", {})
    grocery_monthly = groceries.get("monthly_aed", {})
    nol = transport.get("nol", {})
    monthly_pass = nol.get("monthly_pass_aed", {})

    sample_rents = rents["areas"]["Dubai Marina"]
    housing_pct = utilities["housing_fee"]["residential_pct_of_annual_rent"]

    def _budget(unit_key: str, grocery_key: str, pass_key: str) -> dict[str, object]:
        annual = _median_range(sample_rents[unit_key])
        rent = [round(amount / 12) for amount in annual]
        housing = [round(amount * housing_pct / 1200) for amount in annual]
        util = bills[unit_key]
        groc = grocery_monthly[grocery_key]
        transport_cost = monthly_pass[pass_key]
        return {
            "rent_aed": rent,
            "housing_fee_aed": housing,
            "utilities_aed": util,
            "groceries_aed": groc,
            "transport_aed": transport_cost,
            "total_monthly_aed": [
                rent[i] + housing[i] + util[i] + groc[i] + transport_cost for i in (0, 1)
            ],
        }

    sample_budget = {
        "single": _budget("studio", "single", "one_zone"),
        "couple": _budget("1BR", "couple", "two_adjacent"),
        "family_of_four": _budget("2BR", "family_of_four", "all_zones"),
    }

    return _ok(
        {
            "currency": _DATA.get("currency", "AED"),
            "inflation_context": _block("inflation_context"),
            "health_insurance": _block("health_insurance"),
            "rents": {
                "citywide_basis": rents["citywide_basis"],
                "median_month": rents["median_month"],
                "estimate_basis": rents["estimate_basis"],
                "source_urls": rents["source_urls"]
                + [row["source_url"] for row in sample_rents.values()],
                "citywide_1br_average_aed": rents.get("citywide_1br_average_aed"),
                "yoy_growth_note": rents.get("yoy_growth_note"),
                "h1_2026_trend_note": rents.get("h1_2026_trend_note"),
                "areas_covered": sorted(rents.get("areas", {}).keys()),
            },
            "utilities": {
                "typical_monthly_bill_aed": bills,
                "housing_fee": utilities.get("housing_fee"),
            },
            "groceries": {
                "monthly_aed": grocery_monthly,
                "estimate_basis": groceries["estimate_basis"],
                "source_urls": groceries["source_urls"],
            },
            "transport": {
                "nol_monthly_pass_aed": monthly_pass,
                "salik_peak_toll_aed": transport.get("salik", {}).get("peak_toll_aed"),
                "salik_off_peak_toll_aed": transport.get("salik", {}).get("off_peak_toll_aed"),
            },
            "schooling": {
                "sample_note": schooling["sample_note"],
                "source_urls": schooling["source_urls"],
                "british_curriculum_annual_aed": schooling.get("british_curriculum_annual_aed"),
            },
            "sample_monthly_budget_aed": sample_budget,
            "budget_note": (
                "Illustrations for Dubai Marina studios, one- and two-bedroom apartments "
                "using November 2026 new and renewal medians. Includes 5% housing fee, "
                "electricity and water estimates, groceries and one 30-day nol pass per "
                "household. Excludes other riders, sewerage, separate cooling, school, "
                "healthcare and discretionary costs."
            ),
        }
    )


async def rent_estimate(
    area: str = "Dubai Marina",
    bedrooms: str = "1BR",
) -> dict[str, object]:
    """Resolve area and bedroom key and return the matching annual rent range."""
    rents = _block("rents")
    areas = rents.get("areas", {})
    valid_areas = sorted(areas.keys()) if isinstance(areas, dict) else []

    canonical = _resolve_area(area)
    if canonical is None:
        return _fail(
            f"Unknown area {area!r}. Valid areas: {valid_areas}. "
            f"Valid bedrooms: {list(VALID_BEDROOMS)}."
        )
    if bedrooms not in VALID_BEDROOMS:
        return _fail(f"Unknown bedrooms {bedrooms!r}. Valid bedrooms: {list(VALID_BEDROOMS)}.")

    area_data = areas[canonical]
    if bedrooms not in area_data:
        available = [b for b in VALID_BEDROOMS if b in area_data]
        return _fail(
            f"No {bedrooms} data for {canonical!r}. Available bedrooms there: {available}."
        )

    medians = area_data[bedrooms]
    return _ok(
        {
            "area": canonical,
            "bedrooms": bedrooms,
            "annual_rent_aed": _median_range(medians),
            "median_month": rents["median_month"],
            "new_contract_median_aed": medians["new_aed"],
            "renewal_median_aed": medians["renewal_aed"],
            "estimate_basis": rents["estimate_basis"],
            "citywide_basis": rents["citywide_basis"],
            "unit": "annual_aed",
            "citywide_1br_average_aed": rents.get("citywide_1br_average_aed"),
            "yoy_growth_note": rents.get("yoy_growth_note"),
            "h1_2026_trend_note": rents.get("h1_2026_trend_note"),
            "source_urls": [medians["source_url"], *rents["source_urls"]],
        }
    )


async def dewa_bill_estimate(
    unit_size: str = "1BR",
    season: str = "summer",
) -> dict[str, object]:
    """Return the typical monthly DEWA bill for a unit size, plus housing fee and slabs."""
    if unit_size not in VALID_UNIT_SIZES:
        return _fail(f"Unknown unit_size {unit_size!r}. Valid: {list(VALID_UNIT_SIZES)}.")
    if season not in VALID_SEASONS:
        return _fail(f"Unknown season {season!r}. Valid: {list(VALID_SEASONS)}.")

    utilities = _block("utilities")
    bills = utilities.get("typical_monthly_bill_aed", {})
    bill_range = bills.get(unit_size)

    season_note = bills["note"]
    if season == "winter":
        season_note += " Reduced cooling needs can lower winter consumption."

    return _ok(
        {
            "unit_size": unit_size,
            "season": season,
            "typical_monthly_bill_aed": bill_range,
            "season_note": season_note,
            "verified_unchanged_as_of": utilities.get("verified_unchanged_as_of"),
            "verified_unchanged_note": utilities.get("verified_unchanged_note"),
            "tariffs_verified_as_of": utilities.get("tariffs_verified_as_of"),
            "housing_fee": utilities.get("housing_fee"),
            "electricity_slabs_fils_per_kwh": utilities.get("electricity_slabs_fils_per_kwh", []),
            "electricity_slab_note": utilities.get("electricity_slab_note"),
            "water_slabs_aed_per_m3": utilities.get("water_slabs_aed_per_m3", []),
            "water_slab_note": utilities.get("water_slab_note"),
            "water_first_slab_aed_per_imperial_gallon": utilities.get(
                "water_first_slab_aed_per_imperial_gallon"
            ),
            "sewerage_rule": utilities.get("sewerage_rule"),
            "sewerage_rule_note": utilities.get("sewerage_rule_note"),
            "vat_pct": utilities.get("vat_pct"),
            "fuel_surcharge": utilities.get("fuel_surcharge"),
            "fuel_surcharge_is_current_month": (
                utilities["fuel_surcharge"]["month"] == uae_today().strftime("%Y-%m")
            ),
            "fuel_surcharge_note": utilities.get("fuel_surcharge_note"),
            "source_urls": utilities.get("source_urls", []),
        }
    )


def _parse_hhmm(value: str) -> int | None:
    """Parse HH:MM into minutes since midnight, or None if malformed."""
    parts = value.strip().split(":")
    if len(parts) != 2:
        return None
    hh, mm = parts
    if not (1 <= len(hh) <= 2 and len(mm) == 2 and hh.isdecimal() and mm.isdecimal()):
        return None
    hours = int(hh)
    minutes = int(mm)
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        return None
    return hours * 60 + minutes


_SALIK_SUNDAY_ALIASES = frozenset({"sunday", "sun"})
_SALIK_WEEKDAY_ALIASES = frozenset(
    {
        "weekday",
        "monday",
        "mon",
        "tuesday",
        "tue",
        "wednesday",
        "wed",
        "thursday",
        "thu",
        "friday",
        "fri",
        "saturday",
        "sat",
    }
)


def _in_window(minute: int, window: str) -> bool:
    """Use Dubai clock time and a half-open interval, including across midnight."""
    start, end = (_parse_hhmm(part) for part in window.split("-"))
    if start is None or end is None:
        raise ValueError(f"Invalid Salik tariff window: {window}")
    if start > end:
        return minute >= start or minute < end
    return start <= minute < end


async def salik_toll_estimate(
    time_of_day: str = "08:00",
    day: str = "weekday",
    ramadan: bool = False,
) -> dict[str, object]:
    """
    Deterministic Salik toll for a HH:MM time using the official windows.

    Toll figures are VAT-inclusive: Salik applies 5% VAT at the point of
    use from 2026-06-01 (peak AED 6.30, standard/off-peak AED 4.20).
    """
    minute = _parse_hhmm(time_of_day)
    if minute is None:
        return _fail(f"Invalid time_of_day {time_of_day!r}. Use 24-hour HH:MM, e.g. '08:00'.")

    # Case-insensitive, and Monday to Saturday all use the weekday windows.
    # An exact-match "sunday" check used to charge "Sunday" at the peak rate.
    day_key = day.strip().lower()
    if day_key in _SALIK_SUNDAY_ALIASES:
        day_key = "sunday"
    elif day_key in _SALIK_WEEKDAY_ALIASES:
        day_key = "weekday"
    else:
        return _fail(
            f"Invalid day {day!r}. Use 'weekday' or 'sunday' (or a day name, e.g. 'Monday')."
        )

    salik = _block("transport").get("salik", {})

    prefix = "ramadan_" if ramadan else ""
    free_window = salik[prefix + "free_window"]
    off_peak_windows = salik[prefix + "off_peak_windows"]
    peak_windows = [salik["ramadan_peak_window"]] if ramadan else salik["peak_windows"]

    if _in_window(minute, free_window):
        toll = float(salik.get("free_toll_aed", 0))
        window = f"free ({free_window})"
    elif day_key == "sunday":
        toll = float(salik.get("sunday_flat_aed", 4.2))
        window = "sunday flat"
    elif any(_in_window(minute, slot) for slot in peak_windows):
        toll = float(salik.get("peak_toll_aed", 6.3))
        window = "peak"
    else:
        toll = float(salik.get("off_peak_toll_aed", 4.2))
        window = "off-peak"

    return _ok(
        {
            "time_of_day": time_of_day,
            "day": day_key,
            "toll_aed": toll,
            "window_applied": window,
            "ramadan": ramadan,
            "peak_windows": peak_windows,
            "off_peak_windows": off_peak_windows,
            "free_window": free_window,
            "sunday_note": salik.get("sunday_note"),
            "vat_pct": salik.get("vat_pct"),
            "vat_effective_from": salik.get("vat_effective_from"),
            "vat_note": salik.get("vat_note"),
            "ramadan_peak_window": salik.get("ramadan_peak_window"),
            "twin_gate_note": salik.get("twin_gate_note"),
            "source_urls": salik.get("source_urls", []),
        }
    )


async def grocery_estimate(household_size: str = "single") -> dict[str, object]:
    """Grocery monthly and weekly ranges for a household plus the staples basket."""
    if household_size not in VALID_HOUSEHOLDS:
        return _fail(f"Unknown household_size {household_size!r}. Valid: {list(VALID_HOUSEHOLDS)}.")

    groceries = _block("groceries")
    monthly = groceries.get("monthly_aed", {})
    weekly = groceries.get("weekly_aed", {})

    return _ok(
        {
            "household_size": household_size,
            "monthly_aed": monthly.get(household_size),
            "weekly_aed": weekly.get(household_size),
            "branded_imported_monthly_aed": (
                monthly.get("single_branded_imported") if household_size == "single" else None
            ),
            "estimate_basis": groceries["estimate_basis"],
            "staples_as_of": groceries["staples_as_of"],
            "staples_basis": groceries["staples_basis"],
            "staples_aed": groceries.get("staples_aed", {}),
            "chain_price_tiers": groceries.get("chain_price_tiers", []),
            "source_urls": groceries.get("source_urls", []),
        }
    )


async def school_fee_estimate(stage: str = "primary") -> dict[str, object]:
    """
    British-curriculum fee range for a stage plus the KHDA fee rules.

    Includes the 2026-27 fee freeze (no increase allowed) and the usual
    ECI-based cap rule as suspended background.
    """
    if stage not in VALID_STAGES:
        return _fail(f"Unknown stage {stage!r}. Valid: {list(VALID_STAGES)}.")

    schooling = _block("schooling")
    fees = schooling.get("british_curriculum_annual_aed", {})

    # "primary" maps onto the foundation_primary band in the source data.
    fee_key = "foundation_primary" if stage in ("primary", "foundation_primary") else "secondary"
    fee_range = fees.get(fee_key)

    return _ok(
        {
            "stage": stage,
            "curriculum": schooling.get("curriculum", "british"),
            "sample_note": schooling["sample_note"],
            "annual_fee_aed": fee_range,
            "overall_range_aed": fees.get("overall_range"),
            "ultra_premium_up_to_aed": fees.get("ultra_premium_up_to_aed"),
            "fee_freeze_2026_27": schooling.get("fee_freeze_2026_27"),
            "fee_increase_cap_rule": schooling.get("fee_increase_cap_rule"),
            "other_curricula_note": schooling.get("other_curricula_note"),
            "source_urls": schooling.get("source_urls", []),
        }
    )


async def fuel_price_guide() -> dict[str, object]:
    """Return the fuel_prices block: mechanism, latest monthly snapshot, trend."""
    prices = dict(_block("fuel_prices"))
    prices["is_current_month"] = prices["latest_month"] == uae_today().strftime("%Y-%m")
    return _ok(prices)
