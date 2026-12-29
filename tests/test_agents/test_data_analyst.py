"""Tests for data_analyst agent."""

from __future__ import annotations

import pytest

from mcp_dubai.agents.data_analyst import tools


class TestPlanQuery:
    @pytest.mark.asyncio
    async def test_tax_plan_requires_taxable_income_and_actual_jurisdiction(self) -> None:
        result = await tools.plan_query(category="founder_setup")
        data = result["data"]
        assert isinstance(data, dict)
        steps = data["steps"]
        assert isinstance(steps, list)
        tax = next(step for step in steps if step["tool"] == "corporate_tax_estimate")
        assert tax["args_template"]["annual_taxable_income_aed"] == "<annual_taxable_income_aed>"
        assert tax["args_template"]["is_free_zone"] == "<is_free_zone>"
        assert tax["args_template"]["is_qfzp"] == "<is_qfzp>"
        assert "projected_revenue" not in str(tax)

    @pytest.mark.asyncio
    async def test_founder_setup_plan(self) -> None:
        result = await tools.plan_query(
            category="founder_setup",
            inputs={"budget_aed": 25000, "industry": "saas"},
        )
        data = result["data"]
        assert isinstance(data, dict)
        assert data["category"] == "founder_setup"
        assert data["step_count"] == 6
        steps = data["steps"]
        assert isinstance(steps, list)
        tools_called = {s["tool"] for s in steps}
        assert "setup_advisor" in tools_called
        assert "compare_free_zones" in tools_called
        assert "common_founder_mistakes" in tools_called
        assert steps[0]["args_template"]["visa_count"] == steps[1]["args_template"]["visa_count"]

    @pytest.mark.asyncio
    async def test_plan_uses_supported_industries_without_modifying_templates(self) -> None:
        result = await tools.plan_query("founder_setup", {"industry": "ai"})
        steps = result["data"]["steps"]
        assert steps[4]["args_template"]["industry"] == "tech"
        fresh = await tools.plan_query("founder_setup")
        assert fresh["data"]["steps"][4]["args_template"]["industry"] == "<industry>"

    @pytest.mark.asyncio
    async def test_market_plan_distinguishes_dubai_and_federal_data(self) -> None:
        result = await tools.plan_query("market_research")
        steps = result["data"]["steps"]
        assert [s["tool"] for s in steps[:2]] == ["data_dubai_search", "fcsc_search_dataset"]
        assert "metadata" in steps[0]["purpose"]

    @pytest.mark.asyncio
    async def test_compliance_checkup_plan(self) -> None:
        result = await tools.plan_query(category="compliance_checkup")
        data = result["data"]
        assert isinstance(data, dict)
        steps = data["steps"]
        assert isinstance(steps, list)
        tools_called = {s["tool"] for s in steps}
        assert "esr_status" in tools_called
        assert "ubo_filing_guide" in tools_called

    @pytest.mark.asyncio
    async def test_relocation_plan(self) -> None:
        result = await tools.plan_query(category="relocation")
        data = result["data"]
        assert isinstance(data, dict)
        steps = data["steps"]
        assert isinstance(steps, list)
        tools_called = {s["tool"] for s in steps}
        assert "visa_recommend" in tools_called
        assert "khda_search_school" in tools_called
        assert "weather_uae_icao" in tools_called

    @pytest.mark.asyncio
    async def test_invalid_category(self) -> None:
        result = await tools.plan_query(category="quantum_computing")
        assert result["success"] is False


class TestListPlanCategories:
    @pytest.mark.asyncio
    async def test_lists_all_4_categories(self) -> None:
        result = await tools.list_plan_categories()
        data = result["data"]
        assert isinstance(data, dict)
        assert data["count"] == 4
        ids = {c["id"] for c in data["categories"]}  # type: ignore[union-attr]
        assert "founder_setup" in ids
        assert "compliance_checkup" in ids


class TestSynthesizeReport:
    @pytest.mark.asyncio
    async def test_basic_report(self) -> None:
        result = await tools.synthesize_report(
            title="Founder Setup Brief",
            sections=[
                {"heading": "Recommendation", "body": "Use IFZA."},
                {"heading": "Tax", "body": "9% above AED 375,000."},
            ],
        )
        data = result["data"]
        assert isinstance(data, dict)
        markdown = data["markdown"]
        assert isinstance(markdown, str)
        assert "# Founder Setup Brief" in markdown
        assert "## Recommendation" in markdown
        assert "## Tax" in markdown
        assert "## Knowledge freshness" in markdown

    @pytest.mark.asyncio
    async def test_report_includes_freshness_footer(self) -> None:
        # First force-register a domain so the freshness footer has something.
        from mcp_dubai._shared.knowledge import register_domain_knowledge
        from mcp_dubai._shared.schemas import KnowledgeMetadata

        register_domain_knowledge(
            "test_dom",
            KnowledgeMetadata(
                knowledge_date="2026-04-13",
                full_review_date="2025-12-01",
                previous_knowledge_date="2026-01-01",
                last_refresh_scope="Targeted fee update.",
                volatility="high",
            ),
        )
        result = await tools.synthesize_report(title="X", domains_referenced=["test_dom"])
        data = result["data"]
        assert isinstance(data, dict)
        markdown = data["markdown"]
        assert isinstance(markdown, str)
        assert "test_dom" in markdown
        assert "latest recorded update 2026-04-13" in markdown
        assert "full review 2025-12-01" in markdown
        assert "targeted scope: Targeted fee update." in markdown
        assert "verified 2026-04-13" not in markdown

    @pytest.mark.asyncio
    async def test_report_does_not_claim_unprovided_sources(self) -> None:
        result = await tools.synthesize_report(
            title="Notes",
            sections=[{"body": "Missing heading"}, {"heading": "Only rendered section"}],
        )
        data = result["data"]
        assert isinstance(data, dict)
        assert data["domains_referenced"] == []
        assert data["section_count"] == 1
        assert "freshness of this report is unverified" in str(data["markdown"])

    @pytest.mark.asyncio
    async def test_report_rejects_unknown_source_domain(self) -> None:
        result = await tools.synthesize_report(title="Notes", domains_referenced=["invented"])
        assert result["success"] is False
        assert "invented" in str(result["error"])

    @pytest.mark.asyncio
    async def test_empty_title_returns_error(self) -> None:
        result = await tools.synthesize_report(title="")
        assert result["success"] is False


class TestAnalyzeSetupDecision:
    @pytest.mark.asyncio
    async def test_returns_6_step_plan(self) -> None:
        result = await tools.analyze_setup_decision(
            activity="b2b saas",
            budget_aed=25000,
            industry="saas",
        )
        data = result["data"]
        assert isinstance(data, dict)
        assert data["step_count"] == 6
        plan = data["plan"]
        assert isinstance(plan, list)
        # Step 3 must be qfzp_check (the SaaS warning is the most important step)
        assert plan[2]["tool"] == "qfzp_check"

    @pytest.mark.asyncio
    async def test_negative_budget_returns_error(self) -> None:
        result = await tools.analyze_setup_decision(activity="x", budget_aed=-1)
        assert result["success"] is False

    @pytest.mark.asyncio
    @pytest.mark.parametrize("industry", ["ai", "blockchain", "crypto", "education", "fb"])
    async def test_plan_steps_accept_setup_only_industries(self, industry: str) -> None:
        from mcp_dubai.biz.banking.tools import bank_recommendation
        from mcp_dubai.biz.tax_compliance.tools import qfzp_check

        result = await tools.analyze_setup_decision(
            activity="x", budget_aed=30000, industry=industry
        )
        plan = result["data"]["plan"]
        assert plan[0]["args"]["industry"] == industry
        assert (await qfzp_check(**plan[2]["args"]))["success"] is True
        assert (await bank_recommendation(**plan[3]["args"]))["success"] is True

    @pytest.mark.asyncio
    async def test_rejects_industry_setup_advisor_would_reject(self) -> None:
        # Regression: "jewelry" is a banking industry but not a setup_advisor
        # one, so the plan's first step was certain to fail.
        result = await tools.analyze_setup_decision(
            activity="x", budget_aed=30000, industry="jewelry"
        )
        assert result["success"] is False
        assert "jewelry" in str(result["error"])

    @pytest.mark.asyncio
    async def test_every_plan_step_names_a_real_tool_with_valid_args(self) -> None:
        from mcp_dubai.server import mcp

        listed = await mcp.list_tools() if hasattr(mcp, "list_tools") else None
        if listed is None:
            listed = list((await mcp.get_tools()).values())
        schemas = {t.name: t.parameters for t in listed}
        result = await tools.analyze_setup_decision(activity="x", budget_aed=1, industry="saas")
        steps = [(s["tool"], s["args"]) for s in result["data"]["plan"]]
        steps += [(s["tool"], s["args_template"]) for v in tools.PLAN_TEMPLATES.values() for s in v]
        for name, args in steps:
            assert name in schemas, name
            assert set(args) <= set(schemas[name].get("properties", {})), name
            assert set(schemas[name].get("required", [])) <= set(args), name


class TestReportScopeLabel:
    @pytest.mark.asyncio
    async def test_full_review_scope_is_not_labelled_targeted(self) -> None:
        from mcp_dubai._shared.knowledge import register_domain_knowledge
        from mcp_dubai._shared.schemas import KnowledgeMetadata

        register_domain_knowledge(
            "test_full_review",
            KnowledgeMetadata(
                knowledge_date="2026-10-13",
                full_review_date="2026-10-13",
                last_refresh_scope="Full review of 2026-10-13.",
                volatility="low",
            ),
        )
        result = await tools.synthesize_report(title="X", domains_referenced=["test_full_review"])
        markdown = str(result["data"]["markdown"])
        assert "review scope: Full review of 2026-10-13." in markdown
        assert "targeted scope" not in markdown


class TestKnowledgeRegistration:
    def test_registers_with_registry(self) -> None:
        import importlib

        from mcp_dubai._shared.knowledge import get_knowledge_registry
        from mcp_dubai.agents.data_analyst import tools as da_tools

        importlib.reload(da_tools)
        meta = get_knowledge_registry().get("data_analyst")
        assert meta is not None
