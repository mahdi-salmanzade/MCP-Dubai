"""visas tool functions."""

from __future__ import annotations

from typing import Any, Final

from mcp_dubai._shared.knowledge import register_domain_knowledge
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz._data.loader import extract_knowledge, load_data_file

_DATA = load_data_file("visas.json")
KNOWLEDGE: KnowledgeMetadata = extract_knowledge(_DATA)
register_domain_knowledge("visas", KNOWLEDGE)


def _all_visas() -> list[dict[str, Any]]:
    items = _DATA.get("visas", [])
    return list(items) if isinstance(items, list) else []


# USD/AED is a hard peg; the CBUAE reference rate is 3.6725 AED per USD.
AED_PER_USD: Final[float] = 3.6725

# GDRFA Dubai Virtual Working Programme: minimum USD 3,500 monthly income.
# Compared in AED so the boundary is exact rather than float-divided.
_VIRTUAL_WORKING_MIN_USD: Final[int] = 3500
_VIRTUAL_WORKING_MIN_AED: Final[float] = _VIRTUAL_WORKING_MIN_USD * AED_PER_USD  # 12853.75

# Green Visa freelancer track: AED 360,000 annual income in EACH of the prior
# two years, not AED 360,000 cumulative across both.
_GREEN_FREELANCER_MIN_ANNUAL_AED: Final[int] = 360_000

# The Arabic Golden Residence annex to Cabinet Resolution 65/2022 uses "or"
# after Article 10(1) and (2). Approval of a proposed venture is a third
# alternative with no monetary input. Dubai nomination is a separate check.
_GOLDEN_ENTREPRENEUR_MIN_REVENUE_AED: Final[int] = 1_000_000
_GOLDEN_ENTREPRENEUR_MIN_EXIT_AED: Final[int] = 7_000_000
_GOLDEN_ENTREPRENEUR_GUIDANCE: Final[str] = (
    "Federal Article 10 allows a qualifying UAE SME with AED 1,000,000+ annual "
    "revenue, an approved venture idea or qualifying founder exits totalling "
    "AED 7,000,000+ with authority approval. Insurance and project requirements "
    "apply. GDRFA Dubai requires Dubai Future Foundation nomination."
)

VALID_PROFILES = {
    "founder",
    "salaried_employee",
    "freelancer",
    "remote_worker",
    "investor",
    "real_estate_investor",
    "specialized_talent",
    "spouse_or_dependent",
    "retiree",
    "tourist",
}


async def list_visa_types() -> dict[str, object]:
    """List every UAE visa type in the curated dataset."""
    visas = _all_visas()
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(visas),
                "upcoming": _DATA["upcoming"],
                "myth_busters": _DATA["myth_busters"],
                "visas": [
                    {
                        "id": v.get("id"),
                        "name": v.get("name"),
                        "track": v.get("track"),
                        "duration_label": v.get("duration_label"),
                    }
                    for v in visas
                ],
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def visa_details(visa_id: str) -> dict[str, object]:
    """Return the full curated record for a single visa type by id."""
    if not visa_id:
        return ToolResponse[dict[str, object]].fail(error="visa_id must not be empty").model_dump()

    needle = visa_id.strip().lower()
    for visa in _all_visas():
        if str(visa.get("id", "")).lower() == needle:
            data = dict(visa)
            if data.get("track") != "tourist":
                data["dubai_medical_fitness"] = _DATA["dubai_medical_fitness"]
            return ToolResponse[dict[str, object]].ok(data, knowledge=KNOWLEDGE).model_dump()

    valid_ids = sorted(str(v.get("id", "")) for v in _all_visas())
    return (
        ToolResponse[dict[str, object]]
        .fail(error=f"Unknown visa_id {visa_id!r}. Valid: {valid_ids}")
        .model_dump()
    )


async def visa_recommend(
    profile: str,
    monthly_salary_aed: int | None = None,
    annual_income_aed: int | None = None,
    has_uae_employer: bool = False,
    has_uae_trade_license: bool = False,
    age: int | None = None,
    duration_years_min: int | None = None,
) -> dict[str, object]:
    """Recommend a UAE visa type for a given founder/employee profile."""
    if profile not in VALID_PROFILES:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=(f"profile must be one of {sorted(VALID_PROFILES)}, got {profile!r}"))
            .model_dump()
        )
    if monthly_salary_aed is not None and monthly_salary_aed < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"monthly_salary_aed must be >= 0, got {monthly_salary_aed}")
            .model_dump()
        )
    if annual_income_aed is not None and annual_income_aed < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"annual_income_aed must be >= 0, got {annual_income_aed}")
            .model_dump()
        )
    if duration_years_min is not None and duration_years_min < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"duration_years_min must be >= 0, got {duration_years_min}")
            .model_dump()
        )
    if age is not None and age < 0:
        return (
            ToolResponse[dict[str, object]].fail(error=f"age must be >= 0, got {age}").model_dump()
        )

    candidates: list[dict[str, Any]] = []
    reasoning: list[str] = []
    warnings: list[str] = []

    visas = _all_visas()
    by_id = {str(v.get("id", "")): v for v in visas}

    def _add(visa_id: str, why: str) -> None:
        v = by_id.get(visa_id)
        if v is not None:
            if duration_years_min is not None:
                duration = v.get("duration_years")
                if not isinstance(duration, (int, float)) or duration < duration_years_min:
                    return
            candidates.append(
                {
                    "id": v.get("id"),
                    "name": v.get("name"),
                    "track": v.get("track"),
                    "duration_label": v.get("duration_label"),
                    "why": why,
                    "source_urls": v.get("source_urls", []),
                }
            )

    if profile == "investor" or (profile == "founder" and has_uae_trade_license):
        _add(
            "green_investor_partner",
            "Up to five years for investors or partners with evidence of a UAE investment, "
            "a trade licence and authority approval.",
        )

    if profile == "founder":
        if has_uae_trade_license:
            _add(
                "investor_partner",
                "Ask your sponsoring company about two-year residence. Confirm ownership, licence and immigration requirements.",
            )
        if monthly_salary_aed and monthly_salary_aed >= 30000:
            _add(
                "golden_specialized_talent",
                "AED 30,000+ monthly salary meets the skilled-professional salary screening threshold; UAE employment, qualifications and other conditions still apply.",
            )
        _add("golden_entrepreneur", _GOLDEN_ENTREPRENEUR_GUIDANCE)

    elif profile == "salaried_employee":
        if has_uae_employer:
            _add("employment", "Standard 2-year Employment Visa, sponsored by your UAE employer.")
        if monthly_salary_aed and monthly_salary_aed >= 15000:
            _add(
                "green_skilled_employee",
                "AED 15,000+ monthly salary meets the Green Visa skilled-employee salary threshold (5-year, self-sponsored), subject to employment and qualification requirements.",
            )
            warnings.append(
                "Green Visa requires MOHRE skill level 1, 2, or 3 plus a bachelor's degree."
            )
        if monthly_salary_aed and monthly_salary_aed >= 30000:
            _add(
                "golden_specialized_talent",
                "AED 30,000+ monthly salary may support the Golden Visa skilled-professional route, subject to all other conditions.",
            )

    elif profile == "freelancer":
        _add(
            "freelance_permit",
            "GoFreelance offers an annual licence. Its one- and two-year residence visas are charged separately.",
        )
        if annual_income_aed and annual_income_aed >= _GREEN_FREELANCER_MIN_ANNUAL_AED:
            _add(
                "green_freelancer",
                "The AED 360,000 annual income screen must be checked for both prior years. A MoHRE permit and qualifying education are also required.",
            )
        else:
            warnings.append(
                "GDRFA also lists proof of financial solvency for Green freelancer "
                "residence. Check the evidence required if income is lower or unknown."
            )

    elif profile == "remote_worker":
        if monthly_salary_aed and monthly_salary_aed >= _VIRTUAL_WORKING_MIN_AED:
            _add(
                "virtual_working",
                "Pay meets the USD 3,500 monthly minimum. Confirm foreign employment, remote work and insurance for one-year residence.",
            )
        elif monthly_salary_aed is not None:
            warnings.append("Pay is below the USD 3,500 monthly minimum for virtual work.")
        else:
            _add(
                "virtual_working",
                "Virtual Working Programme requires USD 3,500+ monthly salary from a foreign employer.",
            )

    elif profile == "investor":
        _add(
            "investor_partner",
            "An owner or partner can ask the sponsoring company about a standard two-year route.",
        )
        _add("golden_entrepreneur", _GOLDEN_ENTREPRENEUR_GUIDANCE)

    elif profile == "real_estate_investor":
        _add(
            "golden_investor_real_estate",
            "Real estate worth AED 2 million or more can qualify for the 10-year Golden Visa, including approved-bank mortgaged or approved-developer off-plan property.",
        )
        _add(
            "property_investor_2yr",
            "GDRFA's property-owner route lists full ownership of a completed, habitable "
            "property and AED 10,000 monthly income or proof of solvency. Confirm any "
            "joint-ownership and mortgage exceptions directly.",
        )

    elif profile == "specialized_talent":
        _add(
            "golden_specialized_talent",
            "Exceptional-talent categories have specific nomination or qualification rules. The skilled-professional route requires AED 30,000+ monthly salary; GDRFA lists 6 months of bank salary transfers.",
        )

    elif profile == "spouse_or_dependent":
        _add(
            "family_dependent", "Family / Dependent Visa, linked to your sponsor's residence visa."
        )
        warnings.append(
            "Sponsor minimum salary: AED 4,000, or AED 3,000 plus "
            "accommodation. Confirm acceptable income evidence with the issuing "
            "authority. Marriage and birth certificates must be attested."
        )

    elif profile == "retiree":
        _add(
            "retirement",
            "Compare the five-year retirement routes. Federal Article 51 lists age 55 or "
            "15 years of service, plus qualifying property, a deposit or fixed income. "
            "Dubai's GDRFA service lists stricter conditions.",
        )
        warnings.append(
            "GDRFA lists age 55 and 15 years of service, plus AED 1 million each in "
            "property and deposit or AED 240,000 fixed annual income. Federal and "
            "Dubai guidance differ. Verify the applicable tests before relying on age alone."
        )
        if age is not None and age < 55:
            warnings.append("Below GDRFA's stated age. Confirm the federal service-history route.")

    elif profile == "tourist":
        warnings.append(
            "Check visa-free and arrival eligibility for your passport and supporting "
            "documents before paying for a pre-arranged tourist visa."
        )
        _add("tourist_60", "60-day Tourist Visa for longer scoping trips.")
        _add("tourist_30", "30-day Tourist Visa for short scoping trips.")

    if not candidates:
        warnings.append(
            "No recommendation matched this profile and the supplied numbers. "
            "Use list_visa_types() to browse all options."
        )

    reasoning.append(
        "Recommendations are derived from the curated visas dataset. "
        "Verify final requirements with ICP, GDRFA Dubai, or Amer."
    )

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "profile": profile,
                "candidates": candidates,
                "reasoning": reasoning,
                "warnings": warnings,
                "inputs": {
                    "monthly_salary_aed": monthly_salary_aed,
                    "annual_income_aed": annual_income_aed,
                    "has_uae_employer": has_uae_employer,
                    "has_uae_trade_license": has_uae_trade_license,
                    "age": age,
                    "duration_years_min": duration_years_min,
                },
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def golden_visa_check(
    monthly_salary_aed: int | None = None,
    real_estate_value_aed: int | None = None,
    project_value_aed: int | None = None,
    annual_revenue_aed: int | None = None,
    prior_exit_value_aed: int | None = None,
) -> dict[str, object]:
    """Compare supplied amounts with Golden Visa thresholds.

    The eligibility keys refer only to financial screens. Article 10 offers
    alternative federal entrepreneur routes. Venture approval, Dubai nomination
    and other non-financial conditions cannot be inferred from the amounts.
    """
    for name, value in (
        ("monthly_salary_aed", monthly_salary_aed),
        ("real_estate_value_aed", real_estate_value_aed),
        ("project_value_aed", project_value_aed),
        ("annual_revenue_aed", annual_revenue_aed),
        ("prior_exit_value_aed", prior_exit_value_aed),
    ):
        if value is not None and value < 0:
            return (
                ToolResponse[dict[str, object]]
                .fail(error=f"{name} must be >= 0, got {value}")
                .model_dump()
            )
    eligible: list[dict[str, str]] = []
    not_eligible: list[dict[str, str]] = []
    notes: list[str] = []
    thresholds_met: dict[str, bool] = {}

    if monthly_salary_aed is not None:
        thresholds_met["monthly_salary_aed"] = monthly_salary_aed >= 30_000
        if thresholds_met["monthly_salary_aed"]:
            eligible.append(
                {
                    "category": "specialized_talent",
                    "criterion": (
                        "AED 30,000+ monthly salary meets the skilled-professional "
                        "salary threshold. Also verify UAE employment and work permit, "
                        "MOHRE level 1 or 2, a recognised bachelor's degree or equivalent, "
                        "any required professional licence and insurance. GDRFA lists "
                        "6 months of salary transfers."
                    ),
                }
            )
        else:
            not_eligible.append(
                {
                    "category": "specialized_talent",
                    "criterion": (
                        f"The skilled-professional salary threshold is AED 30,000+ "
                        f"monthly. Have AED {monthly_salary_aed}. Other exceptional-"
                        "talent categories may use nomination-based criteria."
                    ),
                }
            )

    if real_estate_value_aed is not None:
        thresholds_met["real_estate_value_aed"] = real_estate_value_aed >= 2_000_000
        if thresholds_met["real_estate_value_aed"]:
            eligible.append(
                {
                    "category": "real_estate_investor",
                    "criterion": (
                        "AED 2,000,000+ meets the property amount test. Federal Article 8 "
                        "allows full registered ownership with approved local bank financing "
                        "if needed, or qualifying off-plan purchases from an approved local "
                        "developer. For joint ownership, GDRFA Dubai requires the applicant's "
                        "own share to meet the threshold. Verify insurance and property evidence."
                    ),
                }
            )
        else:
            not_eligible.append(
                {
                    "category": "real_estate_investor",
                    "criterion": (
                        f"Need AED 2,000,000+ in property. Have AED {real_estate_value_aed}. "
                        "For Dubai's 2-year Property Investor Visa, GDRFA lists full "
                        "ownership, completed habitable property and income or solvency "
                        "evidence. Confirm mortgage and co-ownership exceptions directly."
                    ),
                }
            )

    entrepreneur_met: list[str] = []
    entrepreneur_short: list[str] = []
    if annual_revenue_aed is not None:
        thresholds_met["annual_revenue_aed"] = (
            annual_revenue_aed >= _GOLDEN_ENTREPRENEUR_MIN_REVENUE_AED
        )
        if thresholds_met["annual_revenue_aed"]:
            entrepreneur_met.append(
                "AED 1,000,000+ meets the federal annual revenue threshold. "
                "Confirm ownership or partnership in a UAE-registered SME in an approved field."
            )
        else:
            entrepreneur_short.append(
                f"Annual UAE SME revenue of AED {annual_revenue_aed:,} is below AED 1,000,000."
            )
    if prior_exit_value_aed is not None:
        thresholds_met["prior_exit_value_aed"] = (
            prior_exit_value_aed >= _GOLDEN_ENTREPRENEUR_MIN_EXIT_AED
        )
        if thresholds_met["prior_exit_value_aed"]:
            entrepreneur_met.append(
                "AED 7,000,000+ meets the federal threshold for total sales of prior ventures. "
                "Confirm founder or co-founder status and competent authority approval."
            )
        else:
            entrepreneur_short.append(
                f"Prior venture sales of AED {prior_exit_value_aed:,} are below AED 7,000,000."
            )
    if entrepreneur_met or entrepreneur_short or project_value_aed is not None:
        notes.extend(
            [
                "Federal Article 10 in Arabic lists SME revenue, an approved venture idea "
                "or founder sales as alternatives. This screen does not assess the approved "
                "idea route, venture requirements or insurance for the applicant and family.",
                "Dubai eligibility is unassessed. GDRFA Dubai requires Dubai Future Foundation "
                "nomination and lists separate project conditions. Confirm which tests apply.",
            ]
        )
    if entrepreneur_met or entrepreneur_short:
        outcomes = eligible if entrepreneur_met else not_eligible
        outcomes.append(
            {
                "category": "entrepreneur",
                "jurisdiction": "federal",
                "criterion": " ".join(entrepreneur_met + entrepreneur_short),
            }
        )
    if project_value_aed is not None:
        notes.append(
            "project_value_aed is ignored. Article 10 does not use a project valuation. "
            "Pass annual_revenue_aed or prior_exit_value_aed to check the financial alternatives."
        )

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "any_eligible": any(thresholds_met.values()),
                "thresholds_met": thresholds_met,
                "assessment_scope": "Eligibility keys describe only the financial thresholds checked.",
                "visa_eligibility_assessed": False,
                "requires_authority_approval": True,
                "eligible": eligible,
                "not_eligible": not_eligible,
                "notes": notes,
                "source_urls": list(
                    dict.fromkeys(
                        url
                        for visa in _all_visas()
                        if visa.get("track") == "golden"
                        for url in visa.get("source_urls", [])
                    )
                ),
                "inputs": {
                    "monthly_salary_aed": monthly_salary_aed,
                    "real_estate_value_aed": real_estate_value_aed,
                    "project_value_aed": project_value_aed,
                    "annual_revenue_aed": annual_revenue_aed,
                    "prior_exit_value_aed": prior_exit_value_aed,
                },
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
