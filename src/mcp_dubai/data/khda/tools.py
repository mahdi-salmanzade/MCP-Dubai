"""KHDA school search tools (curated snapshot, no network)."""

from __future__ import annotations

from mcp_dubai._shared.schemas import ToolResponse
from mcp_dubai.data.khda.snapshot import (
    SCHOOLS,
    SNAPSHOT_DATE,
    TARGETED_CORRECTION_DATE,
    VALID_RATINGS,
)

_SOURCE = "KHDA curated snapshot"


def _area_key(area: str) -> str:
    """Match common transliterations while returning KHDA's spelling."""
    return (
        area.casefold()
        .replace("sufouh", "safouh")
        .replace("jebel ali", "jabal ali")
        .replace("nadd al", "nad al")
        .replace("sheba", "shiba")
    )


def _fail(error: str) -> dict[str, object]:
    return (
        ToolResponse[dict[str, object]]
        .fail(error=error, source=_SOURCE, retrieved_at=SNAPSHOT_DATE)
        .model_dump()
    )


def _ok(data: dict[str, object]) -> dict[str, object]:
    payload: dict[str, object] = {
        "full_snapshot_date": SNAPSHOT_DATE,
        "targeted_correction_date": TARGETED_CORRECTION_DATE,
        **data,
    }
    return (
        ToolResponse[dict[str, object]]
        .ok(payload, source=_SOURCE, retrieved_at=SNAPSHOT_DATE)
        .model_dump()
    )


async def khda_search_school(
    name: str | None = None,
    area: str | None = None,
    curriculum: str | None = None,
    rating: str | None = None,
    max_fee_aed: int | None = None,
    limit: int = 20,
) -> dict[str, object]:
    """
    Search Dubai private schools by name, area, curriculum, rating, or fee.

    All filters are case-insensitive substring matches except `rating`
    (exact match) and `max_fee_aed` (numeric ceiling on the fees_min_aed
    column).
    """
    if rating is not None and rating not in VALID_RATINGS:
        return _fail(f"rating must be one of {sorted(VALID_RATINGS)}, got {rating!r}")
    if limit < 1 or limit > 200:
        return _fail(f"limit must be 1 to 200, got {limit}")

    results = list(SCHOOLS)

    if name:
        needle = name.lower()
        results = [s for s in results if needle in s["name"].lower()]
    if area:
        needle = _area_key(area)
        results = [s for s in results if needle in _area_key(s["area"])]
    if curriculum:
        needle = curriculum.lower()
        results = [s for s in results if needle in s["curriculum"].lower()]
    if rating:
        results = [s for s in results if s["rating"] == rating]
    if max_fee_aed is not None:
        results = [s for s in results if s["fees_min_aed"] <= max_fee_aed]

    results = results[:limit]

    return _ok(
        {
            "count": len(results),
            "schools": results,
            "note": (
                f"Curated Dubai school sample checked {SNAPSHOT_DATE}. "
                "Fees span KHDA annual tuition rows across grades and curricula. "
                "A fee ceiling tests the cheapest grade only. Check the school link "
                "and KHDA fact sheet for your grade, year and additional charges. "
                "Ratings refer to the inspection year shown."
            ),
        }
    )


async def khda_list_curricula() -> dict[str, object]:
    """List all unique curricula present in the snapshot."""
    curricula = sorted({s["curriculum"] for s in SCHOOLS})
    return _ok(
        {
            "count": len(curricula),
            "curricula": curricula,
            "note": f"Curricula in the KHDA sample checked {SNAPSHOT_DATE}.",
        }
    )


async def khda_list_areas() -> dict[str, object]:
    """List all unique areas present in the snapshot."""
    areas = sorted({s["area"] for s in SCHOOLS})
    return _ok(
        {
            "count": len(areas),
            "areas": areas,
            "note": f"Areas in the KHDA sample checked {SNAPSHOT_DATE}.",
        }
    )
