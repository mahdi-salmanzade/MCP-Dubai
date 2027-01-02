<img src="static/logo.svg" alt="Dubai Setup Agent" width="80" height="80">

# Dubai Setup Agent

[Open the web app](https://dubai.mindzone.tech) · [Get the local edition](https://dubai.mindzone.tech/companion.zip)

## Source and licence

The [Dubai Setup Agent source](https://github.com/mahdi-salmanzade/MCP-Dubai/tree/main/setup_agent) is available under the [GNU Affero General Public License version 3 only](static/AGPL-LICENSE.txt) (`AGPL-3.0-only`). The desktop companion includes the application source and installs [MCP-Dubai 0.6.0](https://pypi.org/project/mcp-dubai/0.6.0/) under the same licence. The [IBM Plex fonts](static/ibm-plex-LICENSE.txt) and [Lucide icons](static/lucide-LICENSE.txt) retain their own licences.

## Try the judge demo

1. Choose **SaaS startup**. Confirm **AED 25,000**, **2 visas**, and **Licence only**. Select **Generate plan**.
2. Inspect the two leads, Meydan at AED 16,200 including two visa allocations and Dtec at AED 18,000 for a flexi desk. Check the terms, price dates and authority links. Open **Agent activity** under the plan title to see the actual tool calls.
3. Choose **Try 7 visas** or type “What if I need seven visas instead?” and confirm the update. The old leads disappear. A second search drops the price constraint for diagnosis only. Even with no price filter, the current tech records cannot establish a seven-visa fit. **Try 6 visas** shows Meydan at AED 23,600 before visa issuance.
4. Open **Review quote request** to inspect the unsent drafts in English and Arabic. **Download brief** offers a text file or the browser print dialog for PDF. **Undo** reruns the earlier brief.

These examples use the 29 December 2026 checkout. Both budget scopes screen published package subtotals. This can exclude options with a lower licence-only fee. A complete first-year cost still requires an itemised quote. A sector tag does not confirm permission for an activity. Verify prices, visa capacity and approvals with the relevant authorities. This independent research tool cannot contact providers, file paperwork or handle payments.

## Bring your own agent

**Use the planner in Codex.** With the [Codex CLI](https://developers.openai.com/codex/cli/) installed, sign in through the CLI if necessary. Add the read-only [MCP server](https://developers.openai.com/codex/mcp/) and start a new session.

```sh
codex login
codex mcp add dubai-setup --url https://dubai.mindzone.tech/mcp
```

**Use another MCP client.** Add `https://dubai.mindzone.tech/mcp` as a Streamable HTTP server without authentication. A client needs structured tool support. The server is stateless. A GET in an address bar does not run a tool. **Connect agent → Other agents → Test MCP endpoint** verifies server discovery independently of your client.

| Tool | Input | Output |
| --- | --- | --- |
| `read_setup_request` | `text`, an English description | Suggested fields and missing requirements for confirmation |
| `plan_dubai_setup` | `brief`, confirmed fields shown below | Route, comparisons, diagnosis, checklist, sources, trace and bilingual drafts |

```json
{
  "brief": {
    "activity": "Subscription software",
    "industry": "saas",
    "budget_aed": 25000,
    "budget_scope": "licence",
    "visa_count": 2,
    "needs_local_trade": false,
    "needs_physical_office": false
  }
}
```

**Use your own model in the web interface.** Download the local edition, extract it and follow README.txt. It requires Python 3.11 or newer and installs dependencies in an isolated environment on first launch. Alternatively, from a checkout with this project installed, run the following.

```sh
python -m setup_agent --local --open
```

In the local app at [127.0.0.1:8765](http://127.0.0.1:8765), choose **Connect agent**. Select Codex for the existing signed-in CLI, or **Local model** for Ollama (11434), LM Studio (1234) or another trusted loopback port. The server must expose unauthenticated OpenAI-compatible `/v1/models` and `/v1/chat/completions`. Select a chat model that returns valid JSON. **Disconnect** switches back to the built-in classifier. Stop the local server with Ctrl+C.

The local app invokes [Codex non-interactively](https://developers.openai.com/codex/noninteractive/) using an ephemeral, read-only process in a temporary directory. The CLI handles authentication and sends the description to OpenAI using the user's allowance. Local servers can forward data to other providers. The public deployment has no provider access. Do not expose the local edition through a tunnel or reverse proxy.

## How the application works

- `intent.py` classifies English activity descriptions with short lexical cues and a small TF-IDF nearest-neighbour model trained on 54 app-specific phrases. Deterministic rules extract amounts, scope, visa count and operating requirements. Unknown fields stay editable. The public app needs no external LLM key.
- `local_models.py` and `server.py` optionally use the selected model to interpret descriptions. The server validates structured output and checks numeric and operating requirements against the text. The user confirms a structured brief before the web app runs the comparison.
- `workflow.py` calls existing MCP-Dubai Python functions directly. It passes the requested visa count to `setup_advisor` and `compare_free_zones`, checks `free_zone_details`, branches into diagnostic lookups for empty results and adapts `business_letter_template` for bilingual correspondence. The public MCP endpoint exposes only the two application tools.
- `static/` holds the interface, local IBM Plex Sans and IBM Plex Sans Arabic fonts, licence notices and artwork. The tab keeps up to eight confirmed briefs in session storage. **My plans → Clear history** removes them. You can undo this while the dialog stays open. The server has no user database or request-content analytics. Network infrastructure can process request metadata. Use synthetic information and keep personal data out of the planner.

This is a separate application built on the existing MCP-Dubai toolkit. The desktop bundle uses the published MCP-Dubai 0.6.0 data. The hosted image uses a wheel built from this checkout. Packages without comparable subtotals require quotes and may show no leads.

## Develop and verify

Run these commands from the repository root with Python 3.12. The web application is separate from the existing stdio server.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]' 'uvicorn>=0.35,<1' 'starlette>=0.48,<2' tzdata
python -m pytest -o addopts='' -q tests setup_agent/tests
python -m ruff check setup_agent
python -m mypy --explicit-package-bases setup_agent
python -m setup_agent --local --port 8766
```

In a separate terminal with Node, Playwright and Chrome available, run `node setup_agent/tests/browser.cjs` for localhost or `node setup_agent/tests/browser.cjs https://dubai.mindzone.tech` for the public app. Provider tests use mocked transports. The browser suite covers an edited brief, source links, exports, undo, history, an ambiguous budget and MCP discovery at three viewport widths.

## Deployment

The dedicated Cloudflare Worker handles the custom domain and static assets. Its allowlist forwards only public operations to the standalone Python application. The Fly.io app uses a single shared machine with automatic stop and start. The first API request after idle can take longer. Local connections stay disabled.

After reviewing the target names in `deploy/`, run these commands from the repository root with the virtual environment activated and the intended accounts selected. They update the existing public deployment and can incur provider charges.

```sh
python -m pip install build 'hatchling==1.33.0'
stage="$(setup_agent/deploy/stage.sh)"
(cd "$stage" && flyctl deploy --ha=false --remote-only)
(cd setup_agent/deploy && wrangler deploy)
```

The staging script copies a fresh MCP-Dubai wheel and only the allowlisted source and assets from the companion. Keep the working tree, unrelated projects and personal settings outside the Docker context. Verify `/health` returns `local: false` and rerun the browser suite after release. The public endpoint is intentionally anonymous. No permanent service availability is guaranteed.
