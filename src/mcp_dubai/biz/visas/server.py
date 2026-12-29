"""FastMCP server for visas."""

from __future__ import annotations

from fastmcp import FastMCP

from mcp_dubai._shared.discovery import (
    TIER_BIZ,
    ToolMeta,
    get_tool_discovery,
)
from mcp_dubai.biz.visas import tools

mcp: FastMCP = FastMCP("visas")


@mcp.tool
async def list_visa_types() -> dict[str, object]:
    """List every UAE visa type in the curated dataset."""
    return await tools.list_visa_types()


@mcp.tool
async def visa_details(visa_id: str) -> dict[str, object]:
    """
    Get the full curated record for a single UAE visa type.

    Args:
        visa_id: Visa id slug. Examples: "investor_partner",
            "property_investor_2yr", "employment",
            "golden_specialized_talent", "golden_investor_real_estate",
            "golden_entrepreneur", "green_skilled_employee",
            "green_freelancer", "green_investor_partner", "freelance_permit", "virtual_working",
            "retirement", "family_dependent", "tourist_30", "tourist_60",
            "visa_on_arrival".
    """
    return await tools.visa_details(visa_id=visa_id)


@mcp.tool
async def visa_recommend(
    profile: str,
    monthly_salary_aed: int | None = None,
    annual_income_aed: int | None = None,
    has_uae_employer: bool = False,
    has_uae_trade_license: bool = False,
    age: int | None = None,
    duration_years_min: int | None = None,
) -> dict[str, object]:
    """
    Recommend a UAE visa type for a given founder/employee profile.

    Args:
        profile: One of: founder, salaried_employee, freelancer,
            remote_worker, investor, real_estate_investor,
            specialized_talent, spouse_or_dependent, retiree, tourist.
        monthly_salary_aed: Monthly salary in AED for preliminary screening.
        annual_income_aed: Annual income in AED for freelancer profiles.
        has_uae_employer: True if there is a UAE-registered employer.
        has_uae_trade_license: True if the user already holds a UAE
            trade license.
        age: Age in years (used for retirement visa).
        duration_years_min: Optional minimum residency duration.

    Returns:
        ToolResponse envelope. `data` carries `profile`, `candidates`
        (ranked list of visa options with `why`), `reasoning`, `warnings`.
    """
    return await tools.visa_recommend(
        profile=profile,
        monthly_salary_aed=monthly_salary_aed,
        annual_income_aed=annual_income_aed,
        has_uae_employer=has_uae_employer,
        has_uae_trade_license=has_uae_trade_license,
        age=age,
        duration_years_min=duration_years_min,
    )


@mcp.tool
async def golden_visa_check(
    monthly_salary_aed: int | None = None,
    real_estate_value_aed: int | None = None,
    project_value_aed: int | None = None,
    annual_revenue_aed: int | None = None,
    prior_exit_value_aed: int | None = None,
) -> dict[str, object]:
    """
    Compare amounts with Golden Visa thresholds. The eligibility keys refer
    only to financial tests. The thresholds_met map reports each supplied test.

    Federal Article 10 provides alternative entrepreneur routes. The approved
    venture idea route and GDRFA Dubai's nomination and project conditions
    are outside this screen. Confirm the applicable evidence with the issuer.

    Args:
        monthly_salary_aed: Monthly salary for skilled-professional screening.
            AED 30,000 is the published threshold. Qualification, employment
            and evidence requirements must also be met.
        real_estate_value_aed: UAE property value. For Dubai joint ownership
            enter only the applicant's share. The threshold is AED 2,000,000.
            Federal rules allow approved local bank financing or qualifying
            off-plan purchases from an approved local developer.
        project_value_aed: Deprecated and ignored. Use annual_revenue_aed
            or prior_exit_value_aed for the federal financial alternatives.
        annual_revenue_aed: Annual revenue of a UAE-registered SME in an
            approved field owned or co-owned by the applicant. The minimum
            for this alternative is AED 1,000,000.
        prior_exit_value_aed: Total sale value of previous ventures founded
            or co-founded by the applicant. This alternative requires at
            least AED 7,000,000 and competent authority approval.
    """
    return await tools.golden_visa_check(
        monthly_salary_aed=monthly_salary_aed,
        real_estate_value_aed=real_estate_value_aed,
        project_value_aed=project_value_aed,
        annual_revenue_aed=annual_revenue_aed,
        prior_exit_value_aed=prior_exit_value_aed,
    )


_TOOLS: list[ToolMeta] = [
    ToolMeta(
        name="list_visa_types",
        description="List curated UAE visas, durations, official warnings and proposed schemes.",
        feature="visas",
        tier=TIER_BIZ,
        tags=["visa", "list", "types", "uae", "residence", "all"],
    ),
    ToolMeta(
        name="visa_details",
        description="Get the full curated record for a specific UAE visa type by id.",
        feature="visas",
        tier=TIER_BIZ,
        tags=["visa", "details", "lookup", "golden", "green", "freelance", "investor"],
    ),
    ToolMeta(
        name="visa_recommend",
        description=(
            "Recommend a UAE visa type for a founder, employee, freelancer, "
            "remote worker, retiree, or family member. Cross-references "
            "salary, income, age, and employer status."
        ),
        feature="visas",
        tier=TIER_BIZ,
        tags=[
            "visa",
            "recommend",
            "advice",
            "founder",
            "freelancer",
            "remote",
            "employee",
            "investor",
            "retiree",
            "family",
            "spouse",
            "dependent",
            "which visa",
            "what visa",
        ],
    ),
    ToolMeta(
        name="golden_visa_check",
        description=(
            "Screen Golden Visa financial thresholds for skilled professionals, "
            "property investors and the federal entrepreneur alternatives."
        ),
        feature="visas",
        tier=TIER_BIZ,
        tags=[
            "golden visa",
            "10 year",
            "long term",
            "eligibility",
            "specialized talent",
            "investor",
            "entrepreneur",
            "real estate",
        ],
    ),
]

get_tool_discovery().register_many(_TOOLS)
