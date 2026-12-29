"""Use the same package and visa assumptions for comparisons and setup advice."""

from __future__ import annotations

from typing import Any


def initial_aed(fz: dict[str, Any]) -> int | None:
    license_block = fz.get("license", {})
    if not isinstance(license_block, dict):
        return None
    val = license_block.get("initial_aed")
    return int(val) if isinstance(val, (int, float)) and val > 0 else None


def _difc_first_year_aed(licence: dict[str, Any]) -> int:
    """Minimum disclosed setup components before VAT and additional fees."""
    fees = licence["first_year_usd"]
    usd: int = fees["licence"] + fees["registration"] + 12 * fees["flexi_desk_monthly_before_vat"]
    return round(usd * 3.6725)


def package_for_quota(zone: dict[str, Any], visa_count: int) -> dict[str, Any] | None:
    """Return None if the recorded quota rules out this option.

    A historical amount may be shown for reference. Only published package
    prices count toward a budget assessment.
    """
    licence = zone["license"]
    visas = zone["visas"]
    visa_max = visas["max"]
    if visa_max is not None and visa_count > visa_max:
        return None

    cost = initial_aed(zone)
    package_name = None
    if packages := licence.get("packages"):
        package = min(
            (p for p in packages if p["visa_quota"] >= visa_count),
            key=lambda p: p["initial_aed"],
            default=None,
        )
        if package:
            cost = package["initial_aed"]
            visa_max = package["visa_quota"]
            package_name = package["name"]
        else:
            cost = None  # Larger premises require a quote.

    subtotal = None
    if cost is not None and licence["price_status"] == "official_published_price":
        subtotal = cost + visa_count * visas.get("allocation_fee_aed", 0)
        if "first_year_usd" in licence:
            subtotal = _difc_first_year_aed(licence)
    return {
        "initial_license_aed": cost,
        "license_price_as_of": licence["as_of"],
        "price_requires_quote": subtotal is None,
        "price_status": licence["price_status"] if cost else "quote_required",
        "package": package_name,
        "known_first_year_subtotal_aed": subtotal,
        "visa_quota_note": visas.get("tiers_described"),
        "visa_quota_max": visa_max,
    }
