"""free_zones tool functions."""

from __future__ import annotations

from typing import Any

from mcp_dubai._shared.constants import uae_today
from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file
from mcp_dubai.biz.free_zones.pricing import initial_aed, package_for_quota

_DATA = load_data_file("free_zones.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("free_zones", KNOWLEDGE)


def _all_free_zones() -> list[dict[str, Any]]:
    items = _DATA.get("free_zones", [])
    return list(items) if isinstance(items, list) else []


def _all_offshore() -> list[dict[str, Any]]:
    items = _DATA.get("offshore", [])
    return list(items) if isinstance(items, list) else []


async def list_free_zones() -> dict[str, object]:
    """
    List every Dubai free zone in the curated dataset, plus the free zone
    to mainland permit regime (ECR 11 of 2025) and 2026 zone developments.
    """
    free_zones = _all_free_zones()
    mainland = _DATA.get("freezone_to_mainland", {})
    developments = _DATA.get("developments_2026", [])
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(free_zones),
                "free_zones": [
                    {
                        "id": fz.get("id"),
                        "name": fz.get("name"),
                        "sector": fz.get("sector"),
                        "location": fz.get("location"),
                        "initial_license_aed": initial_aed(fz),
                        "license_price_as_of": fz["license"]["as_of"],
                        "price_status": fz["license"]["price_status"],
                        "source_urls": fz.get("source_urls", []),
                    }
                    for fz in free_zones
                ],
                "freezone_to_mainland": mainland if isinstance(mainland, dict) else {},
                "developments_2026": developments if isinstance(developments, list) else [],
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def free_zone_details(free_zone_id: str) -> dict[str, object]:
    """Return the full curated record for a single free zone by id."""
    if not free_zone_id:
        return (
            ToolResponse[dict[str, object]]
            .fail(error="free_zone_id must not be empty")
            .model_dump()
        )

    needle = free_zone_id.strip().lower()
    for fz in _all_free_zones():
        if str(fz.get("id", "")).lower() == needle:
            # A campaign is separate from the standard fee. Re-evaluate the
            # deadlines on each call, even in a long-running server.
            promo = fz["license"].get("promotion")
            if promo:
                today = uae_today().isoformat()
                fz = {
                    **fz,
                    "license": {
                        **fz["license"],
                        "promotion": {
                            **promo,
                            "first_stage_deadline_passed": today > promo["first_stage_deadline"],
                            "second_stage_deadline_passed": today > promo["second_stage_deadline"],
                        },
                    },
                }
            return ToolResponse[dict[str, object]].ok(fz, knowledge=KNOWLEDGE).model_dump()

    valid_ids = sorted(str(fz.get("id", "")) for fz in _all_free_zones())
    return (
        ToolResponse[dict[str, object]]
        .fail(error=f"Unknown free_zone_id {free_zone_id!r}. Valid: {valid_ids}")
        .model_dump()
    )


async def compare_free_zones(
    activity: str | None = None,
    budget_aed: int | None = None,
    visa_count: int = 1,
    needs_physical_office: bool = False,
    sector: str | None = None,
    limit: int = 5,
) -> dict[str, object]:
    """
    Compare Dubai free zones for a specific use case. Filters by budget,
    visa quota, office requirements, and sector. Activity is informational.
    Budgeted searches require a published price for the selected package.
    Unquoted fees and visa issuance are additional.
    """
    if visa_count < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"visa_count must be >= 0, got {visa_count}")
            .model_dump()
        )
    if budget_aed is not None and budget_aed < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"budget_aed must be >= 0, got {budget_aed}")
            .model_dump()
        )
    if limit < 1 or limit > 50:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"limit must be 1 to 50, got {limit}")
            .model_dump()
        )

    candidates: list[dict[str, Any]] = []
    for fz in _all_free_zones():
        price = package_for_quota(fz, visa_count)
        if price is None:
            continue
        subtotal = price["known_first_year_subtotal_aed"]
        if budget_aed is not None and (subtotal is None or subtotal > budget_aed):
            continue

        # Office filter (needs_physical_office=True excludes virtual-only zones)
        office_block = fz.get("office", {})
        if needs_physical_office and isinstance(office_block, dict):
            options = office_block.get("options", [])
            if isinstance(options, list) and not any(
                o in {"flexi", "coworking", "private", "warehouse", "studio", "clinic"}
                for o in options
            ):
                continue

        # Sector filter (substring on tags + sector)
        if sector:
            sector_lower = sector.lower()
            tags = fz.get("tags", [])
            sector_str = str(fz.get("sector", "")).lower()
            tags_str = " ".join(str(t).lower() for t in tags) if isinstance(tags, list) else ""
            if sector_lower not in sector_str and sector_lower not in tags_str:
                continue

        candidates.append(
            {
                "id": fz.get("id"),
                "name": fz.get("name"),
                "sector": fz.get("sector"),
                **price,
                "restrictions": fz.get("restrictions", []),
                "source_urls": fz["source_urls"],
                "bank_acceptance": fz["banking"]["acceptance"],
                "best_for": fz.get("best_for", []),
            }
        )

    candidates.sort(
        key=lambda c: (
            c["price_requires_quote"],
            c["known_first_year_subtotal_aed"] or float("inf"),
        )
    )
    top = candidates[:limit]

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(top),
                "filters": {
                    "activity": activity,
                    "budget_aed": budget_aed,
                    "visa_count": visa_count,
                    "needs_physical_office": needs_physical_office,
                    "sector": sector,
                },
                "free_zones": top,
                "budget_scope": (
                    "Published licence or package, plus known Meydan visa allocations "
                    "or DIFC Innovation registration and one desk for 12 months. "
                    "Excludes unquoted fees, VAT, visa issuance and other premises. "
                    "No conditional discounts applied. Budget filters exclude historical "
                    "and quote-only prices. A null visa maximum needs authority confirmation."
                ),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def list_offshore() -> dict[str, object]:
    """List the Dubai-relevant offshore options (RAK ICC, JAFZA Offshore)."""
    offshore = _all_offshore()
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {"count": len(offshore), "offshore": offshore},
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
