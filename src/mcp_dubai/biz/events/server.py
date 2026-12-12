"""FastMCP server for events."""

from __future__ import annotations

from fastmcp import FastMCP

from mcp_dubai._shared.discovery import TIER_BIZ, ToolMeta, get_tool_discovery
from mcp_dubai.biz.events import tools

mcp: FastMCP = FastMCP("events")


@mcp.tool
async def startup_events(category: str | None = None) -> dict[str, object]:
    """
    List Dubai and UAE startup and tech events.

    Args:
        category: Optional substring filter on event type or name.
    """
    return await tools.startup_events(category=category)


@mcp.tool
async def gitex_info() -> dict[str, object]:
    """
    Return the GITEX Global 2026 schedule and venues, plus the announced
    dates for the next edition.
    """
    return await tools.gitex_info()


@mcp.tool
async def ens_calendar() -> dict[str, object]:
    """
    Return the Expand North Star 2026 calendar and Supernova 0X details,
    including the application window, competition stages and advertised
    cash and in-kind prizes.
    """
    return await tools.ens_calendar()


_TOOLS: list[ToolMeta] = [
    ToolMeta(
        name="startup_events",
        description="List Dubai and UAE startup, tech, and retail calendar events with dates, venues, and links.",
        feature="events",
        tier=TIER_BIZ,
        tags=[
            "event",
            "startup event",
            "conference",
            "expand north star",
            "ens",
            "gitex",
            "step",
            "aim congress",
            "world governments summit",
            "dubai ai week",
            "dubai ai festival",
            "fintech summit",
            "airshow",
            "wetex",
            "fitness challenge",
            "dsf",
            "dss",
            "retail festival",
        ],
    ),
    ToolMeta(
        name="gitex_info",
        description="GITEX Global 2026 schedule and venues in Dubai, plus the 2027 dates.",
        feature="events",
        tier=TIER_BIZ,
        tags=["gitex", "tech conference", "dwtc", "expo city", "dubai", "2026", "2027"],
    ),
    ToolMeta(
        name="ens_calendar",
        description="Expand North Star 2026 calendar, applications, and Supernova 0X format.",
        feature="events",
        tier=TIER_BIZ,
        tags=[
            "expand north star",
            "ens",
            "supernova",
            "0x",
            "december 2026",
            "dwtc",
            "kaoun",
            "expo city",
            "dubai",
            "startup event",
        ],
    ),
]

get_tool_discovery().register_many(_TOOLS)
