"""ip_trademark tool functions."""

from __future__ import annotations

from typing import Any

from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("ip_trademark.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("ip_trademark", KNOWLEDGE)


def _block(name: str) -> dict[str, Any]:
    item = _DATA.get(name, {})
    return item if isinstance(item, dict) else {}


async def trademark_registration(
    is_sme: bool = False,
    expedited: bool = False,
) -> dict[str, object]:
    """
    Return UAE trademark registration steps, fees, and timeline.

    Args:
        is_sme: True only if the applicant is a member of the UAE National
            Programme for SMEs and qualifies for its 50% fee reduction under
            Cabinet Resolution 102 of 2025.
        expedited: True for the AED 2,250 one-day expedited examination.
    """
    trademark = _block("trademark")
    registration = trademark.get("registration", {})
    cr_102 = trademark.get("cabinet_resolution_102_2025", {})

    fee_min = int(registration.get("fee_range_aed_min", 6500))
    fee_max = int(registration.get("fee_range_aed_max", 6500))

    expedited_surcharge = 0
    if expedited:
        cr_fees = cr_102.get("key_fees_aed", {}) if isinstance(cr_102, dict) else {}
        regular_examination = int(cr_fees.get("regular_examination", 750))
        expedited_examination = int(cr_fees.get("expedited_one_day_examination", 2250))
        expedited_surcharge = expedited_examination - regular_examination

    discount_pct = 0
    if is_sme and isinstance(cr_102, dict):
        discount_pct = int(cr_102.get("sme_discount_pct", 50))

    final_min = fee_min + expedited_surcharge
    final_max = fee_max + expedited_surcharge
    if discount_pct > 0:
        final_min = int(final_min * (100 - discount_pct) / 100)
        final_max = int(final_max * (100 - discount_pct) / 100)

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "authority": _block("authority"),
                "search": trademark.get("search"),
                "process_steps": registration.get("process_steps", []),
                "government_fee_breakdown_aed": registration.get(
                    "government_fee_breakdown_aed", {}
                ),
                "examination_service_target_working_days": registration.get(
                    "examination_service_target_working_days"
                ),
                "opposition_period_days": registration.get("opposition_period_days"),
                "certificate_issuance_within_days_after_opposition_period": registration.get(
                    "certificate_issuance_within_days_after_opposition_period"
                ),
                "timeline_note": registration.get("timeline_note"),
                "estimated_total_aed": {"min": final_min, "max": final_max},
                "expedited_examination": expedited,
                "expedited_examination_surcharge_aed": expedited_surcharge,
                "is_sme": is_sme,
                "sme_discount_applied_pct": discount_pct if discount_pct else 0,
                "cabinet_resolution_102_2025": cr_102,
                "wipo_madrid": trademark.get("wipo_madrid"),
                "source_urls": registration.get("source_urls", []),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def ip_protection(
    ip_type: str = "trademark",
) -> dict[str, object]:
    """
    Return UAE filing guidance and applicable industrial property exemptions.

    Args:
        ip_type: One of "trademark", "patent", "industrial_design", "copyright".
    """
    valid = {"trademark", "patent", "industrial_design", "copyright"}
    if ip_type not in valid:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"ip_type must be one of {sorted(valid)}, got {ip_type!r}")
            .model_dump()
        )

    details = _block(ip_type).copy()
    if ip_type in {"patent", "industrial_design"}:
        details["fee_exemptions"] = _block("industrial_property_fee_exemptions")

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "ip_type": ip_type,
                "authority": _block("authority"),
                "details": details,
                "api_status": _block("api_status"),
                "recommended_approach": _DATA.get("recommended_approach"),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
