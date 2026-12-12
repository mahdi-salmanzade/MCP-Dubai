"""FastMCP server for createapps."""

from __future__ import annotations

from fastmcp import FastMCP

from mcp_dubai._shared.discovery import TIER_BIZ, ToolMeta, get_tool_discovery
from mcp_dubai.biz.createapps import tools

mcp: FastMCP = FastMCP("createapps")


@mcp.tool
async def createapps_championship() -> dict[str, object]:
    """
    Return the concluded Create Apps Championship Cycle 3 schedule and winners.

    See submission_guide for the successor Create AI Agents Championship.
    """
    return await tools.createapps_championship()


@mcp.tool
async def submission_guide() -> dict[str, object]:
    """
    Return Create Apps guidance and the full program list, including
    Create AI Agents Championship registration, eligibility, and prizes.
    """
    return await tools.submission_guide()


_TOOLS: list[ToolMeta] = [
    ToolMeta(
        name="createapps_championship",
        description="Create Apps Championship Cycle 3 timeline, finalists and winners.",
        feature="createapps",
        tier=TIER_BIZ,
        tags=[
            "create apps",
            "createapps",
            "championship",
            "dcde",
            "competition",
            "prize",
            "finals",
            "app developer",
        ],
    ),
    ToolMeta(
        name="submission_guide",
        description=(
            "Create Apps submission guidance and Create AI Agents Championship "
            "registration, eligibility, timeline and prizes."
        ),
        feature="createapps",
        tier=TIER_BIZ,
        tags=[
            "submission",
            "create apps",
            "create ai agents",
            "championship",
            "registration",
            "evaluation criteria",
            "application",
            "guide",
            "app developer",
        ],
    ),
]

get_tool_discovery().register_many(_TOOLS)
