"""compliance tool functions."""

from __future__ import annotations

from typing import Any

from mcp_dubai._shared.constants import uae_today
from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("compliance.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("compliance", KNOWLEDGE)


def _block(name: str) -> dict[str, Any]:
    item = _DATA.get(name, {})
    return item if isinstance(item, dict) else {}


def _category_key(value: str) -> str:
    return "_".join(value.casefold().replace("_", " ").replace("-", " ").split())


async def aml_requirements(
    business_category: str = "general",
) -> dict[str, object]:
    """
    Return AML/CFT requirements applicable to a business category.

    Flag matches to DNFBP categories. The actual obligations depend on
    the activities and thresholds in the matching category notes.
    """
    aml = _block("aml_cft")
    dnfbp_list = aml.get("dnfbp_categories", [])
    if not isinstance(dnfbp_list, list):
        dnfbp_list = []

    # Substrings match unrelated categories and miss irregular plurals like "notaries".
    key = _category_key(business_category)
    matching = [
        cat
        for cat in dnfbp_list
        if isinstance(cat, dict)
        and key
        and (key == _category_key(cat.get("category", "")) or key in cat.get("aliases", ()))
    ]

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "business_category": business_category,
                "is_dnfbp": bool(matching),
                "assessment_scope": (
                    "is_dnfbp indicates a category match only. Check the activities and "
                    "thresholds in the notes before determining your obligations."
                ),
                "applies_to": aml.get("applies_to"),
                "matching_categories": matching,
                "all_dnfbp_categories": dnfbp_list,
                "source_urls": aml.get("source_urls", []),
                "law": aml.get("law"),
                "law_in_force_since": aml.get("law_in_force_since"),
                "implementing_regulation": aml.get("implementing_regulation"),
                "previous_law": aml.get("previous_law"),
                "key_changes_2025": aml.get("key_changes_2025"),
                "dfsa_alignment": aml.get("dfsa_alignment"),
                "regulator": aml.get("regulator"),
                "portal_url": aml.get("portal_url"),
                "moet_reporting_and_training": aml["moet_reporting_and_training"],
                "fines_aed": aml.get("fines_aed"),
                "vara_separate_note": aml.get("vara_separate"),
                "next_steps": (
                    [
                        "Check the matching activity and threshold with your regulator. "
                        "If covered, register on goAML at https://services.uaefiu.gov.ae/goaml/",
                        "Appoint a Money Laundering Reporting Officer (MLRO)",
                        "Implement KYC and Customer Due Diligence procedures",
                        "File an STR or SAR without delay when reasonable grounds exist.",
                    ]
                    if matching
                    else [
                        "No specific category matched. Review the listed activities with "
                        "your regulator before assuming an exemption."
                    ]
                ),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def emiratisation_requirements(
    employee_count: int | None = None,
) -> dict[str, object]:
    """
    Return MOHRE Emiratisation targets and non-compliance charges.

    Args:
        employee_count: Optional workforce size. When given, the response
            flags which band applies: "firms_50_plus" (1% semi-annual
            increase in skilled roles), "firms_20_to_49" (annual quota in
            14 selected sectors), or "none" (below 20 employees).
    """
    if employee_count is not None and employee_count < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"employee_count must be non-negative, got {employee_count}")
            .model_dump()
        )

    emiratisation = _block("emiratisation").copy()
    large = emiratisation["firms_50_plus"].copy()
    emiratisation["firms_50_plus"] = large
    latest_deadline = large["next_deadline"]
    if latest_deadline < uae_today().isoformat():
        large["next_deadline"] = None
        large["h2_2026_deadline_status"] = "Passed. Confirm later targets with MoHRE."
    applicable_band: str | None = None
    band_note: str | None = None
    if employee_count is not None:
        if employee_count >= 50:
            applicable_band = "firms_50_plus"
            charge = large.get("non_compliance_charge", {})
            charge = charge if isinstance(charge, dict) else {}
            # Read the deadlines from the pack rather than hardcoding them, so a
            # knowledge refresh moves the tool forward without a code change.
            band_note = (
                "The 2026 target was a 1% increase per half year in skilled roles. "
                f"The H1 deadline of {large.get('h1_2026_deadline', 'unknown')} has "
                f"passed. Unachieved positions attract AED "
                f"{charge.get('monthly_charge_aed_per_position', 10000):,} per month "
                f"from {charge.get('charged_from', 'unknown')}. "
            )
            if large["next_deadline"] is None:
                band_note += (
                    f"The last recorded deadline, {latest_deadline}, has also passed. "
                    "Check MoHRE for current targets."
                )
            else:
                band_note += f"The next deadline is {latest_deadline}."
        elif employee_count >= 20:
            applicable_band = "firms_20_to_49"
            band_note = (
                "Check MoHRE selection in the 14 sectors and current hiring and retention "
                "obligations. The recorded charges are for 2024 and 2025."
            )
        else:
            applicable_band = "none"
            band_note = (
                "Companies with fewer than 20 employees currently have no Emiratisation quota."
            )

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "employee_count": employee_count,
                "applicable_band": applicable_band,
                "band_note": band_note,
                **emiratisation,
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def ubo_filing_guide() -> dict[str, object]:
    """Return UBO filing requirements and threshold rules."""
    ubo = _block("ubo")
    return ToolResponse[dict[str, object]].ok(ubo, knowledge=KNOWLEDGE).model_dump()


async def pdpl_compliance(
    jurisdiction: str = "uae_federal",
) -> dict[str, object]:
    """
    Return data protection compliance details for a UAE jurisdiction.

    Args:
        jurisdiction: One of "uae_federal", "difc", "adgm".
    """
    valid = {"uae_federal", "difc", "adgm"}
    if jurisdiction not in valid:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"jurisdiction must be one of {sorted(valid)}, got {jurisdiction!r}")
            .model_dump()
        )

    pdpl = _block("pdpl")
    if jurisdiction == "uae_federal":
        block = pdpl["uae_federal"].copy()
        transition = block["regulator_transition"]
        block["regulator"] = transition[
            "successor"
            if uae_today().isoformat() >= transition["effective_from"]
            else "predecessor"
        ]
    elif jurisdiction == "difc":
        block = pdpl.get("difc_dpl", {})
    else:
        block = pdpl.get("adgm_dpr", {})

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {"jurisdiction": jurisdiction, **block}
            if isinstance(block, dict)
            else {"jurisdiction": jurisdiction},
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
