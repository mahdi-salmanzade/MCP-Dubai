"""funding tool functions."""

from __future__ import annotations

from typing import Any

from mcp_dubai._shared.constants import uae_today
from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("funding.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("funding", KNOWLEDGE)


def _list(name: str) -> list[dict[str, Any]]:
    items = _DATA.get(name, [])
    return list(items) if isinstance(items, list) else []


VALID_STAGES = {"pre_seed", "seed", "series_a", "series_b", "growth"}
VALID_SECTORS = {
    "tech",
    "saas",
    "fintech",
    "ai",
    "marketplace",
    "consumer",
    "healthtech",
    "edtech",
    "logistics",
    "deeptech",
    "cleantech",
    "media",
    "design",
    "general",
}
VALID_GRANT_TYPES = {
    "accelerator_support_and_credit_guarantee",
    "business_loans_and_nonfinancial_support",
    "support_programs_and_loan_route",
    "venture_fund",
}


def _cohort_status(record: dict[str, Any]) -> dict[str, Any]:
    cohort = record.get("current_cohort")
    if not cohort or cohort.get("application_deadline_status") != "open":
        return record
    # Hub71 publishes only a month. Do not assume the cohort accepts entries
    # until the last day or carry the open flag into the following month.
    if cohort.get("application_deadline_precision") != "month":
        return record
    today = uae_today().isoformat()
    month = today[:7]
    deadline = cohort["application_deadline"]
    if month < deadline:
        return record
    status = "check_deadline" if month == deadline else "deadline_passed"
    return {
        **record,
        "current_cohort": {**cohort, "application_deadline_status": status, "status_as_of": today},
    }


async def accelerator_search(
    sector: str | None = None,
    free_only: bool = False,
    location: str | None = None,
) -> dict[str, object]:
    """
    Search UAE accelerators and incubators by sector and cost.

    Args:
        sector: Optional sector filter (substring on best_for and tags).
        free_only: True to return only accelerators explicitly verified with
            ``is_free: true``. Records with paid, equity-linked, subsidized,
            or unknown cost are excluded.
        location: Optional location filter (e.g., "Dubai", "Abu Dhabi").
    """
    accelerators = _list("accelerators")
    matching: list[dict[str, Any]] = []

    for acc in accelerators:
        if sector:
            needle = sector.lower()
            best_for = acc.get("best_for", [])
            if not isinstance(best_for, list):
                best_for = []
            best_for_str = " ".join(str(b).lower() for b in best_for)
            if needle not in best_for_str:
                continue

        if free_only and acc.get("is_free") is not True:
            continue

        if location:
            acc_loc = str(acc.get("location", "")).lower()
            if location.lower() not in acc_loc:
                continue

        matching.append(_cohort_status(acc))

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(matching),
                "accelerators": matching,
                "excluded_with_reason": _list("accelerators_excluded_with_reason"),
                "filters": {
                    "sector": sector,
                    "free_only": free_only,
                    "location": location,
                },
                "free_only_semantics": (
                    "Only records explicitly verified as is_free=true are included; "
                    "unknown, subsidized, paid, and equity-linked programs are excluded."
                ),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def vc_list(
    stage: str | None = None,
    sector: str | None = None,
) -> dict[str, object]:
    """
    List UAE / MENA active VCs, optionally filtered by stage focus or sector.

    Args:
        stage: Optional stage filter, one of pre_seed, seed, series_a,
            series_b, growth.
        sector: Optional sector substring filter on the VC's sector list.
    """
    vcs = _list("vcs")
    matching: list[dict[str, Any]] = []

    stage_label_map = {
        "pre_seed": "Pre-seed",
        "seed": "Seed",
        "series_a": "Series A",
        "series_b": "Series B",
        "growth": "Series B+",
    }

    for vc in vcs:
        if stage:
            if stage not in VALID_STAGES:
                return (
                    ToolResponse[dict[str, object]]
                    .fail(error=f"stage must be one of {sorted(VALID_STAGES)}, got {stage!r}")
                    .model_dump()
                )
            stage_label = stage_label_map.get(stage, stage)
            stages = vc.get("stage_focus", [])
            if not isinstance(stages, list):
                stages = []
            if stage_label not in stages:
                continue

        if sector:
            sectors = vc.get("sectors", [])
            if not isinstance(sectors, list):
                sectors = []
            sector_str = " ".join(str(s).lower() for s in sectors)
            if sector.lower() not in sector_str:
                continue

        matching.append(vc)

    excluded = _list("vcs_excluded_with_reason")

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(matching),
                "vcs": matching,
                "excluded_with_reason": excluded,
                "filters": {"stage": stage, "sector": sector},
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def grant_programs(
    grant_type: str | None = None,
) -> dict[str, object]:
    """
    List UAE government grant and funding support programs.

    Args:
        grant_type: Optional filter, e.g.,
            "accelerator_support_and_credit_guarantee", "venture_fund",
            "support_programs_and_loan_route", or
            "business_loans_and_nonfinancial_support".
    """
    grants = _list("grants")
    matching = grants
    # Accept the previous Khalifa Fund lookup key without promising a zero rate.
    if grant_type == "interest_free_business_loans_and_nonfinancial_support":
        grant_type = "business_loans_and_nonfinancial_support"
    if grant_type:
        if grant_type not in VALID_GRANT_TYPES:
            return (
                ToolResponse[dict[str, object]]
                .fail(
                    error=(
                        f"grant_type must be one of {sorted(VALID_GRANT_TYPES)}, got {grant_type!r}"
                    ),
                    knowledge=KNOWLEDGE,
                )
                .model_dump()
            )
        matching = [g for g in grants if g.get("type") == grant_type]

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(matching),
                "grants": matching,
                "filter": {"grant_type": grant_type},
                "funding_types_note": _DATA["government_programs_note"],
                "warning": (
                    "MBRIF's Innovation Accelerator provides no direct funding. "
                    "Its separate Guarantee Scheme facilitates bank finance "
                    "through a government-backed credit guarantee; Accelerator "
                    "membership does not guarantee support from that scheme."
                ),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
