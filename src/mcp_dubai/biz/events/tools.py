"""events tool functions."""

from __future__ import annotations

from typing import Any

from mcp_dubai._shared.constants import uae_today
from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("events.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("events", KNOWLEDGE)


def _all_events() -> list[dict[str, Any]]:
    items = _DATA.get("events", [])
    if not isinstance(items, list):
        return []
    today = uae_today().isoformat()
    # Expire active listings without assuming that a scheduled event took place.
    return [
        {**item, "status": "dates_passed", "status_as_of": today}
        if item.get("status") == "in_progress" and item["dates"]["end"] < today
        else item
        for item in items
    ]


async def startup_events(category: str | None = None) -> dict[str, object]:
    """
    List Dubai and UAE startup and tech events.

    Args:
        category: Optional substring filter on event type or name.
    """
    events = _all_events()
    if category:
        needle = category.lower()
        events = [
            e
            for e in events
            if needle in str(e.get("type", "")).lower()
            or needle in str(e.get("name", "")).lower()
            or needle in str(e.get("tagline", "")).lower()
        ]

    payload: dict[str, object] = {"count": len(events), "events": events}
    for note_key in ("venue_shift", "data_availability"):
        note = _DATA.get(note_key)
        if isinstance(note, dict):
            payload[note_key] = note

    return (
        ToolResponse[dict[str, object]]
        .ok(
            payload,
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def gitex_info() -> dict[str, object]:
    """Return the GITEX Global 2026 details and the announced 2027 dates."""
    events = _all_events()
    for e in events:
        if str(e.get("id", "")) == "gitex_global_2026":
            return ToolResponse[dict[str, object]].ok(e, knowledge=KNOWLEDGE).model_dump()
    return (
        ToolResponse[dict[str, object]]
        .fail(error="GITEX 2026 entry not found in curated dataset")
        .model_dump()
    )


async def ens_calendar() -> dict[str, object]:
    """Return Expand North Star 2026 calendar, application window, and venue."""
    events = _all_events()
    for e in events:
        if str(e.get("id", "")) == "expand_north_star_2026":
            return ToolResponse[dict[str, object]].ok(e, knowledge=KNOWLEDGE).model_dump()
    return (
        ToolResponse[dict[str, object]]
        .fail(error="Expand North Star 2026 entry not found in curated dataset")
        .model_dump()
    )
