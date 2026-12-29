# Dubai Setup Agent

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Championship judges need to try the planner in a browser with no account or installation. Founders comparing Dubai business setup options need to understand the trade-offs, what to verify and who to ask. People with a preferred agent can work in their own client or bring their model to the local edition.

## Product Purpose

Help someone move from a business idea to a setup route worth investigating, a comparison of potential providers and a request for a current quote. The web companion lives in `setup_agent/` within MCP-Dubai.

## Positioning

MCP-Dubai tools check the founder's confirmed requirements against reference records. The user can inspect dates, sources and tool activity, change one requirement and compare the outcome. The same planning functions are available to other agents.

## Operating Context

The public app is at [dubai.mindzone.tech](https://dubai.mindzone.tech). The judge walkthrough starts with the SaaS example, changes the visa requirement from two to seven, then inspects the explanation, bilingual drafts and brief. The public site uses the built-in classifier. The downloadable companion offers access to a signed-in Codex CLI or a compatible local model.

## Capabilities and Constraints

- Confirm the parsed activity, licence or full-year budget, visa count and operating needs before comparison. Keep manual entry available.
- Historical licence costs and recorded visa limits are leads. Show what the records cannot confirm. Neither a sector tag nor an estimate establishes eligibility, approval or the full cost.
- Keep authority links, editable inputs, undo, tab-local history and English and Arabic draft exports. The agent cannot file, pay or send correspondence.
- Keep personal identifiers and credentials out of prompts. The public server does not connect to a visitor's local model or sign them in to Codex.

## Evidence on Hand

The walkthrough is in `setup_agent/README.md`. `setup_agent/workflow.py` defines the checks, citations and draft content. `setup_agent/tests/browser.cjs` exercises the browser flow. Use these real operations and their outputs for the demonstration.

## Product Principles

1. Make a complete example usable without configuration.
2. Let the user correct assumptions before each comparison.
3. Keep evidence close to the decision it informs.
4. Preserve the user's choice of agent and control over sharing.
