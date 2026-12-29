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

    base = registration["government_fee_breakdown_aed"]
    regular = int(base["regular_examination"])
    exam = int(cr_102["key_fees_aed"]["expedited_one_day_examination"]) if expedited else regular
    discount_pct = int(cr_102["sme_discount_pct"]) if is_sme else 0
    fees = {
        key: int(amount) * (100 - discount_pct) / 100
        for key, amount in {
            "examination": exam,
            "publication": base["publication"],
            "final_registration": base["final_registration"],
        }.items()
    }
    total = sum(fees.values())
    exam_days = registration[
        "expedited_examination_service_target_working_days"
        if expedited
        else "examination_service_target_working_days"
    ]
    timeline = (
        "Expedited examination takes one business day. The publication and objection "
        "periods still apply. Pay the final fee after the objection period."
        if expedited
        else registration["timeline_note"]
    )

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "authority": _block("authority"),
                "search": trademark.get("search"),
                "process_steps": registration.get("process_steps", []),
                "government_fee_breakdown_aed": base,
                "selected_fees_aed": fees,
                "fee_scope": "One trademark class. Excludes inquiry, agent, legal and late fees.",
                "requirements": registration["requirements"],
                "deadlines": registration["deadlines"],
                "late_payment_fines_aed": registration["late_payment_fines_aed"],
                "examination_service_target_working_days": exam_days,
                "opposition_period_days": registration.get("opposition_period_days"),
                "certificate_issuance_within_days_after_opposition_period": registration.get(
                    "certificate_issuance_within_days_after_opposition_period"
                ),
                "timeline_note": timeline,
                "estimated_total_aed": {"min": total, "max": total},
                "expedited_examination": expedited,
                "expedited_examination_surcharge_aed": (
                    (exam - regular) * (100 - discount_pct) / 100
                ),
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
