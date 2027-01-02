import {execute, TOOLS, PACKS, UI_URI, VERSION} from './tools.js';
import explorer from '../dist/explorer.html';
import appIcon from '../../brand/icon.svg';

// An independent public reference endpoint. It never calls the Sites Worker,
// reads hosting identity headers, accepts credentials, or uses environment bindings.
export {VERSION};
export const REQUEST_LIMIT_BYTES = 32768;
export const PROTOCOL_VERSIONS = ['2025-11-25', '2025-06-18', '2025-03-26'];
const PUBLIC_TOOL_NAMES = new Set([
  'list_banks', 'bank_details', 'bank_recommendation', 'cost_of_living_overview',
  'rent_estimate', 'grocery_estimate', 'school_fee_estimate', 'list_visa_types',
  'visa_details', 'list_free_zones', 'free_zone_details', 'list_offshore',
  'compare_free_zones', 'setup_timeline_estimate', 'common_founder_mistakes',
  'about', 'list_features', 'get_knowledge_status', 'search_dubai_knowledge',
  'open_dubai_explorer',
]);
const jsonHeaders = {'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff'};
const json = (data, status = 200, extraHeaders = {}) => new Response(JSON.stringify(data), {status, headers: {...jsonHeaders, ...extraHeaders}});
const rpc = (id, result) => ({jsonrpc: '2.0', id, result});
const rpcError = (id, code, message) => ({jsonrpc: '2.0', id, error: {code, message}});
const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const hasId = body => Object.hasOwn(body, 'id');
const validId = id => typeof id === 'string' || (typeof id === 'number' && Number.isFinite(id));

export const instructions = 'MCP Dubai is an independent public, read-only, curated reference edition. No account connection is required. Show source links, knowledge_date, full_review_date, and price as_of dates. A targeted refresh is not a full review. Use historical prices as indicative estimates only. State prominently that actual costs can vary substantially and include the returned cost_note. Only explicitly labelled averages are averages; distinguish ranges, sample budgets and recorded tariffs. Minimum bank balances are retained funds, not expenses. Preserve currencies, periods and exclusions. Do not claim visa eligibility, account acceptance, professional advice, live availability, or government endorsement. These tools cannot submit applications, make payments, or retrieve private records. Open open_dubai_explorer when a visual comparison is useful. Source code (AGPL-3.0-only) https://github.com/mahdi-salmanzade/MCP-Dubai/tree/main/public-mcp-dubai';

const nullableString = {type: ['string', 'null']};
const costNoteSchema = {
  type: ['object', 'null'],
  properties: {title: {type: 'string'}, summary: {type: 'string'}, details: {type: 'array', items: {type: 'string'}}},
  required: ['title', 'summary', 'details'], additionalProperties: false,
};
// Every tool returns this public envelope. The domain-specific data is preserved
// without inventing narrower schemas than the audited reference implementation.
const outputSchema = {
  type: 'object',
  properties: {
    success: {type: 'boolean'}, data: {}, error: nullableString,
    knowledge: {type: ['object', 'null']}, source: {const: 'curated_reference'},
    retrieved_at: {type: 'null'}, disclaimer: {type: 'string'}, cost_note: costNoteSchema,
  },
  additionalProperties: false,
  oneOf: [
    {properties: {success: {const: true}, error: {type: 'null'}}, required: ['success', 'data', 'error', 'knowledge', 'source', 'retrieved_at', 'disclaimer', 'cost_note']},
    {properties: {success: {const: false}, data: {type: 'null'}, error: {type: 'string'}}, required: ['success', 'data', 'error']},
  ],
};

export const publicTools = TOOLS.filter(tool => PUBLIC_TOOL_NAMES.has(tool.name)).map(({feature, ...tool}) => ({
  ...tool,
  ...(tool.name === 'about' ? {description: 'Describe the independent public MCP Dubai reference endpoint, its scope and limitations. This release contains 20 public reference tools, not the complete Python package.'} : {}),
  securitySchemes: [{type: 'noauth'}],
  outputSchema,
  _meta: {...tool._meta, securitySchemes: [{type: 'noauth'}]},
}));
if (publicTools.length !== PUBLIC_TOOL_NAMES.size || publicTools.some(tool => !tool.annotations?.readOnlyHint || tool.annotations.destructiveHint || tool.annotations.openWorldHint)) {
  throw new Error('The audited public tool boundary changed. Review the source before building.');
}

function call(name, args) {
  try {
    if (!PUBLIC_TOOL_NAMES.has(name)) throw new Error(`Unknown tool: ${name}`);
    let data = execute(name, args);
    if (name === 'about') data = {...data, data: {...data.data, version: VERSION, license: 'AGPL-3.0-only', scope: 'Independent public business reference endpoint. The Python project has additional live API and business tools not included here. No account connection, private records or live API calls are available.'}};
    return {content: [{type: 'text', text: JSON.stringify(data)}], structuredContent: data, isError: false};
  } catch (error) {
    const data = {success: false, data: null, error: error.message};
    return {content: [{type: 'text', text: JSON.stringify(data)}], structuredContent: data, isError: true};
  }
}

function validOrigin(request) {
  const origin = request.headers.get('origin');
  if (!origin) return true;
  return [new URL(request.url).origin, 'https://chatgpt.com', 'https://chat.openai.com', 'https://platform.openai.com'].includes(origin);
}

async function limitedText(request) {
  const declaredLength = request.headers.get('content-length');
  if (declaredLength !== null && (!/^\d+$/.test(declaredLength) || Number(declaredLength) > REQUEST_LIMIT_BYTES)) return null;
  if (!request.body) return '';
  const reader = request.body.getReader();
  const decoder = new TextDecoder('utf-8', {fatal: true});
  let bytes = 0, text = '';
  try {
    for (;;) {
      const {value, done} = await reader.read();
      if (done) break;
      bytes += value.byteLength;
      if (bytes > REQUEST_LIMIT_BYTES) {await reader.cancel(); return null;}
      text += decoder.decode(value, {stream: true});
    }
    return text + decoder.decode();
  } finally {reader.releaseLock();}
}

async function mcp(request) {
  if (!validOrigin(request)) return json({error: 'Origin not allowed'}, 403);
  const protocol = request.headers.get('mcp-protocol-version') ?? '2025-03-26';
  if (!PROTOCOL_VERSIONS.includes(protocol)) return json({error: 'Unsupported MCP-Protocol-Version'}, 400);
  if (request.method !== 'POST') return new Response(null, {status: 405, headers: {Allow: 'POST', 'cache-control': 'no-store'}});
  if (request.headers.get('content-type')?.split(';')[0].trim().toLowerCase() !== 'application/json') return json({error: 'Content-Type must be application/json'}, 415);
  const accept = request.headers.get('accept');
  if (accept && !accept.split(',').some(type => /^(application\/json|application\/\*|\*\/\*)(?:\s*;.*)?$/i.test(type.trim()) && !/;\s*q=0(?:\.0*)?(?:\s*;|\s*$)/i.test(type))) return json({error: 'Accept must permit application/json'}, 406);
  let body;
  try {
    const text = await limitedText(request);
    if (text === null) return json({error: 'Request too large'}, 413);
    body = JSON.parse(text);
  } catch {return json(rpcError(null, -32700, 'Parse error'), 400);}
  if (!isObject(body) || body.jsonrpc !== '2.0') return json(rpcError(null, -32600, 'Invalid JSON-RPC message'), 400);
  if (Object.hasOwn(body, 'method')) {
    if (typeof body.method !== 'string' || (hasId(body) && !validId(body.id)) || (body.params !== undefined && !isObject(body.params)) || Object.hasOwn(body, 'result') || Object.hasOwn(body, 'error')) return json(rpcError(null, -32600, 'Invalid JSON-RPC request'), 400);
    if (!hasId(body)) return new Response(null, {status: 202, headers: {'cache-control': 'no-store'}});
  } else {
    // No server-to-client requests are emitted in this stateless implementation.
    // Well-formed client responses are accepted and discarded without storage.
    const validResult = Object.hasOwn(body, 'result') && !Object.hasOwn(body, 'error');
    const validError = Object.hasOwn(body, 'error') && !Object.hasOwn(body, 'result') && isObject(body.error) && Number.isInteger(body.error.code) && typeof body.error.message === 'string';
    if (!hasId(body) || !(body.id === null || validId(body.id)) || (!validResult && !validError)) return json(rpcError(null, -32600, 'Invalid JSON-RPC response'), 400);
    return new Response(null, {status: 202, headers: {'cache-control': 'no-store'}});
  }
  const {id, method, params = {}} = body;
  const icons = [{src: new URL('/logo.svg', request.url).href, mimeType: 'image/svg+xml', sizes: ['any']}];
  switch (method) {
    case 'initialize': {
      if (typeof params.protocolVersion !== 'string' || !isObject(params.capabilities) || !isObject(params.clientInfo) || typeof params.clientInfo.name !== 'string' || typeof params.clientInfo.version !== 'string') return json(rpcError(id, -32602, 'initialize requires protocolVersion, capabilities and clientInfo'));
      return json(rpc(id, {
        protocolVersion: PROTOCOL_VERSIONS.includes(params.protocolVersion) ? params.protocolVersion : PROTOCOL_VERSIONS[0],
        capabilities: {tools: {listChanged: false}, resources: {subscribe: false, listChanged: false}},
        serverInfo: {name: 'mcp-dubai-public', version: VERSION, title: 'MCP Dubai', icons}, instructions,
      }));
    }
    case 'ping': return json(rpc(id, {}));
    case 'tools/list': {
      if (params.cursor !== undefined) return json(rpcError(id, -32602, 'Pagination is not required; omit cursor'));
      return json(rpc(id, {tools: publicTools}));
    }
    case 'tools/call': {
      if (typeof params.name !== 'string') return json(rpcError(id, -32602, 'Tool name is required'));
      if (!PUBLIC_TOOL_NAMES.has(params.name)) return json(rpcError(id, -32602, 'Unknown tool'));
      return json(rpc(id, call(params.name, params.arguments === undefined ? {} : params.arguments)));
    }
    case 'resources/list': return json(rpc(id, {resources: [{uri: UI_URI, name: 'MCP Dubai Explorer', title: 'MCP Dubai', icons, mimeType: 'text/html;profile=mcp-app', description: 'Browse public Dubai reference snapshots and compare options.'}]}));
    case 'resources/templates/list': return json(rpc(id, {resourceTemplates: []}));
    case 'resources/read': {
      if (params.uri !== UI_URI) return json(rpcError(id, -32002, 'Resource not found'));
      const resourceHtml = explorerForOrigin(new URL(request.url).origin);
      return json(rpc(id, {contents: [{uri: UI_URI, mimeType: 'text/html;profile=mcp-app', text: resourceHtml, _meta: {ui: {prefersBorder: true, csp: {connectDomains: [], resourceDomains: []}}, 'openai/widgetDescription': 'Dubai business reference explorer with source dates, cost interpretation and comparison tools.', 'openai/widgetPrefersBorder': true}}]}));
    }
    default: return json(rpcError(id, -32601, 'Method not found'));
  }
}

function explorerForOrigin(origin) {
  return ['/support', '/privacy', '/terms', '/favicon.svg', '/logo.svg'].reduce((html, pathname) => html.replaceAll(`href="${pathname}"`, `href="${origin}${pathname}"`), explorer);
}
const page = (title, content) => `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title} · MCP Dubai</title><link rel="icon" href="/favicon.svg"><style>body{font:17px/1.65 system-ui;margin:0;color:#142237;background:#f5f7fb}main{max-width:760px;margin:48px auto;padding:32px;background:white;border-radius:18px}a{color:#0063ce}main>a:first-child{display:inline-flex;align-items:center;gap:10px}h1{font-size:32px}h2{font-size:21px}footer{margin-top:32px}@media(max-width:600px){main{margin:0;border-radius:0;padding:24px}}</style><main><a href="/explorer"><img src="/logo.svg" width="36" height="36" alt="">MCP Dubai explorer</a><h1>${title}</h1><p>Updated December 29, 2026.</p>${content}<footer><a href="/support">Support</a> · <a href="/privacy">Privacy</a> · <a href="/terms">Terms</a> · <a href="https://github.com/mahdi-salmanzade/MCP-Dubai/tree/main/public-mcp-dubai">Source code (AGPL-3.0-only)</a></footer></main></html>`;
const helpContent = `<p>This independent public MCP endpoint exposes 20 read-only tools across five curated Dubai reference domains. It requires no account, password, token or OAuth connection. It serves bundled reference snapshots and does not proxy the Sites endpoint or call live government, banking or visa APIs.</p><p>Connect a Streamable HTTP MCP client to <code>/mcp</code> on this host. Initialize via POST, then discover tools and the explorer resource. This stateless service uses JSON responses; GET and DELETE on /mcp return 405.</p><p><strong>Actual costs can vary substantially.</strong> The data includes averages, historical ranges, sample budgets and recorded tariffs. Preserve the returned cost notes, sources and dates. Verify current quotes and eligibility directly with providers.</p><p>Browse the <a href="/explorer">reference explorer</a> or the existing <a href="https://mcp-dubai.mahdibaddy.chatgpt.site/">MCP Dubai Site</a>.</p>`;
const pages = {
  '/': page('MCP Dubai public reference endpoint', helpContent),
  '/help': page('Connecting and scope', helpContent),
  '/privacy': page('Privacy policy', `<p>MCP Dubai is published by Mindzone Technologies LLC and maintained by Mahdi Salmanzadeh. Contact <a href="mailto:hi@mindzone.tech">hi@mindzone.tech</a> for privacy questions.</p><h2>Public reference inputs</h2><p>This independent endpoint processes the search terms, filters and reference IDs you provide against bundled public datasets. It requires no account connection and does not inspect or save authentication credentials or user identities. Do not send passports, Emirates IDs, bank credentials, private documents or other sensitive personal information.</p><h2>Storage and hosting</h2><p>MCP Dubai implements no application database, analytics, advertising trackers or request-content logging. Form values remain in browser memory while the explorer is open. Tool requests do not send inputs to banks, visa authorities or other external APIs. Source links open third-party websites with their own policies.</p><p>Cloudflare hosts this independent endpoint. Cloudflare's infrastructure logging and retention practices may apply. When used through ChatGPT, OpenAI's policies and your conversation history settings also apply. MCP Dubai does not control those platform records.</p><h2>Your choices</h2><p>Disconnect an MCP client to stop future calls. Manage your ChatGPT account and conversation history with OpenAI. Contact us with a non-sensitive description of any privacy concern.</p>`),
  '/terms': page('Terms of use', `<p>MCP Dubai provides independent general reference information and software. It is not affiliated with or endorsed by the UAE government, free zones, banks or listed providers.</p><p>The data is a dated snapshot. A targeted refresh does not mean every field has been re-verified. Costs, rules, availability and eligibility can change. Check the official source links, obtain a current quote and seek professional advice where appropriate.</p><p>This service does not provide legal, tax, investment or immigration advice, determine final eligibility, guarantee approvals, open accounts, make payments or submit applications. Use only ordinary non-sensitive search terms and filters.</p><p>The software is provided under the <a href="https://github.com/mahdi-salmanzade/MCP-Dubai/blob/main/LICENSE">GNU Affero General Public License version 3 only (AGPL-3.0-only)</a>, as is, without warranty. Availability and data completeness are not guaranteed. Third-party sites have their own terms.</p>`),
  '/support': page('Support', `<p>Publisher: Mindzone Technologies LLC. Maintainer: Mahdi Salmanzadeh.</p><p>Report an incorrect reference, missing source or software issue through <a href="https://github.com/mahdi-salmanzade/MCP-Dubai/issues">GitHub issues</a> or email <a href="mailto:hi@mindzone.tech">hi@mindzone.tech</a>. Include the tool name and a non-sensitive example.</p><p>Version ${VERSION}: 20 public reference tools and an interactive explorer. This independent endpoint requires no account connection. Live APIs and private records are outside its scope.</p><p><a href="/help">Connection help</a></p>`),
};

export default {
  async fetch(request, env = {}) {
    const url = new URL(request.url);
    if (url.pathname === '/mcp') return mcp(request);
    if (!['GET', 'HEAD'].includes(request.method)) return new Response(null, {status: 405, headers: {Allow: 'GET, HEAD'}});
    // A public proof token for domain verification, never an auth credential.
    // No request can choose which environment key to read.
    if (url.pathname === '/.well-known/openai-apps-challenge') {
      const proof = env.OPENAI_APPS_CHALLENGE;
      if (typeof proof !== 'string' || proof.length === 0) return new Response('No challenge configured', {status: 404});
      return new Response(request.method === 'HEAD' ? null : proof, {headers: {'content-type': 'text/plain; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff'}});
    }
    if (url.pathname === '/health') return request.method === 'HEAD' ? new Response(null, {headers: jsonHeaders}) : json({status: 'ok', name: 'mcp-dubai-public', version: VERSION, tools: publicTools.length, domains: Object.keys(PACKS), authentication: 'none', source: 'curated_reference'});
    if (url.pathname === '/favicon.svg' || url.pathname === '/logo.svg') return new Response(request.method === 'HEAD' ? null : appIcon, {headers: {'content-type': 'image/svg+xml', 'cache-control': 'public, max-age=86400', 'x-content-type-options': 'nosniff'}});
    const content = url.pathname === '/explorer' ? explorerForOrigin(url.origin) : pages[url.pathname];
    if (content) return new Response(request.method === 'HEAD' ? null : content, {headers: {'content-type': 'text/html; charset=utf-8', 'x-content-type-options': 'nosniff', 'referrer-policy': 'strict-origin-when-cross-origin'}});
    return new Response('Not found', {status: 404});
  },
};
