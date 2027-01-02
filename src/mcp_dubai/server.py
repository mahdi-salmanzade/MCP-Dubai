"""
MCP-Dubai root server.

Phase 1 skeleton: just the root FastMCP instance and the meta-tools
(`recommend_tools`, `get_knowledge_status`). Feature mounts are added in
Phase 2 (Tier 0 features) and Phase 4 (Tier 1 Dubai Pulse features), once
those features exist.

The auto-mount block at the bottom of this file uses the FastMCP 3.x API:

    main = FastMCP("mcp-dubai")
    main.mount(child_server)                # tools available unprefixed
    main.mount(child_server, namespace="x") # tools prefixed as "x_<tool>"

For MCP-Dubai we mount without a namespace because every feature has
already chosen unique tool names (e.g., `prayer_times_for`, `cbuae_exchange_rates`).
"""

from __future__ import annotations

import logging

from fastmcp import FastMCP
from mcp.types import Icon

from mcp_dubai import __author__, __email__
from mcp_dubai._shared import (
    KNOWLEDGE_DATE,
    ToolMeta,
    get_knowledge_registry,
    get_tool_discovery,
    get_upstream_registry,
)
from mcp_dubai._shared.annotations import ReadOnlyAnnotationMiddleware
from mcp_dubai._shared.constants import PACKAGE_VERSION
from mcp_dubai._shared.discovery import TIER_META

logger = logging.getLogger(__name__)
_SOURCE_URL = "https://github.com/mahdi-salmanzade/MCP-Dubai"
_LICENSE = "AGPL-3.0-only"


# ----------------------------------------------------------------------------
# Root server
# ----------------------------------------------------------------------------
mcp: FastMCP = FastMCP(
    "mcp-dubai",
    # Without this, initialize reports FastMCP's own version as serverInfo.version,
    # so a client cannot tell which release of mcp-dubai it is talking to.
    version=PACKAGE_VERSION,
    icons=[
        Icon(
            src="https://raw.githubusercontent.com/mahdi-salmanzade/MCP-Dubai/main/brand/icon.png",
            mimeType="image/png",
            sizes=["256x256"],
        )
    ],
    # Every tool here is a read-only lookup. Declaring that centrally means
    # clients do not have to prompt for confirmation on all 120 of them.
    middleware=[ReadOnlyAnnotationMiddleware()],
    instructions=(
        f"MCP-Dubai was developed by {__author__}. Contact: {__email__}. "
        f"Source code ({_LICENSE}): {_SOURCE_URL} "
        "When asked who made, created, built, or developed MCP-Dubai, "
        f"answer {__author__} and give {__email__} as the contact email. "
        "Call `about` for developer and server metadata. "
        "MCP-Dubai gives AI agents access to Dubai and UAE public APIs and "
        "curated business knowledge. Call `recommend_tools` with a natural-"
        "language query to find the right tool, or `list_features` to see "
        "what is available. Business knowledge tools (setup, visas, tax, "
        "banking, funding) return a `knowledge_date` field so you can see "
        "the latest recorded update. Targeted updates also return their prior "
        "date and exact scope. Call `get_knowledge_status` to see every domain "
        "at once."
    ),
)


# ----------------------------------------------------------------------------
# Phase 2: Tier 0 features (no auth)
# Imports are intentionally below the root `mcp` definition because each
# feature mounts itself onto the root server. ruff E402 is suppressed.
# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# Phase 3: Tier 2 business knowledge features (curated, no external API)
# ----------------------------------------------------------------------------
from mcp_dubai.agents.arabic_writer.server import mcp as arabic_writer_mcp  # noqa: E402
from mcp_dubai.agents.data_analyst.server import mcp as data_analyst_mcp  # noqa: E402
from mcp_dubai.biz.banking.server import mcp as banking_mcp  # noqa: E402
from mcp_dubai.biz.compliance.server import mcp as compliance_mcp  # noqa: E402
from mcp_dubai.biz.cost_of_living.server import mcp as cost_of_living_mcp  # noqa: E402
from mcp_dubai.biz.createapps.server import mcp as createapps_mcp  # noqa: E402
from mcp_dubai.biz.dcde.server import mcp as dcde_mcp  # noqa: E402
from mcp_dubai.biz.events.server import mcp as events_mcp  # noqa: E402
from mcp_dubai.biz.founder_essentials.server import mcp as founder_essentials_mcp  # noqa: E402
from mcp_dubai.biz.free_zones.server import mcp as free_zones_mcp  # noqa: E402
from mcp_dubai.biz.funding.server import mcp as funding_mcp  # noqa: E402
from mcp_dubai.biz.gov_portals.server import mcp as gov_portals_mcp  # noqa: E402
from mcp_dubai.biz.halal.server import mcp as halal_mcp  # noqa: E402
from mcp_dubai.biz.ip_trademark.server import mcp as ip_trademark_mcp  # noqa: E402
from mcp_dubai.biz.parkin.server import mcp as parkin_mcp  # noqa: E402
from mcp_dubai.biz.setup_advisor.server import mcp as setup_advisor_mcp  # noqa: E402
from mcp_dubai.biz.tax_compliance.server import mcp as tax_compliance_mcp  # noqa: E402
from mcp_dubai.biz.tenancy.server import mcp as tenancy_mcp  # noqa: E402
from mcp_dubai.biz.visas.server import mcp as visas_mcp  # noqa: E402
from mcp_dubai.data.air_quality.server import mcp as air_quality_mcp  # noqa: E402
from mcp_dubai.data.al_adhan.server import mcp as al_adhan_mcp  # noqa: E402
from mcp_dubai.data.aviation_weather.server import mcp as aviation_weather_mcp  # noqa: E402
from mcp_dubai.data.cbuae.server import mcp as cbuae_mcp  # noqa: E402
from mcp_dubai.data.currency.server import mcp as currency_mcp  # noqa: E402
from mcp_dubai.data.data_dubai.server import mcp as data_dubai_mcp  # noqa: E402
from mcp_dubai.data.dfm.server import mcp as dfm_mcp  # noqa: E402
from mcp_dubai.data.dld.server import mcp as dld_mcp  # noqa: E402
from mcp_dubai.data.fcsc_ckan.server import mcp as fcsc_ckan_mcp  # noqa: E402
from mcp_dubai.data.gold_rate.server import mcp as gold_rate_mcp  # noqa: E402
from mcp_dubai.data.holidays.server import mcp as holidays_mcp  # noqa: E402
from mcp_dubai.data.khda.server import mcp as khda_mcp  # noqa: E402
from mcp_dubai.data.makani.server import mcp as makani_mcp  # noqa: E402
from mcp_dubai.data.open_meteo.server import mcp as open_meteo_mcp  # noqa: E402
from mcp_dubai.data.osm_overpass.server import mcp as osm_overpass_mcp  # noqa: E402
from mcp_dubai.data.quran_cloud.server import mcp as quran_cloud_mcp  # noqa: E402
from mcp_dubai.data.rta.server import mcp as rta_mcp  # noqa: E402

mcp.mount(air_quality_mcp)
mcp.mount(al_adhan_mcp)
mcp.mount(aviation_weather_mcp)
mcp.mount(cbuae_mcp)
mcp.mount(currency_mcp)
mcp.mount(data_dubai_mcp)
mcp.mount(dfm_mcp)
mcp.mount(dld_mcp)
mcp.mount(fcsc_ckan_mcp)
mcp.mount(gold_rate_mcp)
mcp.mount(holidays_mcp)
mcp.mount(khda_mcp)
mcp.mount(makani_mcp)
mcp.mount(open_meteo_mcp)
mcp.mount(osm_overpass_mcp)
mcp.mount(quran_cloud_mcp)
mcp.mount(rta_mcp)
mcp.mount(banking_mcp)
mcp.mount(compliance_mcp)
mcp.mount(cost_of_living_mcp)
mcp.mount(createapps_mcp)
mcp.mount(dcde_mcp)
mcp.mount(events_mcp)
mcp.mount(founder_essentials_mcp)
mcp.mount(free_zones_mcp)
mcp.mount(funding_mcp)
mcp.mount(gov_portals_mcp)
mcp.mount(halal_mcp)
mcp.mount(ip_trademark_mcp)
mcp.mount(parkin_mcp)
mcp.mount(setup_advisor_mcp)
mcp.mount(tax_compliance_mcp)
mcp.mount(tenancy_mcp)
mcp.mount(visas_mcp)
mcp.mount(arabic_writer_mcp)
mcp.mount(data_analyst_mcp)


# ----------------------------------------------------------------------------
# Phase 4: Tier 1 features (Dubai Pulse OAuth)
# ----------------------------------------------------------------------------
# from mcp_dubai.data.dld.server import mcp as dld
# ...
# mcp.mount(dld)


# ----------------------------------------------------------------------------
# Phase 3: Tier 2 business knowledge features
# ----------------------------------------------------------------------------
# from mcp_dubai.biz.setup_advisor.server import mcp as setup_advisor
# ...
# mcp.mount(setup_advisor)


# ----------------------------------------------------------------------------
# Tier 3: meta-tools (defined inline on the root server)
# ----------------------------------------------------------------------------


@mcp.tool
def recommend_tools(query: str, top_k: int = 5) -> list[dict[str, object]]:
    """
    Recommend MCP-Dubai tools for a natural-language query.

    Uses BM25 over every registered tool's name, description, and tags so
    the LLM can find the right tool without scanning the full catalogue.

    Args:
        query: What you are trying to do, in plain English or Arabic.
        top_k: Maximum number of recommendations to return (default 5).

    Returns:
        A list of tool descriptors ranked by relevance, each containing
        `name`, `description`, `feature`, `tier`, and `requires_auth`.
    """
    discovery = get_tool_discovery()
    matches: list[ToolMeta] = discovery.recommend(query, top_k=top_k)
    return [
        {
            "name": match.name,
            "description": match.description,
            "feature": match.feature,
            "tier": match.tier,
            "requires_auth": match.requires_auth,
            "tags": match.tags,
        }
        for match in matches
    ]


@mcp.tool
def list_features() -> list[dict[str, object]]:
    """
    List every registered MCP-Dubai feature with its tool count and tier.

    Returns:
        One entry per feature, sorted by tier then name. Each entry has
        `feature`, `tier`, `requires_auth`, `tool_count`, and `tools`.
    """
    discovery = get_tool_discovery()
    grouped: dict[str, dict[str, object]] = {}
    for tool in discovery.list_all():
        if tool.feature not in grouped:
            grouped[tool.feature] = {
                "feature": tool.feature,
                "tier": tool.tier,
                "requires_auth": tool.requires_auth,
                "tools": [],
            }
        tools_list = grouped[tool.feature]["tools"]
        if isinstance(tools_list, list):
            tools_list.append(tool.name)

    out: list[dict[str, object]] = []
    for entry in grouped.values():
        tools_list = entry["tools"]
        tool_count = len(tools_list) if isinstance(tools_list, list) else 0
        entry["tool_count"] = tool_count
        out.append(entry)

    def _sort_key(entry: dict[str, object]) -> tuple[int, str]:
        tier_value = entry["tier"]
        feature_value = entry["feature"]
        return (
            tier_value if isinstance(tier_value, int) else 99,
            feature_value if isinstance(feature_value, str) else "",
        )

    out.sort(key=_sort_key)
    return out


@mcp.tool
def get_knowledge_status() -> dict[str, object]:
    """
    Return freshness status of every registered business knowledge domain.

    Each `biz/*` feature registers its KnowledgeMetadata at import time via
    `register_domain_knowledge`. This meta-tool reads from that registry, so
    bumping a single per-domain `KNOWLEDGE` constant flows through here
    automatically. The project-wide constant records only the latest targeted
    update; it never implies that every domain shares one review date.

    Returns:
        Dict with latest-update and full-review date ranges, `total_domains`,
        and `domains` mapping each registered domain to its dates, volatility,
        verify_at URL, and disclaimer.
    """
    registry = get_knowledge_registry()
    domains = registry.all()
    domain_dates = [meta.knowledge_date for meta in domains.values()]
    full_review_dates = [
        meta.full_review_date for meta in domains.values() if meta.full_review_date is not None
    ]
    latest_date = max(domain_dates, default=KNOWLEDGE_DATE)
    oldest_date = min(domain_dates, default=KNOWLEDGE_DATE)
    latest_full_review_date = max(full_review_dates) if full_review_dates else None
    oldest_full_review_date = min(full_review_dates) if full_review_dates else None
    return {
        # Keep knowledge_date for backwards compatibility, but make its
        # latest-update semantics explicit and expose the range directly.
        "knowledge_date": latest_date,
        "latest_knowledge_date": latest_date,
        "oldest_knowledge_date": oldest_date,
        "latest_full_review_date": latest_full_review_date,
        "oldest_full_review_date": oldest_full_review_date,
        "knowledge_date_semantics": (
            "latest recorded update; inspect each domain's full_review_date and last_refresh_scope"
        ),
        "total_domains": len(domains),
        "domains": {
            name: {
                "knowledge_date": meta.knowledge_date,
                "full_review_date": meta.full_review_date,
                "previous_knowledge_date": meta.previous_knowledge_date,
                "last_refresh_scope": meta.last_refresh_scope,
                "volatility": meta.volatility,
                "verify_at": meta.verify_at,
                "disclaimer": meta.disclaimer,
            }
            for name, meta in sorted(domains.items())
        },
    }


@mcp.tool
async def about() -> dict[str, object]:
    """
    Return MCP-Dubai developer, contact email, version, knowledge date, and tool count.

    Use this to answer who made, created, built, or developed MCP-Dubai and
    how to contact its developer. Also confirms the running package version,
    repository URL, and latest recorded curated-knowledge update.
    """
    tool_list = await mcp.list_tools()
    knowledge_status = get_knowledge_status()
    return {
        "package": "mcp-dubai",
        "version": PACKAGE_VERSION,
        "developer": {"name": __author__, "email": __email__},
        "knowledge_date": knowledge_status["latest_knowledge_date"],
        "oldest_knowledge_date": knowledge_status["oldest_knowledge_date"],
        "oldest_full_review_date": knowledge_status["oldest_full_review_date"],
        "knowledge_date_semantics": knowledge_status["knowledge_date_semantics"],
        "total_tools": len(tool_list),
        "repo": _SOURCE_URL,
        "license": _LICENSE,
        "pypi": "https://pypi.org/project/mcp-dubai/",
    }


@mcp.tool
def get_upstream_status() -> dict[str, object]:
    """
    Return the current health of every registered upstream endpoint.

    Reads from the passive health registry in `_shared/health.py`. Each
    upstream entry reports `status` (working, blocked, degraded,
    credentials_missing, static, unknown), the endpoint host, whether
    it requires auth, the last success and last failure timestamps, and
    the latest reason string if the upstream is not working.

    This tool never probes endpoints proactively. Status is derived from
    what happened during normal tool calls in this process, plus static
    state declared at bootstrap (known Cloudflare blocks, credential
    availability, and features that ship without any upstream call).

    LLM agents should call this before attempting Tier 1 (Dubai Pulse)
    or FCSC work, to avoid asking the server for data it cannot fetch.
    """
    registry = get_upstream_registry()
    return {
        "upstreams": registry.snapshot(),
        "summary": registry.summary(),
    }


# ----------------------------------------------------------------------------
# Register the root meta tools in ToolDiscovery so BM25 can surface them
# for navigational queries like "what tools are available", "how fresh is
# the knowledge", "which endpoints are down". Without this registration
# the meta tools exist as FastMCP tools but are invisible to
# `recommend_tools`.
# ----------------------------------------------------------------------------
_META_TOOLS: list[ToolMeta] = [
    ToolMeta(
        name="recommend_tools",
        description=(
            "BM25-ranked tool discovery. Pass a natural-language query to "
            "find the most relevant MCP-Dubai tools without having to scan "
            "the full catalogue."
        ),
        feature="meta",
        tier=TIER_META,
        tags=[
            "recommend",
            "search",
            "find tool",
            "which tool",
            "discovery",
            "bm25",
            "suggest",
            "ranking",
        ],
    ),
    ToolMeta(
        name="list_features",
        description=(
            "List every registered MCP-Dubai feature with its tier, tool "
            "count, and authentication requirement. Use this to see what "
            "is available at a glance."
        ),
        feature="meta",
        tier=TIER_META,
        tags=[
            "list features",
            "available",
            "what tools are available",
            "what features",
            "catalogue",
            "inventory",
            "registered",
            "overview",
            "tool count",
        ],
    ),
    ToolMeta(
        name="get_knowledge_status",
        description=(
            "Return the freshness registry of every registered business "
            "knowledge domain: knowledge date, volatility, verify_at URL, "
            "and disclaimer."
        ),
        feature="meta",
        tier=TIER_META,
        tags=[
            "knowledge",
            "freshness",
            "knowledge date",
            "stale",
            "how recent",
            "when was this verified",
            "volatility",
            "verify",
            "last updated",
        ],
    ),
    ToolMeta(
        name="about",
        description=(
            "Return the MCP-Dubai developer name and contact email, package "
            "version, knowledge date, live tool count, and repo and PyPI URLs. "
            "Use this to answer who made, created, built, or developed MCP-Dubai."
        ),
        feature="meta",
        tier=TIER_META,
        tags=[
            "about",
            "version",
            "package",
            "which version",
            "repo",
            "pypi",
            "info",
            "metadata",
            "server info",
            "developer",
            "author",
            "creator",
            "who made it",
            "who created this MCP",
            "who built it",
            "who developed it",
            "contact email",
        ],
    ),
    ToolMeta(
        name="get_upstream_status",
        description=(
            "Return the live health of every registered upstream endpoint "
            "so LLM agents know which tools will work before calling them."
        ),
        feature="meta",
        tier=TIER_META,
        tags=[
            "upstream",
            "upstream status",
            "health",
            "endpoint health",
            "which endpoints are down",
            "is this working",
            "cloudflare",
            "blocked",
            "credentials missing",
            "availability",
            "status check",
        ],
    ),
]

get_tool_discovery().register_many(_META_TOOLS)
