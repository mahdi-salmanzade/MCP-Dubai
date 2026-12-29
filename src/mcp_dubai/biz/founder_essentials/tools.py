"""founder_essentials tool functions."""

from __future__ import annotations

from typing import Any

from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("founder_essentials.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("founder_essentials", KNOWLEDGE)


def _block(name: str) -> dict[str, Any]:
    item = _DATA.get(name, {})
    return item if isinstance(item, dict) else {}


def _list_block(name: str) -> list[dict[str, Any]]:
    item = _DATA.get(name, [])
    return list(item) if isinstance(item, list) else []


VALID_DOCUMENT_TYPES = {
    "personal",
    "commercial",
    "degree",
    "marriage",
    "birth",
    "power_of_attorney",
    "personal_power_of_attorney",
    "commercial_power_of_attorney",
    "general_power_of_attorney",
}


async def attestation_guide(
    document_type: str = "personal",
    home_country: str | None = None,
) -> dict[str, object]:
    """
    Walk through the UAE attestation chain for a foreign document.

    Requirements depend on document origin, type, mission and receiving
    authority. Return the illustrative chain with current MoFA route guidance.
    """
    if document_type not in VALID_DOCUMENT_TYPES:
        return (
            ToolResponse[dict[str, object]]
            .fail(
                error=(
                    f"document_type must be one of {sorted(VALID_DOCUMENT_TYPES)}, "
                    f"got {document_type!r}"
                )
            )
            .model_dump()
        )

    attestation = _block("attestation")
    chain = attestation.get("legalization_chain", [])
    fees = attestation.get("fees", {})

    # The MoFA FAQ groups general and commercial powers together, separately
    # from personal ones. An unspecified power cannot be priced reliably.
    is_commercial: bool | None = document_type in {
        "commercial",
        "commercial_power_of_attorney",
        "general_power_of_attorney",
    }
    fee_aed = fees["commercial_document_aed" if is_commercial else "personal_document_aed"]
    if document_type == "power_of_attorney":
        is_commercial = None
        fee_aed = None

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "uae_apostille_member": attestation.get("uae_apostille_member", False),
                "apostille_correction_note": attestation.get("apostille_correction_note", ""),
                "document_type": document_type,
                "home_country": home_country,
                "is_commercial": is_commercial,
                "legalization_chain": chain,
                "legalization_chain_note": attestation.get("legalization_chain_note"),
                "digital_attestation": attestation.get("digital_attestation"),
                "estimated_mofa_fee_aed": fee_aed,
                "fee_scope_note": fees.get("scope_note"),
                "source_urls": attestation.get("source_urls", []),
                "timeline_weeks_min": attestation.get("timeline_weeks_min"),
                "timeline_weeks_max": attestation.get("timeline_weeks_max"),
                "timeline_note": attestation.get("timeline_note"),
                "portals": attestation.get("portals", []),
                "tip": (
                    "Check the issuing-country UAE mission and the receiving "
                    "authority before arranging attestation. MoFA determines the "
                    "digital or approved-courier route for eligible UAE-issued "
                    "documents; foreign documents follow mission-specific procedures."
                ),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def pro_services_estimate(
    visas_per_year: int = 2,
    license_renewals_per_year: int = 1,
    use_retainer: bool = False,
) -> dict[str, object]:
    """Estimate annual PRO service cost based on the curated price ranges."""
    if visas_per_year < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"visas_per_year must be >= 0, got {visas_per_year}")
            .model_dump()
        )
    if license_renewals_per_year < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"license_renewals_per_year must be >= 0, got {license_renewals_per_year}")
            .model_dump()
        )

    pro = _block("pro_services")

    providers = pro["provider_examples"]
    # Use one provider per scenario so the range never combines unrelated fees.
    totals = [
        visas_per_year * p["employment_visa_aed"]
        + license_renewals_per_year * p["trade_licence_renewal_aed"]
        for p in providers
    ]
    monthly = [p["monthly_retainer_aed"] for p in providers]
    per_tx_total_min, per_tx_total_max = min(totals), max(totals)
    retainer_total_min, retainer_total_max = min(monthly) * 12, max(monthly) * 12

    if use_retainer or retainer_total_max < per_tx_total_min:
        recommendation = "monthly_retainer"
        cost_min = retainer_total_min
        cost_max = retainer_total_max
    else:
        recommendation = "per_transaction"
        cost_min = per_tx_total_min
        cost_max = per_tx_total_max

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "recommendation": recommendation,
                "annual_cost_aed": {"min": cost_min, "max": cost_max},
                "per_transaction_estimate_aed": {
                    "min": per_tx_total_min,
                    "max": per_tx_total_max,
                },
                "monthly_retainer_estimate_aed": {
                    "min": retainer_total_min,
                    "max": retainer_total_max,
                },
                "retainer_period_note": (
                    "monthly_retainer_estimate_aed is the 12-month total. "
                    "Compare the monthly rates and plan limits in provider_examples. "
                    "Unless requested, a retainer is suggested only if both base plans "
                    "cost less than the lowest per-transaction total before extras."
                ),
                "provider_examples": providers,
                "pricing_as_of": pro["pricing_as_of"],
                "what_a_pro_does": pro.get("what_a_pro_does", []),
                "pricing_basis": pro.get("pricing_basis"),
                "source_urls": pro.get("source_urls", []),
                "inputs": {
                    "visas_per_year": visas_per_year,
                    "license_renewals_per_year": license_renewals_per_year,
                    "use_retainer": use_retainer,
                },
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def legal_translation_estimate(
    pages: int,
    same_day: bool = False,
) -> dict[str, object]:
    """Estimate legal translation cost based on page count and urgency."""
    if pages < 1:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"pages must be >= 1, got {pages}")
            .model_dump()
        )

    lt = _block("legal_translation")
    page_min = int(lt.get("price_per_page_aed_min", 50))
    page_max = int(lt.get("price_per_page_aed_max", 150))

    cost_min: float = pages * page_min
    cost_max: float = pages * page_max

    if same_day:
        uplift_min = float(lt["same_day_uplift_pct_min"]) / 100
        uplift_max = float(lt["same_day_uplift_pct_max"]) / 100
        cost_min = round(cost_min * (1 + uplift_min), 2)
        cost_max = round(cost_max * (1 + uplift_max), 2)

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "pages": pages,
                "same_day": same_day,
                "estimated_cost_aed": {"min": cost_min, "max": cost_max},
                "registry": lt.get("registry"),
                "registry_url": lt.get("registry_url"),
                "registry_note": lt.get("registry_note"),
                "pricing_basis": lt.get("pricing_basis"),
                "pricing_as_of": lt["pricing_as_of"],
                "source_urls": lt.get("source_urls", []),
                "important": lt.get("approved_translators_scope"),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def chamber_of_commerce_info() -> dict[str, object]:
    """Return Dubai Chamber of Commerce membership and CoO details."""
    return (
        ToolResponse[dict[str, object]]
        .ok(
            _block("chamber_of_commerce"),
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def setup_timeline_estimate() -> dict[str, object]:
    """Return realistic end-to-end timelines for a Dubai setup."""
    return (
        ToolResponse[dict[str, object]]
        .ok(
            _block("timelines"),
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def common_founder_mistakes(category: str | None = None) -> dict[str, object]:
    """List the 10 curated founder mistakes."""
    mistakes = _list_block("common_mistakes")
    if category:
        needle = category.lower()
        mistakes = [
            m
            for m in mistakes
            if needle in str(m.get("title", "")).lower() or needle in str(m.get("id", "")).lower()
        ]
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {"count": len(mistakes), "mistakes": mistakes},
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
