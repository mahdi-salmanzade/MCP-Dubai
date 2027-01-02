import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {toolCases} from './fixtures.mjs';

const source = await readFile('dist/worker.js', 'utf8');
const {default: worker, publicTools, PROTOCOL_VERSIONS, REQUEST_LIMIT_BYTES} = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));
const origin = 'https://mcp-dubai-public.example';
const headers = {'content-type': 'application/json', accept: 'application/json, text/event-stream', 'mcp-protocol-version': '2025-11-25'};
const rpc = (method, params = {}, overrides = {}, env = {}) => worker.fetch(new Request(origin + '/mcp', {method: 'POST', headers: {...headers, ...overrides}, body: JSON.stringify({jsonrpc: '2.0', id: 1, method, params})}), env);
const result = async (method, params = {}, overrides = {}, env = {}) => (await (await rpc(method, params, overrides, env)).json());
const tool = async (name, args = {}, overrides = {}, env = {}) => (await result('tools/call', {name, arguments: args}, overrides, env)).result;
const initialize = version => result('initialize', {protocolVersion: version, capabilities: {}, clientInfo: {name: 'local-test', version: '1.0.0'}});

test('Anonymous initialization negotiates supported protocols and has no account or session', async () => {
  for (const version of PROTOCOL_VERSIONS) {
    const response = await rpc('initialize', {protocolVersion: version, capabilities: {}, clientInfo: {name: 'local-test', version: '1.0.0'}});
    const message = await response.json();
    assert.equal(message.result.protocolVersion, version);
    assert.equal(message.result.serverInfo.name, 'mcp-dubai-public');
    assert.match(message.result.instructions, /No account connection is required/);
    assert.match(message.result.instructions, /actual costs can vary substantially/);
    assert.equal(response.headers.get('mcp-session-id'), null);
    assert.equal(response.headers.get('www-authenticate'), null);
  }
  assert.equal((await initialize('unsupported')).result.protocolVersion, PROTOCOL_VERSIONS[0]);
  assert.equal((await result('initialize', {})).error.code, -32602);
});

test('Discovery exposes exactly 20 distinct audited public tools and complete noauth annotations', async () => {
  const listed = (await result('tools/list')).result.tools;
  assert.equal(listed.length, 20);
  assert.equal(new Set(listed.map(t => t.name)).size, 20);
  for (const descriptor of listed) {
    assert.equal(descriptor.annotations.readOnlyHint, true);
    assert.equal(descriptor.annotations.destructiveHint, false);
    assert.equal(descriptor.annotations.idempotentHint, true);
    assert.equal(descriptor.annotations.openWorldHint, false);
    assert.deepEqual(descriptor.securitySchemes, [{type: 'noauth'}]);
    assert.deepEqual(descriptor._meta.securitySchemes, descriptor.securitySchemes);
    assert.equal(descriptor.inputSchema.additionalProperties, false);
    assert.equal(descriptor.outputSchema.type, 'object');
    assert.equal(Object.hasOwn(descriptor, 'feature'), false);
  }
  const explorer = listed.find(tool => tool.name === 'open_dubai_explorer');
  assert.equal(explorer._meta.ui.resourceUri, 'ui://mcp-dubai/explorer');
  assert.ok(explorer._meta['openai/ui'].entrypoints.some(x => x.type === 'global'));
});

test('Every public tool executes anonymously against bundled data without any network or environment access', async () => {
  const previousFetch = globalThis.fetch;
  globalThis.fetch = () => {throw new Error('External fetch is prohibited by this test');};
  const env = new Proxy({}, {get() {throw new Error('Public tools must not read bindings or secrets');}});
  try {
    assert.deepEqual(new Set(toolCases.map(t => t.name)), new Set(publicTools.map(t => t.name)));
    for (const fixture of toolCases) {
      const returned = await tool(fixture.name, fixture.arguments, {}, env);
      assert.equal(returned.isError, false, fixture.name);
      assert.equal(returned.structuredContent.success, true, fixture.name);
      assert.deepEqual(JSON.parse(returned.content[0].text), returned.structuredContent);
      assert.equal(returned.structuredContent.retrieved_at, null);
      assert.equal(returned.structuredContent.source, 'curated_reference');
    }
    const about = (await tool('about', {}, {}, env)).structuredContent.data;
    assert.match(about.scope, /Independent public/);
    assert.match(about.scope, /No account connection/);
    assert.equal(about.tools, 20);
    assert.equal(about.version, '0.2.0');
    assert.equal(about.source_package_version, '0.6.0');
    assert.equal(about.license, 'AGPL-3.0-only');
  } finally {globalThis.fetch = previousFetch;}
});

test('Identity headers confer no capabilities and cannot enable private or write tools', async () => {
  const normal = await tool('about');
  const withHeaders = await tool('about', {}, {'oai-authenticated-user-id': 'untrusted-value', authorization: 'Bearer untrusted-value'});
  assert.deepEqual(withHeaders, normal);
  for (const name of ['make_payment', 'retrieve_passport', 'execute/code', 'get_private_account', '../../sites-mcp-dubai/worker/index.js']) {
    const response = await result('tools/call', {name, arguments: {}});
    assert.equal(response.error.code, -32602);
  }
  assert.equal((await worker.fetch(new Request(origin + '/api/tool', {method: 'POST', body: '{}'}))).status, 405);
  assert.equal((await worker.fetch(new Request(origin + '/api/tool'))).status, 404);
  assert.equal((await worker.fetch(new Request(origin + '/.well-known/oauth-protected-resource'))).status, 404);
});

test('Input contracts reject private fields, arbitrary URLs, invalid types, unknown IDs and out-of-range values', async () => {
  const cases = [
    ['about', {passport: 'private'}], ['search_dubai_knowledge', {query: 'rent', url: 'https://private.example'}],
    ['search_dubai_knowledge', {query: ''}], ['search_dubai_knowledge', {query: 'x'.repeat(241)}],
    ['compare_free_zones', {budget_aed: -1}], ['compare_free_zones', {limit: 51}],
    ['compare_free_zones', {visa_count: 1.2}], ['bank_recommendation', {tier: 'unknown'}],
    ['rent_estimate', {bedrooms: '99BR'}], ['grocery_estimate', {household_size: 'unknown'}],
    ['bank_details', {bank_id: 'not-a-bank'}], ['visa_details', {visa_id: 'not-a-visa'}],
    ['free_zone_details', {free_zone_id: 'not-a-zone'}], ['about', null], ['about', []],
  ];
  for (const [name, args] of cases) {
    const returned = await tool(name, args);
    assert.equal(returned.isError, true, name + JSON.stringify(args));
    assert.equal(returned.structuredContent.success, false);
    assert.equal(returned.structuredContent.data, null);
    assert.equal(typeof returned.structuredContent.error, 'string');
  }
});

test('Dates, currencies, original price notes and materially different cost types stay intact', async () => {
  const comparisons = (await tool('compare_free_zones', {limit: 50})).structuredContent;
  assert.match(comparisons.cost_note.summary, /not current quotes/);
  assert.match(comparisons.cost_note.summary, /vary substantially/);
  assert.equal(comparisons.knowledge.full_review_date, '2026-12-29');
  assert.equal(comparisons.knowledge.knowledge_date, '2026-12-29');
  const innovation = comparisons.data.free_zones.find(z => z.id === 'difc_innovation');
  assert.equal(innovation.license_scope.initial_usd, 1500);
  assert.equal(innovation.license_scope.renewal_usd, 12000);
  assert.match(innovation.license_scope.subsidy_notes, /first 2 years/);
  const banks = (await tool('list_banks')).structuredContent;
  assert.match(banks.cost_note.summary, /requirements, not expenses or average costs/);
  const wio = banks.data.banks.find(b => b.id === 'wio');
  assert.equal(wio.min_balance_aed, 0);
  assert.equal(wio.monthly_fee_aed, 99);
  assert.match(wio.monthly_fee_scope, /Essential plan/);
  const living = (await tool('cost_of_living_overview')).structuredContent;
  assert.match(living.cost_note.summary, /mix of averages, indicative ranges, sample budgets and recorded tariffs/);
  assert.match(living.cost_note.details.join(' '), /exclude school fees, healthcare and discretionary spending/);
  const rent = (await tool('rent_estimate')).structuredContent;
  assert.equal(rent.data.unit, 'annual_aed');
  assert.ok(rent.knowledge.verify_at);
});

test('Notifications and valid client responses receive empty 202; no sessions or data are stored', async () => {
  for (const body of [{jsonrpc: '2.0', method: 'notifications/initialized'}, {jsonrpc: '2.0', method: 'notifications/cancelled', params: {requestId: 7}}, {jsonrpc: '2.0', id: 7, result: {}}, {jsonrpc: '2.0', id: 7, error: {code: -32601, message: 'Unknown request'}}]) {
    const response = await worker.fetch(new Request(origin + '/mcp', {method: 'POST', headers, body: JSON.stringify(body)}));
    assert.equal(response.status, 202);
    assert.equal(await response.text(), '');
    assert.equal(response.headers.get('mcp-session-id'), null);
  }
});

test('Origin, content type, acceptable response format, protocol headers and optional SSE behave explicitly', async () => {
  assert.equal((await rpc('ping', {}, {origin: 'https://untrusted.example'})).status, 403);
  for (const allowed of [origin, 'https://chatgpt.com', 'https://chat.openai.com', 'https://platform.openai.com']) assert.equal((await rpc('ping', {}, {origin: allowed})).status, 200);
  assert.equal((await rpc('ping', {}, {'mcp-protocol-version': 'invalid'})).status, 400);
  const absentVersion = new Headers(headers); absentVersion.delete('mcp-protocol-version');
  assert.equal((await worker.fetch(new Request(origin + '/mcp', {method: 'POST', headers: absentVersion, body: JSON.stringify({jsonrpc: '2.0', id: 1, method: 'ping'})}))).status, 200);
  assert.equal((await rpc('ping', {}, {'content-type': 'text/plain'})).status, 415);
  assert.equal((await rpc('ping', {}, {accept: 'text/event-stream'})).status, 406);
  assert.equal((await rpc('ping', {}, {accept: 'application/json;q=0, text/event-stream'})).status, 406);
  for (const method of ['GET', 'DELETE', 'PUT']) {
    const response = await worker.fetch(new Request(origin + '/mcp', {method}));
    assert.equal(response.status, 405);
    assert.equal(response.headers.get('allow'), 'POST');
  }
});

test('Malformed JSON-RPC and unsupported requests return controlled protocol errors', async () => {
  for (const body of ['bad', '[]', 'null', '{"jsonrpc":"2.0","method":1}', '{"jsonrpc":"2.0","id":null,"method":"ping"}', '{"jsonrpc":"2.0","id":1,"method":"ping","params":[]}', '{"jsonrpc":"2.0","id":1}', '{"jsonrpc":"2.0","id":1,"result":{},"error":{"code":1,"message":"x"}}']) {
    const response = await worker.fetch(new Request(origin + '/mcp', {method: 'POST', headers, body}));
    assert.equal(response.status, 400, body);
    assert.ok([-32700, -32600].includes((await response.json()).error.code));
  }
  assert.equal((await result('execute/code')).error.code, -32601);
  assert.equal((await result('tools/call', {})).error.code, -32602);
  assert.equal((await result('resources/read', {uri: 'file:///private'})).error.code, -32002);
});

test('Request byte limits work with declared, streamed and multibyte payloads', async () => {
  const tooBig = JSON.stringify({jsonrpc: '2.0', id: 1, method: 'ping', params: {text: 'x'.repeat(REQUEST_LIMIT_BYTES)}});
  assert.equal((await worker.fetch(new Request(origin + '/mcp', {method: 'POST', headers, body: tooBig}))).status, 413);
  const multibyte = JSON.stringify({jsonrpc: '2.0', id: 1, method: 'ping', params: {text: '界'.repeat(12000)}});
  assert.ok(multibyte.length < REQUEST_LIMIT_BYTES);
  assert.equal((await worker.fetch(new Request(origin + '/mcp', {method: 'POST', headers, body: multibyte}))).status, 413);
  assert.equal((await rpc('ping', {}, {'content-length': String(REQUEST_LIMIT_BYTES + 1)})).status, 413);
  const stream = new ReadableStream({start(controller) {controller.enqueue(new Uint8Array(REQUEST_LIMIT_BYTES)); controller.enqueue(new Uint8Array(1)); controller.close();}});
  assert.equal((await worker.fetch(new Request(origin + '/mcp', {method: 'POST', headers, body: stream, duplex: 'half'}))).status, 413);
});

test('Explorer is the self-contained audited UI with correct public legal pages and no external network allowance', async () => {
  const resource = (await result('resources/read', {uri: 'ui://mcp-dubai/explorer'})).result.contents[0];
  assert.equal(resource.mimeType, 'text/html;profile=mcp-app');
  assert.match(resource.text, /MCP Dubai/);
  assert.match(resource.text, /Actual costs can vary substantially/);
  assert.ok(!resource.text.includes('__UI_SCRIPT__'));
  assert.ok(resource.text.includes(`href="${origin}/privacy"`));
  assert.ok(resource.text.includes(`href="${origin}/support"`));
  assert.ok(resource.text.includes(`href="${origin}/terms"`));
  assert.ok(resource.text.includes(`href="${origin}/favicon.svg"`));
  assert.deepEqual(resource._meta.ui.csp.connectDomains, []);
  assert.deepEqual(resource._meta.ui.csp.resourceDomains, []);
  assert.ok((await result('resources/list')).result.resources.some(r => r.uri === resource.uri));
  assert.deepEqual((await result('resources/templates/list')).result.resourceTemplates, []);
});

test('MCP clients and the explorer use the same app icon', async () => {
  const svg = await readFile('../brand/icon.svg', 'utf8');
  const icons = (await initialize(PROTOCOL_VERSIONS[0])).result.serverInfo.icons;
  assert.deepEqual(icons, [{src: origin + '/logo.svg', mimeType: 'image/svg+xml', sizes: ['any']}]);
  const resource = (await result('resources/list')).result.resources[0];
  assert.deepEqual(resource.icons, icons);
  const explorer = (await result('resources/read', {uri: resource.uri})).result.contents[0];
  assert.ok(explorer.text.includes(svg));
  for (const path of ['/favicon.svg', '/logo.svg']) {
    const icon = await worker.fetch(new Request(origin + path));
    assert.equal(icon.headers.get('content-type'), 'image/svg+xml');
    assert.equal(await icon.text(), svg);
  }
});

test('Public help, privacy, health and optional domain proof describe the independent endpoint', async () => {
  for (const pathname of ['/', '/help', '/privacy', '/terms', '/support', '/explorer']) {
    const response = await worker.fetch(new Request(origin + pathname));
    assert.equal(response.status, 200);
    const page = await response.text();
    assert.match(page, /MCP Dubai/);
    assert.match(page, /rel="icon" href="[^"]*\/favicon\.svg"/);
  }
  const terms = await (await worker.fetch(new Request(origin + '/terms'))).text();
  assert.match(terms, /GNU Affero General Public License version 3 only/);
  assert.doesNotMatch(terms, /MIT License/);
  const privacy = await (await worker.fetch(new Request(origin + '/privacy'))).text();
  assert.match(privacy, /requires no account connection/);
  assert.match(privacy, /Cloudflare/);
  const health = await (await worker.fetch(new Request(origin + '/health'))).json();
  assert.equal(health.tools, 20);
  assert.equal(health.authentication, 'none');
  const challengeUrl = origin + '/.well-known/openai-apps-challenge';
  assert.equal((await worker.fetch(new Request(challengeUrl))).status, 404);
  const proof = await worker.fetch(new Request(challengeUrl), {OPENAI_APPS_CHALLENGE: 'public-domain-proof'});
  assert.equal(proof.headers.get('content-type'), 'text/plain; charset=utf-8');
  assert.equal(await proof.text(), 'public-domain-proof');
  const head = await worker.fetch(new Request(challengeUrl, {method: 'HEAD'}), {OPENAI_APPS_CHALLENGE: 'public-domain-proof'});
  assert.equal(await head.text(), '');
});

test('Build provenance pins the same reviewed source revision and bundles without runtime imports', async () => {
  const provenance = JSON.parse(await readFile('dist/provenance.json', 'utf8'));
  assert.equal(provenance.sourceCommit, '7e56bfecf65358b7ceefd6f32b55952d2d29429d');
  for (const [input, hash] of Object.entries(provenance.inputs)) {
    const data = await readFile(input);
    assert.equal(createHash('sha256').update(data).digest('hex'), hash);
  }
  assert.equal(provenance.output, createHash('sha256').update(source).digest('hex'));
  assert.ok(!/^import\s/m.test(source));
  const config = JSON.parse(await readFile('wrangler.jsonc', 'utf8'));
  assert.equal(config.name, 'mcp-dubai-public');
  assert.equal(config.compatibility_date, '2026-10-02');
  for (const key of ['account_id', 'kv_namespaces', 'd1_databases', 'r2_buckets', 'services', 'vars', 'secrets']) assert.equal(Object.hasOwn(config, key), false);
});
