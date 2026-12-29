"""
data_analyst tool functions.

These tools COMPOSE other MCP-Dubai tools rather than calling external
APIs. They produce structured plans and reports the LLM can execute or
present directly. Pure Python, no LLM calls inside the tools themselves.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from mcp_dubai._shared.knowledge import (
    get_knowledge_registry,
    register_domain_knowledge,
)
from mcp_dubai._shared.schemas import KnowledgeMetadata, ToolResponse
from mcp_dubai.biz.banking.tools import VALID_INDUSTRIES as BANK_INDUSTRIES
from mcp_dubai.biz.setup_advisor.tools import VALID_INDUSTRIES as SETUP_INDUSTRIES
from mcp_dubai.biz.tax_compliance.tools import VALID_INDUSTRIES as TAX_INDUSTRIES

KNOWLEDGE: KnowledgeMetadata = KnowledgeMetadata(
    knowledge_date="2026-12-29",
    full_review_date="2026-12-29",
    previous_knowledge_date="2026-10-13",
    last_refresh_scope=(
        "Reviewed every plan against registered tool schemas. Aligned founder inputs, "
        "added Dubai catalogue discovery and flagged federal availability and "
        "the limits of compliance estimates."
    ),
    volatility="medium",
    verify_at="https://github.com/mahdi-salmanzade/MCP-Dubai",
    disclaimer=(
        "data_analyst tools produce execution plans and report templates "
        "from MCP-Dubai's curated knowledge. They do not call external "
        "APIs themselves. The freshness of any final answer depends on the "
        "freshness of the underlying tools called by the LLM."
    ),
)
register_domain_knowledge("data_analyst", KNOWLEDGE)


# ----------------------------------------------------------------------------
# Plan templates: known query categories mapped to the tools that should fire
# ----------------------------------------------------------------------------

PLAN_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "founder_setup": [
        {
            "tool": "setup_advisor",
            "purpose": "Recommend mainland vs free zone vs offshore",
            "args_template": {
                "activity": "<activity>",
                "budget_aed": "<budget_aed>",
                "visa_count": "<visa_count>",
                "industry": "<industry>",
            },
        },
        {
            "tool": "compare_free_zones",
            "purpose": "Check up to five packages for the same visa count and budget",
            "args_template": {
                "budget_aed": "<budget_aed>",
                "visa_count": "<visa_count>",
                "limit": 5,
            },
        },
        {
            "tool": "visa_recommend",
            "purpose": "Recommend the right visa for the founder profile",
            "args_template": {
                "profile": "founder",
                "has_uae_trade_license": "<has_uae_trade_license>",
            },
        },
        {
            "tool": "bank_recommendation",
            "purpose": "Suggest 3 banks for the founder's industry",
            "args_template": {
                "industry": "<industry>",
                "limit": 3,
            },
        },
        {
            "tool": "corporate_tax_estimate",
            "purpose": (
                "Estimate corporate tax using adjusted taxable income. Confirm jurisdiction, "
                "QFZP status and qualifying-income share independently of the industry label."
            ),
            "args_template": {
                "annual_taxable_income_aed": "<annual_taxable_income_aed>",
                "is_free_zone": "<is_free_zone>",
                "is_qfzp": "<is_qfzp>",
                "qfzp_qualifying_pct": "<qfzp_qualifying_pct>",
                "industry": "<industry>",
            },
        },
        {
            "tool": "common_founder_mistakes",
            "purpose": "List the current curated founder mistakes",
            "args_template": {},
        },
    ],
    "market_research": [
        {
            "tool": "data_dubai_search",
            "purpose": "Search Dubai dataset metadata. Access to records is separate.",
            "args_template": {"query": "<topic>"},
        },
        {
            "tool": "fcsc_search_dataset",
            "purpose": "Search UAE federal datasets if available. Report any timeout as a gap.",
            "args_template": {"query": "<topic>"},
        },
        {
            "tool": "khda_search_school",
            "purpose": "If the topic touches education, search KHDA schools",
            "args_template": {"area": "<area>"},
        },
        {
            "tool": "cbuae_exchange_rates",
            "purpose": "Get current FX context for any cross-border numbers",
            "args_template": {},
        },
    ],
    "compliance_checkup": [
        {
            "tool": "esr_status",
            "purpose": "Check ESR cessation and any surviving historical-period obligations",
            "args_template": {},
        },
        {
            "tool": "aml_requirements",
            "purpose": "Check AML/CFT obligations for the business category",
            "args_template": {"business_category": "<category>"},
        },
        {
            "tool": "ubo_filing_guide",
            "purpose": "Review UBO register requirements against the company's records",
            "args_template": {},
        },
        {
            "tool": "pdpl_compliance",
            "purpose": "Review data protection guidance for the applicable jurisdiction",
            "args_template": {"jurisdiction": "<jurisdiction>"},
        },
        {
            "tool": "vat_filing_calendar",
            "purpose": "Estimate registration status. Check the assigned period with the FTA.",
            "args_template": {"annual_revenue_aed": "<taxable_supplies_and_imports_12m_aed>"},
        },
    ],
    "relocation": [
        {
            "tool": "visa_recommend",
            "purpose": "Recommend the right visa for the relocation profile",
            "args_template": {"profile": "<profile>"},
        },
        {
            "tool": "khda_search_school",
            "purpose": "Find suitable schools for the family",
            "args_template": {"curriculum": "<curriculum>"},
        },
        {
            "tool": "weather_uae_icao",
            "purpose": "Sanity-check the weather at the destination airport",
            "args_template": {"icao": "OMDB"},
        },
        {
            "tool": "uae_holidays",
            "purpose": "Show the calendar so the founder can plan around it",
            "args_template": {"year": "<year>"},
        },
        {
            "tool": "prayer_times_for",
            "purpose": "Show daily prayer times in the destination city",
            "args_template": {"city": "Dubai"},
        },
    ],
}


VALID_PLAN_CATEGORIES = set(PLAN_TEMPLATES.keys())


# ----------------------------------------------------------------------------
# Tools
# ----------------------------------------------------------------------------


async def plan_query(
    category: str,
    inputs: dict[str, object] | None = None,
) -> dict[str, object]:
    """
    Build a multi-tool execution plan for a query category.

    Args:
        category: One of: founder_setup, market_research, compliance_checkup,
            relocation.
        inputs: Optional dict of named inputs the LLM can substitute into
            the plan's args templates (e.g., {"budget_aed": 25000}).

    Returns:
        Structured plan: list of tool calls in order, each with a purpose
        and an args template the LLM can fill in.
    """
    if category not in VALID_PLAN_CATEGORIES:
        return (
            ToolResponse[dict[str, object]]
            .fail(
                error=(f"category must be one of {sorted(VALID_PLAN_CATEGORIES)}, got {category!r}")
            )
            .model_dump()
        )

    plan = deepcopy(PLAN_TEMPLATES[category])
    industry = (inputs or {}).get("industry")
    if category == "founder_setup" and isinstance(industry, str) and industry in SETUP_INDUSTRIES:
        for step in plan:
            accepted = {
                "bank_recommendation": BANK_INDUSTRIES,
                "corporate_tax_estimate": TAX_INDUSTRIES,
            }.get(step["tool"])
            if accepted:
                step["args_template"]["industry"] = _industry_for(industry, accepted)
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "category": category,
                "step_count": len(plan),
                "steps": plan,
                "inputs_provided": inputs or {},
                "execution_note": (
                    "Each step describes a tool to call and an args template. "
                    "Check each tool's accepted industry categories. A mapped category is "
                    "only a planning aid. Substitute the input values, then call recommend_tools "
                    "first if you are unsure which exact tool name matches, or "
                    "call the named tool directly if it is in the catalogue."
                ),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def list_plan_categories() -> dict[str, object]:
    """List the available plan categories."""
    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "count": len(PLAN_TEMPLATES),
                "categories": [
                    {
                        "id": category,
                        "step_count": len(steps),
                        "first_step_tool": steps[0]["tool"] if steps else None,
                    }
                    for category, steps in PLAN_TEMPLATES.items()
                ],
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


async def synthesize_report(
    title: str,
    sections: list[dict[str, object]] | None = None,
    domains_referenced: list[str] | None = None,
) -> dict[str, object]:
    """
    Build a structured Markdown report skeleton from named sections.

    Args:
        title: Report title.
        sections: List of {heading, body} dicts. Each becomes an H2 section.
        domains_referenced: Names of knowledge domains actually used in the
            supplied sections. Omit if the source domains are unknown.

    Returns:
        A Markdown report string the LLM can present directly. Includes a
        knowledge block with the dates of the caller-declared source domains.
    """
    if not title.strip():
        return ToolResponse[dict[str, object]].fail(error="title must not be empty").model_dump()

    registry = get_knowledge_registry()
    registered_domains = registry.all()
    selected_names = sorted(set(domains_referenced or []))
    unknown = [name for name in selected_names if name not in registered_domains]
    if unknown:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"Unknown knowledge domains: {', '.join(unknown)}")
            .model_dump()
        )
    domains = {name: registered_domains[name] for name in selected_names}

    sections = sections or []
    section_count = 0
    body_parts: list[str] = [f"# {title}", ""]
    for section in sections:
        if not isinstance(section, dict):
            continue
        heading = str(section.get("heading", "")).strip()
        body = str(section.get("body", "")).strip()
        if not heading:
            continue
        section_count += 1
        body_parts.append(f"## {heading}")
        body_parts.append("")
        if body:
            body_parts.append(body)
            body_parts.append("")

    # Only the caller knows which tools supplied the report's content.
    # Registry membership alone is not evidence that a domain contributed.
    body_parts.append("---")
    body_parts.append("")
    body_parts.append("## Knowledge freshness")
    body_parts.append("")
    body_parts.append(
        "The caller identified these MCP-Dubai knowledge domains as sources:"
        if domains
        else "No source domains were supplied; the freshness of this report is unverified."
    )
    body_parts.append("")
    for name, meta in sorted(domains.items()):
        line = (
            f"- **{name}**: latest recorded update {meta.knowledge_date}, "
            f"volatility {meta.volatility}"
        )
        if meta.full_review_date:
            line += f"; full review {meta.full_review_date}"
        if meta.last_refresh_scope:
            # A scope recorded on a full review is not a targeted refresh.
            label = (
                "review scope" if meta.full_review_date == meta.knowledge_date else "targeted scope"
            )
            line += f"; {label}: {meta.last_refresh_scope}"
        body_parts.append(line)
    body_parts.append("")
    body_parts.append("Always verify quoted figures with the official source before acting.")

    markdown = "\n".join(body_parts)

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "markdown": markdown,
                "title": title,
                "section_count": section_count,
                "domains_referenced": selected_names,
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )


# setup_advisor accepts a wider industry vocabulary than the tax and banking
# tools. Map the extra values onto the closest accepted category so the plan
# never contains a step that is certain to be rejected.
_INDUSTRY_FALLBACKS: dict[str, str] = {
    "ai": "tech",
    "blockchain": "tech",
    "crypto": "fintech",
    "education": "general",
    "fb": "general",
    "retail": "ecommerce",
    "import_export": "trading",
}


def _industry_for(industry: str, accepted: set[str]) -> str:
    if industry in accepted:
        return industry
    fallback = _INDUSTRY_FALLBACKS.get(industry, "general")
    return fallback if fallback in accepted else "general"


async def analyze_setup_decision(
    activity: str,
    budget_aed: int,
    industry: str = "general",
) -> dict[str, object]:
    """
    Build a complete cross-tool analysis brief for a founder setup decision.

    This is a meta-tool that returns a STRUCTURED PLAN, not a final answer.
    The LLM should execute the plan steps and synthesize a final brief.
    """
    if budget_aed < 0:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=f"budget_aed must be >= 0, got {budget_aed}")
            .model_dump()
        )
    # Step 1 forwards the industry unchanged to setup_advisor, so an industry
    # outside its vocabulary would produce a plan whose first step must fail.
    if industry not in SETUP_INDUSTRIES:
        return (
            ToolResponse[dict[str, object]]
            .fail(error=(f"industry must be one of {sorted(SETUP_INDUSTRIES)}, got {industry!r}"))
            .model_dump()
        )

    plan = [
        {
            "step": 1,
            "tool": "setup_advisor",
            "args": {
                "activity": activity,
                "budget_aed": budget_aed,
                "industry": industry,
                "needs_visa": True,
                "visa_count": 1,
            },
            "purpose": "Get the headline jurisdiction recommendation",
        },
        {
            "step": 2,
            "tool": "compare_free_zones",
            "args": {
                "budget_aed": budget_aed,
                "visa_count": 1,
                "limit": 5,
            },
            "purpose": "Get a cost-ranked free zone shortlist",
        },
        {
            "step": 3,
            "tool": "qfzp_check",
            "args": {"industry": _industry_for(industry, TAX_INDUSTRIES), "is_free_zone": True},
            "purpose": "Review QFZP conditions. An industry label cannot establish eligibility.",
        },
        {
            "step": 4,
            "tool": "bank_recommendation",
            "args": {"industry": _industry_for(industry, BANK_INDUSTRIES), "limit": 3},
            "purpose": "Get 3 bank candidates for this industry",
        },
        {
            "step": 5,
            "tool": "common_founder_mistakes",
            "args": {},
            "purpose": "List the current curated founder mistakes",
        },
        {
            "step": 6,
            "tool": "setup_timeline_estimate",
            "args": {},
            "purpose": "Read the current setup and banking timeline estimates",
        },
    ]

    return (
        ToolResponse[dict[str, object]]
        .ok(
            {
                "plan": plan,
                "step_count": len(plan),
                "synthesis_instructions": (
                    "Execute steps 1 to 6 in order. Then call synthesize_report "
                    "with the domains_referenced actually used and sections: "
                    "'Recommendation', 'Free Zone Shortlist', "
                    "'Tax Treatment', 'Banking', 'Mistakes to Avoid', and "
                    "'Timeline'. The final report should be ~600 words."
                ),
            },
            knowledge=KNOWLEDGE,
        )
        .model_dump()
    )
