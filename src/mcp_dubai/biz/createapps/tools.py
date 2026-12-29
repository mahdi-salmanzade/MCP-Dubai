"""createapps tool functions."""

from __future__ import annotations

from typing import Any

from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("createapps.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("createapps", KNOWLEDGE)


def _block(name: str) -> dict[str, Any]:
    item = _DATA.get(name, {})
    return item if isinstance(item, dict) else {}


def _list(name: str) -> list[dict[str, Any]]:
    item = _DATA.get(name, [])
    return list(item) if isinstance(item, list) else []


async def createapps_championship() -> dict[str, object]:
    """
    Return Create Apps Championship details for the current cycle.

    Cycle 3 launched 12 October 2025 and concluded with the finals on
    7 October 2026; winners are in the returned record. No Cycle 4 is
    announced: the successor Create AI Agents Championship launched the same
    day and is listed among the programmes in submission_guide.
    """
    programs = _list("programs")
    for p in programs:
        if str(p.get("id", "")) == "championship":
            return (
                ToolResponse[dict[str, object]]
                .ok(
                    {
                        "championship": p,
                        "initiative": _block("initiative"),
                    },
                    knowledge=KNOWLEDGE,
                )
                .model_dump()
            )

    return (
        ToolResponse[dict[str, object]]
        .fail(error="Championship entry not found in curated dataset")
        .model_dump()
    )


async def submission_guide() -> dict[str, object]:
    """
    Return submission guidance for Create Apps Championship and other programs.

    Includes the successor AI agent programme's registration and submission
    deadlines, preparation guidance and organiser URL.
    """
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "initiative": _block("initiative"),
                "submission_guide": _block("submission_guide"),
                "all_programs": _list("programs"),
                "contact": _block("contact"),
                "api_status": _block("api_status"),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
