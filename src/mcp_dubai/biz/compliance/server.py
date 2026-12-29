"""FastMCP server for compliance."""

from __future__ import annotations

from fastmcp import FastMCP

from mcp_dubai._shared.discovery import TIER_BIZ, ToolMeta, get_tool_discovery
from mcp_dubai.biz.compliance import tools

mcp: FastMCP = FastMCP("compliance")


@mcp.tool
async def aml_requirements(business_category: str = "general") -> dict[str, object]:
    """
    Return AML/CFT requirements for a business category.

    Match a DNFBP (Designated Non-Financial Business or Profession)
    category. Check the activity and threshold in the matched notes to
    determine whether registration applies. Common categories include
    real_estate, precious_metals, auditor, corporate_service_provider,
    trust_company_service_provider, lawyer, notary, independent_accountant
    and commercial_gaming_operator.
    """
    return await tools.aml_requirements(business_category=business_category)


@mcp.tool
async def emiratisation_requirements(employee_count: int | None = None) -> dict[str, object]:
    """
    Return MOHRE Emiratisation targets and non-compliance charges.

    In 2026, firms with 50+ employees must increase Emiratisation in skilled
    roles by 1% per half year. Shortfalls cost AED 10,000 per position per
    month from 2026-07-01. Separate rules apply to selected firms with
    20-49 employees. Check subsequent targets with MOHRE.

    Args:
        employee_count: Optional workforce size to flag the applicable band.
    """
    return await tools.emiratisation_requirements(employee_count=employee_count)


@mcp.tool
async def ubo_filing_guide() -> dict[str, object]:
    """
    Return UBO (Ultimate Beneficial Owner) filing requirements.

    Cabinet Decision 109 of 2023 covers ownership, voting rights and other
    forms of control. Includes the 25% test, filing and update windows and
    administrative penalties under Cabinet Decision 132 of 2023.
    """
    return await tools.ubo_filing_guide()


@mcp.tool
async def pdpl_compliance(jurisdiction: str = "uae_federal") -> dict[str, object]:
    """
    Return data protection compliance details for a UAE jurisdiction.

    Args:
        jurisdiction: One of "uae_federal" (Federal Decree-Law 45/2021),
            "difc" (DIFC Law 5/2020), "adgm" (ADGM DPR 2021).
    """
    return await tools.pdpl_compliance(jurisdiction=jurisdiction)


_TOOLS: list[ToolMeta] = [
    ToolMeta(
        name="aml_requirements",
        description="UAE AML/CFT requirements under Federal Decree-Law 10 of 2025 for DNFBPs (real estate, precious metals, auditors, CSPs, lawyers).",
        feature="compliance",
        tier=TIER_BIZ,
        tags=["aml", "cft", "money laundering", "goaml", "dnfbp", "fiu", "kyc", "compliance"],
    ),
    ToolMeta(
        name="emiratisation_requirements",
        description="MOHRE Emiratisation targets and charges: 50+ employee firms (1% semi-annual, AED 10,000/month per unachieved position from July 2026) and 20-49 employee firms in selected sectors.",
        feature="compliance",
        tier=TIER_BIZ,
        tags=[
            "emiratisation",
            "nafis",
            "mohre",
            "quota",
            "skilled roles",
            "workforce",
            "hiring",
            "uae nationals",
            "compliance",
        ],
    ),
    ToolMeta(
        name="ubo_filing_guide",
        description="UAE Ultimate Beneficial Owner (UBO) filing requirements and 25% threshold.",
        feature="compliance",
        tier=TIER_BIZ,
        tags=["ubo", "beneficial owner", "25%", "filing", "cabinet decision 58", "compliance"],
    ),
    ToolMeta(
        name="pdpl_compliance",
        description="UAE data protection law compliance: federal PDPL, DIFC DPL, ADGM DPR.",
        feature="compliance",
        tier=TIER_BIZ,
        tags=[
            "pdpl",
            "data protection",
            "gdpr",
            "privacy",
            "difc",
            "adgm",
            "federal decree-law 45",
        ],
    ),
]

get_tool_discovery().register_many(_TOOLS)
