"""FastMCP server for parkin."""

from __future__ import annotations

from fastmcp import FastMCP

from mcp_dubai._shared.discovery import TIER_BIZ, ToolMeta, get_tool_discovery
from mcp_dubai.biz.parkin import tools

mcp: FastMCP = FastMCP("parkin")


@mcp.tool
async def parking_zones() -> dict[str, object]:
    """
    Dubai Parkin zones, tariffs, VAT, free periods, and mParking shortcode.

    For regular A-D zones, peak first hours cost AED 4.20 standard or
    AED 6.30 premium including VAT. Check the posted location and hours.
    Some zones, event sites and multi-storey facilities charge on Sundays
    or at night. Use the full sign code for mParking SMS to 7275.

    Parkin operates Dubai public parking. Mawaqif is in Abu Dhabi.
    """
    return await tools.parking_zones()


@mcp.tool
async def nol_card_guide(card_type: str | None = None) -> dict[str, object]:
    """
    Nol card guide and RTA fare structure.

    Covers five common nol options (Red, Silver, Gold, Blue personalized,
    Blue PoD) plus Silver fares (1-zone AED 3, 2-zone AED 5,
    3+ zone AED 7.50, transfer rules, unlimited passes).

    Args:
        card_type: Optional card type filter substring.
    """
    return await tools.nol_card_guide(card_type=card_type)


_TOOLS: list[ToolMeta] = [
    ToolMeta(
        name="parking_zones",
        description=(
            "Dubai Parkin parking zones, tariffs (5% VAT from June 2026), free "
            "periods, and mParking SMS shortcode (7275). Note: NOT 'Mawaqif' "
            "which is Abu Dhabi."
        ),
        feature="parkin",
        tier=TIER_BIZ,
        tags=[
            "parking",
            "parkin",
            "dubai parking",
            "mparking",
            "tariff",
            "zone",
            "7275",
            "park",
            "rta",
            "vat",
            "cashless",
        ],
    ),
    ToolMeta(
        name="nol_card_guide",
        description="Nol card types and RTA fare structure (Silver, Gold, Blue, Red, PoD).",
        feature="parkin",
        tier=TIER_BIZ,
        tags=[
            "nol",
            "nol card",
            "rta",
            "fare",
            "metro",
            "bus",
            "tram",
            "silver",
            "gold",
            "blue",
            "balance",
        ],
    ),
]

get_tool_discovery().register_many(_TOOLS)
