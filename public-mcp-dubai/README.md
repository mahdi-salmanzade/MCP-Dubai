# MCP Dubai public reference service

[Explore the data](https://mcp-dubai-public.pingroom.workers.dev/explorer) or connect a Streamable HTTP MCP client to [the public endpoint](https://mcp-dubai-public.pingroom.workers.dev/mcp). No account is required.

The Worker and explorer use five [MCP-Dubai 0.6.0](https://github.com/mahdi-salmanzade/MCP-Dubai/releases/tag/v0.6.0) data files for free zones, banking, visas, living costs and founder guidance. The [December review](../AUDIT-2026-12-29.md) records sources, effective dates and limitations. Each of the 20 read-only tools runs against bundled data. The server cannot access private records or call live provider APIs. Keep personal information out of searches and filters.

The [Python package](https://pypi.org/project/mcp-dubai/) exposes the full 120 tools. The [ChatGPT Site](https://mcp-dubai.mahdibaddy.chatgpt.site/) is a separate deployment with its own sign-in rules.

## Update and verify

From this directory with a recent Node.js LTS release, run these commands.

```sh
npm ci
npm test
npm run dry-run
```

Run `npm run dev` to serve the reference service locally. The server and explorer import the same tool definitions. The build verifies the five SHA-256 digests in `scripts/datasets.json` before bundling. The manifest pins the reviewed Python commit. To update it, check the new fields and record dates against the Python tools, adapt the tool and explorer code, and update the tests. The build records input and output digests in `dist/provenance.json`.

## Production

The deployed service is the Cloudflare Worker `mcp-dubai-public`. The configuration preserves existing environment variables on deploy. Domain verification uses the optional `OPENAI_APPS_CHALLENGE` binding managed outside Git. After verifying the target and reviewing a dry run, use `npx wrangler deploy --keep-vars`. Confirm the service version at `/health`, the five review dates through `get_knowledge_status`, all 20 calls in `tests/fixtures.mjs`, the explorer, and the domain challenge.

## Licence

The software uses the [GNU Affero General Public License version 3 only](../LICENSE). [The original MIT notice](THIRD-PARTY-LICENSE.txt) applies to the earlier explorer and reference implementation from Sites revision `21961ab5519d51ade2ad3edf009069a9e4253440`. Data publishers retain their own terms and attribution requirements.
