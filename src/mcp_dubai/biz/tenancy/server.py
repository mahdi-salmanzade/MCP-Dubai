"""FastMCP server for tenancy."""

from __future__ import annotations

from fastmcp import FastMCP

from mcp_dubai._shared.discovery import (
    TIER_BIZ,
    ToolMeta,
    get_tool_discovery,
)
from mcp_dubai.biz.tenancy import tools

mcp: FastMCP = FastMCP("tenancy")


@mcp.tool
async def ejari_guide() -> dict[str, object]:
    """
    Return the full Ejari registration guide.

    Covers documents, fees, application channels, Monthly Rent Payment,
    Flexi Rent, shared housing permits and the 2026 tenancy amendment.
    """
    return await tools.ejari_guide()


@mcp.tool
async def rera_rent_increase(
    current_annual_rent: float,
    area_average_rent: float,
) -> dict[str, object]:
    """
    Estimate the maximum rent increase under Dubai Decree 43 of 2013.

    Maps how far the current rent sits below the area average market rent
    (RERA Rent Index) to the allowed increase slab and returns the gap
    percentage, the max increase percentage, and the max new rent.

    Args:
        current_annual_rent: The current annual rent in AED.
        area_average_rent: The area average market rent in AED (RERA Rent Index).
    """
    return await tools.rera_rent_increase(
        current_annual_rent=current_annual_rent,
        area_average_rent=area_average_rent,
    )


@mcp.tool
async def rental_dispute_guide(
    annual_rent: float | None = None,
    monetary_claim_aed: float | None = None,
) -> dict[str, object]:
    """
    Return the Rental Disputes Centre (RDC) filing guide.

    Estimates the two first-instance filing fees separately, excluding service
    charges. Both have a 3.5% rate and AED 500 floor.

    Args:
        annual_rent: Annual rent or lease value in AED for rent-based claims
            (AED 20,000 fee cap).
        monetary_claim_aed: Amount claimed for monetary claims (AED 15,000 fee cap).
    """
    return await tools.rental_dispute_guide(
        annual_rent=annual_rent, monetary_claim_aed=monetary_claim_aed
    )


_TOOLS: list[ToolMeta] = [
    ToolMeta(
        name="ejari_guide",
        description=(
            "Ejari registration: required documents, fees by channel, timelines, "
            "monthly rent payments, shared housing and registration rules."
        ),
        feature="tenancy",
        tier=TIER_BIZ,
        tags=[
            "ejari",
            "tenancy",
            "tenancy contract",
            "rental contract registration",
            "dewa premise number",
            "dubai rest",
            "monthly rent payment",
            "flexi rent",
            "shared housing",
            "إيجاري",
        ],
    ),
    ToolMeta(
        name="rera_rent_increase",
        description=(
            "RERA rent-increase calculator under Dubai Decree 43 of 2013: how much "
            "can the landlord raise the rent at renewal."
        ),
        feature="tenancy",
        tier=TIER_BIZ,
        tags=[
            "rent increase",
            "rera",
            "rent index",
            "decree 43",
            "landlord increase rent",
            "renewal",
            "tenancy",
            "زيادة الإيجار",
        ],
    ),
    ToolMeta(
        name="rental_dispute_guide",
        description=(
            "Rental Disputes Centre (RDC) filing: fees, prerequisites, and channels "
            "for a Dubai landlord or tenant dispute."
        ),
        feature="tenancy",
        tier=TIER_BIZ,
        tags=[
            "dispute",
            "rental dispute",
            "rdc",
            "rental disputes centre",
            "eviction",
            "filing fee",
            "tenancy",
            "لجنة فض المنازعات الإيجارية",
        ],
    ),
]

get_tool_discovery().register_many(_TOOLS)
