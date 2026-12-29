"""
setup_advisor decision tree.

Pure functions, no FastMCP imports. Exercises:
- Pattern 1: per-domain KNOWLEDGE constant + ToolResponse envelope
- Pattern 3: load curated JSON via the loader

The KNOWLEDGE constant is registered with the shared registry at module
import time so `get_knowledge_status()` reflects setup_advisor freshness.
"""

from __future__ import annotations

from typing import Any

from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import load_data_file
from mcp_dubai.biz.free_zones.pricing import package_for_quota

_FREE_ZONES_DATA = load_data_file("free_zones.json")
_BANK_DATA = load_data_file("banks.json")
KNOWLEDGE = KnowledgeMetadata(
    knowledge_date="2026-12-29",
    full_review_date="2026-12-29",
    previous_knowledge_date="2026-11-26",
    last_refresh_scope=(
        "Reviewed all decision branches against the zone, bank and tax guidance, "
        "Resolution 11 of 2025, JAFZA's offshore regulations and VARA guidance. "
        "DIFC includes registration and a year of desk fees. Costs and timelines "
        "without a published tariff are planning estimates."
    ),
    volatility="high",
    verify_at="https://www.investindubai.gov.ae/",
    disclaimer=(
        "This is a structured opinion built from the curated free zones, "
        "visas, banks, and tax rules captured in MCP-Dubai. Verify any "
        "specific number with the licensing authority before committing."
    ),
)
register_domain_knowledge("setup_advisor", KNOWLEDGE)

# Indicative offshore minimum: RAK ICC at USD 3,000 (free_zones.json `offshore`)
# converted at the AED 3.6725 peg is about AED 11,018.
_OFFSHORE_MIN_AED = 11000

# Map the candidate labels used below onto free_zones.json ids so visa_count
# can be checked against each zone's recorded visa quota.
_CANDIDATE_ZONE_IDS: dict[str, str] = {
    "IFZA": "ifza",
    "Meydan": "meydan",
    "Dubai South": "dubai_south",
    "DAFZA": "dafza",
    "DMCC": "dmcc",
    "DSO Dtec": "dso_dtec",
    "TECOM": "tecom",
    "TECOM (DIC)": "tecom",
    "DIFC Innovation Licence": "difc_innovation",
}

_VARA_URL = "https://www.vara.ae/en/faq/"
_VIRTUAL_ASSET_INDUSTRIES = {"crypto", "blockchain"}

_FREE_ZONE_MAINLAND_RESOLUTION_URL = (
    "https://dlp.dubai.gov.ae/Legislation%20Reference/2025/"
    "Executive%20Council%20Resolution%20No.%20(11)%20of%202025%20Regulating%20the%20"
    "Conduct%20of%20Free%20Zone%20Establishments%E2%80%99%20Activities.html"
)


# ----------------------------------------------------------------------------
# Decision tree
# ----------------------------------------------------------------------------

VALID_INDUSTRIES = {
    "general",
    "saas",
    "tech",
    "ecommerce",
    "consulting",
    "fintech",
    "ai",
    "blockchain",
    "crypto",
    "trading",
    "import_export",
    "manufacturing",
    "logistics",
    "healthcare",
    "media",
    "education",
    "real_estate",
    "fb",
    "retail",
}


def _decide(
    activity: str,
    budget_aed: int,
    needs_local_trade: bool,
    needs_visa: bool,
    visa_count: int,
    industry: str,
    free_zones: list[dict[str, Any]],
) -> dict[str, Any]:
    """Pure decision logic. No I/O, easy to unit test."""
    reasoning: list[str] = []
    warnings: list[str] = []
    candidates: list[str] = []
    cost_min: int | None = None
    cost_max: int | None = None
    zones_by_id = {z["id"]: z for z in free_zones}
    sources = [
        KNOWLEDGE.verify_at,
        *_BANK_DATA["regulators"]["sme_customer_protection"]["source_urls"],
    ]
    local_trade_route: dict[str, Any] | None = None

    # Rule 1: Local trade needs a licensed onshore route, but mainland is not
    # the only route. Resolution 11 of 2025 permits eligible Dubai free-zone
    # establishments to obtain the applicable DET licence or permit.
    if needs_local_trade:
        jurisdiction = "mainland_or_eligible_free_zone"
        reasoning.append(
            "A DET mainland licence is often the simplest route for customer-facing "
            "activity in Dubai. It is not automatically required merely because a "
            "business invoices mainland customers: an eligible Dubai free-zone "
            "establishment may instead obtain the applicable DET branch licence or "
            "temporary activity permit under Executive Council Resolution 11 of 2025."
        )
        warnings.append(
            "The free-zone route is conditional, not automatic. DET must list the activity "
            "as eligible, the free-zone licence must remain valid, and the licensing and "
            "sector authorities must approve the application where required."
        )
        local_trade_route = {
            "mainland_option": (
                "Obtain the relevant DET mainland licence for the activity. This is often "
                "the simpler route when most operations are onshore."
            ),
            "free_zone_option": (
                "Keep the Dubai free-zone establishment and obtain the applicable DET "
                "branch licence or temporary permit before conducting approved activities "
                "outside the free zone."
            ),
            # Article 12 fixes fees only for a branch operating out of the free
            # zone and the temporary permit; an in-Emirate branch licence pays
            # the prescribed DET fees, so it has no fixed amount here.
            "det_fees_aed": {
                "branch_licence_annual": None,
                "remote_branch_licence_annual": 10000,
                "temporary_permit": 5000,
            },
            "conditions": [
                "The activity must be on the DET eligibility list for this route.",
                "The free-zone licence and licensing-authority approval must remain valid.",
                "Any sector regulator approval must be obtained where required.",
                "Separate financial records must be kept for activities conducted onshore.",
            ],
            "source_urls": [_FREE_ZONE_MAINLAND_RESOLUTION_URL],
        }
        sources.append(_FREE_ZONE_MAINLAND_RESOLUTION_URL)
        warnings.append(
            "Resolution 11 excludes DIFC financial establishments. Federal Decree-Law 6 "
            "of 2026, effective 1 January 2027, has separate regulatory conditions for "
            "financial free zones. Check the relevant authorities before operating."
        )
        sources.extend(
            next(
                item["source_urls"]
                for item in _FREE_ZONES_DATA["developments_2026"]
                if item["id"] == "financial_free_zones_decree_law"
            )
        )
        cost_min = 12000
        cost_max = 30000
        timeline_weeks = "2 to 4"

    # Rule 2: No visa needed + low budget = offshore
    elif not needs_visa and budget_aed < 15000 and industry != "crypto":
        jurisdiction = "offshore"
        for registry in _FREE_ZONES_DATA["offshore"]:
            sources.extend(registry["source_urls"])
        reasoning.append(
            "RAK ICC lists AED 3,250 for one year of IBC incorporation and AED 3,950 "
            "for one year of renewal, before agent services. Historical setup estimates "
            "include RAK ICC (approximately USD 3,000) and JAFZA Offshore "
            "(approximately AED 17,000 to 30,000). Confirm a current agent quote. "
            "Useful for asset holding, IP ownership, or international structuring."
        )
        warnings.append(
            "Offshore incorporation alone does not authorise local operations or supply visas. "
            "JAFZA regulations 14 and 31 permit an approved registered-office lease in a "
            "designated freehold area. A company owning designated freehold property may "
            "apply for member residency subject to eligibility. Check the chosen registry."
        )
        cost_min = _OFFSHORE_MIN_AED
        cost_max = 30000
        timeline_weeks = "1 to 3"

    # Rule 3: Tight budget steers to cheap free zones
    elif budget_aed < 20000 and industry != "crypto":
        jurisdiction = "free_zone"
        reasoning.append(
            "Compare current quotes from free zones such as "
            "Meydan (base licence package AED 12,500 before visa allocations) "
            "or IFZA (historical 2025 snapshot of approximately AED 12,900; IFZA "
            "now quotes on enquiry)."
        )
        warnings.append(
            "Meydan's MPlus service assists with onboarding. Final approval rests with the bank."
        )
        candidates = ["IFZA", "Meydan", "Dubai South"]
        timeline_weeks = "1 to 3"

    # Rule 4: Fintech / AI / regulated tech with budget - DIFC Innovation
    elif industry in {"fintech", "ai", "blockchain"} and budget_aed >= 25000:
        jurisdiction = "free_zone"
        reasoning.append(
            "DIFC Innovation Licence offers premium fintech/AI positioning "
            "with common-law jurisdiction. Licence fee USD 1,500/yr for years 1 "
            "to 2; from year 3 the discount continues only while the company has "
            "10 or fewer employees (USD 1,500 to year 5, USD 4,000 in year 6, "
            "USD 8,000 in year 7), otherwise the USD 12,000/yr normal fee applies, "
            "and it applies to all companies from year 8 (DIFC handbook, 2026)."
        )
        warnings.append(
            "DIFC Innovation Licence excludes regulated financial services "
            "(needs DFSA), crypto exchanges, and physical goods trading. "
            "Up to 4 visas on the first flexi-desk; more needs more DIFC space. "
            "DIFC physical presence is mandatory."
        )
        candidates = ["DIFC Innovation Licence"]
        warnings.append(
            "DIFC first-year subtotal includes USD 100 registration, USD 1,500 licence "
            "and a USD 500 monthly desk for 12 months at AED 3.6725 per USD. Add VAT "
            "where applicable, government fees, data protection charges and visas."
        )
        timeline_weeks = "2 to 4"

    # Rule 5: Crypto specifically → VARA territory
    elif industry == "crypto":
        jurisdiction = "free_zone"
        reasoning.append(
            "Virtual asset service providers operating in Dubai's mainland or "
            "free zones (other than DIFC) require a VARA (Virtual Assets "
            "Regulatory Authority) licence under Law 4 of 2022, in addition to "
            "the commercial licence. Choose a free zone aligned with VARA "
            "expectations and expect heavy KYC."
        )
        warnings.append(
            "DIFC and ADGM are regulated separately. Crypto banking depends on the "
            "licensed activity, bank and product; obtain current onboarding "
            "criteria from the intended bank before incorporating."
        )
        candidates = ["VARA-aware free zone (consult specialist)"]
        cost_min = 50000
        cost_max = 250000
        timeline_weeks = "8 to 24"

    # Rule 6: SaaS-specific jurisdiction shortlist
    elif industry == "saas":
        jurisdiction = "free_zone"
        reasoning.append(
            "Compare SaaS licensing options at IFZA, Meydan, DSO/Dtec, TECOM and DMCC. "
            "Confirm the specific activity, required approvals and visa quota with each zone."
        )
        candidates = ["Meydan", "IFZA", "DSO Dtec", "TECOM (DIC)", "DMCC"]
        timeline_weeks = "1 to 3"

    # Default: free zone for most founders
    else:
        jurisdiction = "free_zone"
        reasoning.append(
            "A free zone is the right default for most founders. Best balance "
            "of cost, flexibility, visa quota, and 100% foreign ownership."
        )
        candidates = ["Meydan", "IFZA", "DAFZA", "DMCC", "TECOM"]
        if industry in {"tech", "ai", "fintech", "blockchain"}:
            candidates.append("DSO Dtec")
        timeline_weeks = "1 to 3"

    if industry in _VIRTUAL_ASSET_INDUSTRIES:
        sources.append(_VARA_URL)
        warnings.append(
            "VARA supervises virtual assets in Dubai outside DIFC. Depending on the "
            "activity, a licence, registration or no-objection certificate may be required. "
            "Check DFSA requirements inside DIFC. A blockchain technology business "
            "should confirm the classification of its actual activities."
        )

    if industry == "saas":
        warnings.append(
            "SaaS is not itself a named Qualifying Activity under MD 229/2025. "
            "QFZP treatment depends on the customer, excluded activities and any "
            "qualifying intellectual-property income. A QFZP pays 9% on non-qualifying "
            "taxable income without the ordinary AED 375,000 band, and loses QFZP "
            "status if non-qualifying revenue exceeds the de minimis limit (lower of "
            "5% of total revenue or AED 5 million). Small Business Relief is not "
            "available to a QFZP. An ordinary taxable person applies the normal "
            "bands and available reliefs."
        )

    package_options: list[dict[str, Any]] = []
    quota = visa_count if needs_visa else 0
    if candidates and industry != "crypto":
        for label in candidates:
            zone = zones_by_id[_CANDIDATE_ZONE_IDS[label]]
            sources.extend(zone["source_urls"])
            if zone["id"] == "dso_dtec":
                warnings.append(" ".join(zone["restrictions"]))
            price = package_for_quota(zone, quota)
            if price is None:
                warnings.append(
                    f"{label} packages recorded here allow up to {zone['visas']['max']} visas. "
                    f"Confirm larger premises for {quota} visas or choose another zone."
                )
                continue
            subtotal = price["known_first_year_subtotal_aed"]
            package_options.append(
                {
                    "zone": label,
                    **price,
                    "within_budget_before_extras": subtotal <= budget_aed
                    if subtotal is not None
                    else None,
                }
            )
            if price["visa_quota_max"] is None and quota:
                warnings.append(
                    f"{label} requires confirmation for {quota} visa(s). {price['visa_quota_note']}"
                )
        candidates = [p["zone"] for p in package_options]
        subtotals = [
            p["known_first_year_subtotal_aed"]
            for p in package_options
            if not p["price_requires_quote"]
        ]
        if subtotals:
            cost_min, cost_max = min(subtotals), max(subtotals)
            warnings.append(
                "Range covers published first-year subtotals for the requested quota only. "
                "Confirm any VAT, visa issuance, additional premises and activity charges. "
                "Quote-only candidates are excluded from the calculation."
            )
        else:
            warnings.append(
                "No published package here establishes a cost for this quota. Get a quote."
            )

    if cost_min is not None and budget_aed < cost_min:
        warnings.append(
            f"The supplied budget of AED {budget_aed:,} is below this route's "
            f"indicative minimum of AED {cost_min:,}; no affordable setup is confirmed."
        )

    # Cross-cutting warnings that always apply
    warnings.extend(
        [
            "Historical end-to-end banking estimates span 1 to 16 weeks. The CBUAE rule "
            "for eligible low-risk SME accounts is 3 business days from a complete file, "
            "subject to compliance exceptions and documented delays.",
            "Allow for PRO services, MOFA attestation and legal translation if needed. "
            "AED 5,000 to 15,000 is a planning estimate. Obtain itemised quotes.",
        ]
    )

    if jurisdiction == "offshore":
        next_steps = [
            "Appoint a registered agent approved by the offshore registry (RAK ICC or JAFZA)",
            "Prepare passport copies, address proof, and a one-page business plan",
            "Check local business permissions and residency eligibility with the registry",
            "Apply to 2 or 3 banks in parallel to hedge onboarding risk",
            "Register for UAE Pass on day one",
        ]
    else:
        next_steps = [
            "Reserve a trade name via Invest in Dubai or your chosen free zone portal",
            "Prepare passport copies, address proof, and a one-page business plan",
            "Confirm premises and any visa quota route with MOHRE or your zone. Proactive quotas may apply.",
            "Apply to 2 or 3 banks in parallel to hedge onboarding risk",
            "Register for UAE Pass on day one",
        ]

    result: dict[str, Any] = {
        "jurisdiction": jurisdiction,
        "source_urls": list(dict.fromkeys(sources)),
        "candidate_free_zones": candidates,
        "package_options": package_options,
        "reasoning": reasoning,
        "warnings": warnings,
        "estimated_setup_cost_aed": {"min": cost_min, "max": cost_max},
        "budget_assessment": {
            "below_indicative_minimum": budget_aed < cost_min if cost_min is not None else None,
            "indicative_shortfall_aed": max(0, cost_min - budget_aed)
            if cost_min is not None
            else None,
            "current_quote_required": True,
        },
        "estimated_timeline_weeks": timeline_weeks,
        "next_steps": next_steps,
        "inputs": {
            "activity": activity,
            "budget_aed": budget_aed,
            "needs_local_trade": needs_local_trade,
            "needs_visa": needs_visa,
            "visa_count": visa_count,
            "industry": industry,
        },
    }
    if local_trade_route is not None:
        result["local_trade_route"] = local_trade_route
    return result


# ----------------------------------------------------------------------------
# Tool function
# ----------------------------------------------------------------------------


async def setup_advisor(
    activity: str,
    budget_aed: int,
    needs_local_trade: bool = False,
    needs_visa: bool = True,
    visa_count: int = 1,
    industry: str = "general",
) -> dict[str, object]:
    """
    Recommend the best jurisdiction (mainland, free zone, or offshore) for
    a Dubai business setup, grounded in curated knowledge.

    Returns a ToolResponse envelope with `data` (the recommendation) and
    `knowledge` (date, volatility, verify_at, disclaimer).
    """
    if budget_aed < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"budget_aed must be >= 0, got {budget_aed}")
            .model_dump()
        )
    if visa_count < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"visa_count must be >= 0, got {visa_count}")
            .model_dump()
        )
    if industry not in VALID_INDUSTRIES:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=(f"industry must be one of {sorted(VALID_INDUSTRIES)}, got {industry!r}"))
            .model_dump()
        )

    free_zones = _FREE_ZONES_DATA.get("free_zones", [])
    if not isinstance(free_zones, list):
        free_zones = []

    recommendation = _decide(
        activity=activity,
        budget_aed=budget_aed,
        needs_local_trade=needs_local_trade,
        needs_visa=needs_visa,
        visa_count=visa_count,
        industry=industry,
        free_zones=free_zones,
    )

    return (
        ToolResponse[dict[str, object]]
        .ok(
            recommendation,
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
