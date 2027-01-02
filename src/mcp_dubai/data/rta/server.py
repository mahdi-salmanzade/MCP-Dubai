"""FastMCP server for RTA."""

from __future__ import annotations

from fastmcp import FastMCP

from mcp_dubai._shared.discovery import (
    TIER_DUBAI_PULSE,
    TIER_OPEN,
    ToolMeta,
    get_tool_discovery,
)
from mcp_dubai.data.rta import tools

mcp: FastMCP = FastMCP("rta")


@mcp.tool
async def rta_search_metro_stations(
    line: str | None = None,
    limit: int = 100,
) -> dict[str, object]:
    """
    Search Dubai Metro stations via Dubai Pulse.

    Tier 1, requires Dubai Pulse credentials.

    Covers operating lines only. Blue Line (under construction, opening
    2029-09-09) and Gold Line (approved 2026, opening 2032-09-09) stations
    are not in the dataset yet.

    Args:
        line: Optional line filter (Red, Green, Route 2020).
        limit: Max records.
    """
    return await tools.rta_search_metro_stations(line=line, limit=limit)


@mcp.tool
async def rta_search_bus_routes(
    route_number: str | None = None,
    origin: str | None = None,
    limit: int = 100,
) -> dict[str, object]:
    """
    Search Dubai bus routes via Dubai Pulse.

    Tier 1, requires Dubai Pulse credentials.
    """
    return await tools.rta_search_bus_routes(route_number=route_number, origin=origin, limit=limit)


@mcp.tool
async def rta_salik_tariff() -> dict[str, object]:
    """
    Return Salik toll tariff reference data.

    Tier 1, requires Dubai Pulse credentials.

    From 2026-06-01 a 5% VAT applies to tolls and tag activation fees
    (AED 4 becomes AED 4.20, peak AED 6 becomes AED 6.30); the response
    includes the VAT-inclusive amounts.

    Rows cover reporting months. This tool cannot retrieve account information.
    """
    return await tools.rta_salik_tariff()


@mcp.tool
async def rta_gtfs_static_url() -> dict[str, object]:
    """
    Get the public Data Dubai page for the Dubai RTA static GTFS feed.

    Open dataset_page and select Download without signing in. Direct file
    links expire, so download_url is null. The archive details and calendar
    dates come from the last verification. This tool runs offline.
    """
    return await tools.rta_gtfs_static_url()


_TOOLS: list[ToolMeta] = [
    ToolMeta(
        name="rta_search_metro_stations",
        description="Search Dubai Metro stations (Red, Green, Route 2020) via Dubai Pulse.",
        feature="rta",
        tier=TIER_DUBAI_PULSE,
        requires_auth=True,
        tags=[
            "rta",
            "metro",
            "dubai metro",
            "red line",
            "green line",
            "route 2020",
            "station",
            "transit",
            "transport",
            "dubai pulse",
        ],
    ),
    ToolMeta(
        name="rta_search_bus_routes",
        description="Search Dubai bus routes via Dubai Pulse.",
        feature="rta",
        tier=TIER_DUBAI_PULSE,
        requires_auth=True,
        tags=["rta", "bus", "route", "dubai", "transit", "transport", "dubai pulse"],
    ),
    ToolMeta(
        name="rta_salik_tariff",
        description="Salik toll tariff reference (the only public Salik dataset).",
        feature="rta",
        tier=TIER_DUBAI_PULSE,
        requires_auth=True,
        tags=["salik", "toll", "rta", "tariff", "dubai", "dubai pulse"],
    ),
    ToolMeta(
        name="rta_gtfs_static_url",
        description="Dubai RTA static GTFS dataset page, download steps and service dates.",
        feature="rta",
        tier=TIER_OPEN,
        requires_auth=False,
        tags=["gtfs", "rta", "transit feed", "7z", "download", "static", "feed"],
    ),
]

get_tool_discovery().register_many(_TOOLS)
