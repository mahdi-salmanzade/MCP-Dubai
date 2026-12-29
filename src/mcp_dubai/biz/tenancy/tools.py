"""tenancy tool functions: Ejari, RERA rent increase, and RDC filing."""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Any

from mcp_dubai._shared.constants import uae_today
from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("tenancy.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("tenancy", KNOWLEDGE)


def _block(name: str) -> dict[str, Any]:
    item = _DATA.get(name, {})
    return item if isinstance(item, dict) else {}


def _clamp(value: float, low: float, high: float) -> float:
    """Clamp value into the inclusive [low, high] range."""
    return max(low, min(high, value))


async def ejari_guide() -> dict[str, object]:
    """Return registration, instalment options and housing rules."""
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                **_block("ejari"),
                "tenancy_amendment": _block("tenancy_amendment"),
                "flexi_rent": _block("flexi_rent"),
                "shared_housing": _block("shared_housing"),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def rera_rent_increase(
    current_annual_rent: float,
    area_average_rent: float,
) -> dict[str, object]:
    """
    Estimate the renewal increase under Dubai Decree 43 of 2013.

    The slab is chosen by how far the current rent sits below the area
    average market rent (the RERA Rent Index). The decree describes the
    first band as "up to ten percent" below the average, inclusive of 10%.
    The intervals used for the estimate are:
        gap <= 10          -> 0% max increase
        10 < gap <= 20     -> 5%
        20 < gap <= 30      -> 10%
        30 < gap <= 40      -> 15%
        gap > 40            -> 20%
    A gap of exactly 20% stays in the 5% band. If the current rent is at or above
    the area average, the gap is non-positive and the max increase is 0%.
    """
    if not math.isfinite(current_annual_rent) or current_annual_rent <= 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"current_annual_rent must be > 0, got {current_annual_rent}")
            .model_dump()
        )
    if not math.isfinite(area_average_rent) or area_average_rent <= 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"area_average_rent must be > 0, got {area_average_rent}")
            .model_dump()
        )

    rera = _block("rera_rent_increase")
    slabs = rera.get("slabs", [])

    # A floating-point subtraction can move a rent in fils into a higher slab.
    average = Decimal(str(area_average_rent))
    current = Decimal(str(current_annual_rent))
    gap_pct = (average - current) * 100 / average
    slab = next(s for s in slabs if s["gap_pct_max"] is None or gap_pct <= s["gap_pct_max"])
    max_increase_pct = int(slab["max_increase_pct"])
    max_new_rent_aed = current * (100 + max_increase_pct) / 100

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "law": rera.get("law"),
                "current_annual_rent_aed": current_annual_rent,
                "area_average_rent_aed": area_average_rent,
                "gap_pct": float(gap_pct),
                "band": slab["band"],
                "max_increase_pct": max_increase_pct,
                "max_new_rent_aed": float(max_new_rent_aed),
                "slab_description": slab["description"],
                "notice_note": rera.get("notice_rule"),
                "rent_cap_status": rera.get("rent_cap_status"),
                "source_urls": rera.get("source_urls"),
                "tenancy_amendment": _block("tenancy_amendment"),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def rental_dispute_guide(
    annual_rent: float | None = None,
    monetary_claim_aed: float | None = None,
) -> dict[str, object]:
    """
    Return the Rental Disputes Centre (RDC) block.

    Estimate rent-based and monetary fees separately, excluding service charges.
    """
    if annual_rent is not None and (not math.isfinite(annual_rent) or annual_rent <= 0):
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"annual_rent must be > 0 when provided, got {annual_rent}")
            .model_dump()
        )

    if monetary_claim_aed is not None and (
        not math.isfinite(monetary_claim_aed) or monetary_claim_aed <= 0
    ):
        return (
            ToolResponse[dict[str, object]]
            .fail(error="monetary_claim_aed must be finite and > 0 when provided")
            .model_dump()
        )
    rdc = _block("rdc")
    payload: dict[str, object] = dict(rdc)
    reform = rdc["rdc_reform"]
    payload["rdc_reform"] = {
        **reform,
        "effective_date_reached": uae_today().isoformat() >= reform["effective_from"],
    }
    payload["tenancy_amendment"] = _block("tenancy_amendment")

    low = float(rdc["filing_fee_min_aed"])
    if annual_rent is not None:
        pct = float(rdc["filing_fee_pct"])
        high = float(rdc["filing_fee_max_aed"])
        payload["annual_rent_aed"] = annual_rent
        payload["filing_fee_aed"] = round(_clamp(annual_rent * pct / 100, low, high), 2)
    if monetary_claim_aed is not None:
        pct = float(rdc["monetary_claim_fee_pct"])
        high = float(rdc["monetary_claim_fee_max_aed"])
        payload["monetary_claim_aed"] = monetary_claim_aed
        payload["monetary_claim_fee_aed"] = round(
            _clamp(monetary_claim_aed * pct / 100, low, high), 2
        )

    return (
        ToolResponse[dict[str, object]]
        .ok(
            payload,
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
