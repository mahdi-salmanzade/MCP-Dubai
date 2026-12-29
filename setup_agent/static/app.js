'use strict';

const $ = (selector, el = document) => el.querySelector(selector);
const report = $('#workspace');
const modal = $('dialog');
const modalBody = $('#dialogBody');
const icons = (name) =>
  `<svg aria-hidden="true" class="ico ${name === 'loader-circle' ? 'spin' : ''}"><use href="/icons.svg#${name}"/></svg>`;
const escapeHTML = (value) =>
  String(value ?? '').replace(
    /[&<>"']/g,
    (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch],
  );
const money = (n) => 'AED ' + Number(n).toLocaleString('en-US');
const external = (url, label) =>
  `<a class="external" href="${escapeHTML(url)}" target="_blank" rel="noopener noreferrer">${escapeHTML(label)} ${icons('arrow-up-right')}</a>`;
const industries = {
  saas: 'Software as a service',
  tech: 'Technology',
  ai: 'Artificial intelligence',
  ecommerce: 'E-commerce',
  consulting: 'Consulting',
  trading: 'Trading',
  import_export: 'Import and export',
  retail: 'Retail',
  media: 'Media',
  education: 'Education',
  real_estate: 'Real estate',
  fb: 'Food and beverage',
  manufacturing: 'Manufacturing',
  logistics: 'Logistics',
  healthcare: 'Healthcare',
  fintech: 'Fintech',
  crypto: 'Virtual assets',
  blockchain: 'Blockchain',
  general: 'Other business',
};
const samples = [
  'I want to start a SaaS company with a licence budget of AED 25,000 and 2 visas.',
  'I’m starting an online store with a first-year budget of AED 40,000 and 3 visas.',
  'I want to open a consultancy in Dubai with AED 30,000 for the licence and 1 visa.',
];
const providers = {
  codex: 'Codex',
  ollama: 'Ollama',
  lmstudio: 'LM Studio',
  custom: 'Local model',
};
const ports = { ollama: 11434, lmstudio: 1234, custom: 8080 };
const historyKey = 'setupAgentBriefs_v1';
let active = null;
let beforeChange = null;
let connection = null;
let saved = [];
let lastToast,
  runId = 0;
try {
  saved = JSON.parse(sessionStorage.getItem(historyKey) || '[]');
} catch {
  /* Storage is optional. */
}
const onDevice = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
const config = onDevice
  ? fetch('/health', { signal: AbortSignal.timeout(4000) })
      .then((r) => r.json())
      .catch(() => ({ local: false }))
  : Promise.resolve({ local: false });
// Wake the hosted planner in parallel without delaying the connection instructions.
if (!onDevice) fetch('/health', { priority: 'low' }).catch(() => {});
const mcpURL = `${location.origin}/mcp`;

async function post(path, body, options = {}) {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Setup-Client': 'web', ...options },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(100000),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || 'The planner is unavailable. Please try again.');
  return data;
}
function dismiss() {
  ++runId;
  modal.close();
}
function showDialog(title, content) {
  ++runId;
  $('#dialogTitle').textContent = title;
  modalBody.innerHTML = content;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
function toast(message) {
  clearTimeout(lastToast);
  $('#toast').textContent = message;
  $('#toast').hidden = false;
  lastToast = setTimeout(() => ($('#toast').hidden = true), 4500);
}
function message(error) {
  return error instanceof TypeError
    ? 'Connection failed. Check your network and retry.'
    : error.name === 'TimeoutError'
      ? 'The request timed out. Please try again.'
      : error.message;
}
async function busy(button, label, work) {
  if (button.disabled) return;
  const original = button.innerHTML;
  const status = modal.open ? $('#dialogProgress') : $('#progress');
  const notice = modal.open ? $('.error', modal) : button.closest('form')?.querySelector('.error');
  if (notice) notice.textContent = '';
  const iconOnly = button.hasAttribute('aria-label');
  const form = button.closest('form');
  const id = runId;
  status.textContent = label;
  if (form) form.setAttribute('aria-busy', 'true');
  button.disabled = true;
  button.innerHTML = icons('loader-circle') + (iconOnly ? '' : label);
  try {
    await work();
  } catch (error) {
    if (!button.isConnected || id !== runId) return;
    if (notice) notice.textContent = message(error);
    else toast(message(error));
  } finally {
    if (form) form.removeAttribute('aria-busy');
    if (status.textContent === label) status.textContent = '';
    button.disabled = false;
    button.innerHTML = original;
  }
}
function writeHistory() {
  try {
    sessionStorage.setItem(historyKey, JSON.stringify(saved));
  } catch {
    /* Memory only. */
  }
}
function remember(brief) {
  saved = [brief, ...saved.filter((b) => JSON.stringify(b) !== JSON.stringify(brief))].slice(0, 8);
  writeHistory();
}
function home() {
  ++runId;
  const hadPlan = !!active;
  active = beforeChange = null;
  modal.close();
  $('#start').hidden = false;
  report.hidden = true;
  report.replaceChildren();
  if (hadPlan) $('#idea').value = '';
  $('#ideaError').textContent = '';
  window.scrollTo(0, 0);
  $('#idea').focus({ preventScroll: true });
}
function review(fields = {}, note = '') {
  const changes = active ? describeChanges(active.brief, fields) : [];
  const revision = changes.length ? changes.join(' · ') + '. All other details stay the same.' : '';
  const opt = (value, label, selected) =>
    `<option value="${value}" ${selected === value ? 'selected' : ''}>${label}</option>`;
  showDialog(
    'Your setup details',
    `
    <p class="lead">${escapeHTML(revision || note || 'Check the details before comparing options. Leave out names and private information.')}</p>
    <form id="details" class="fields">
      <label class="full">Business activity
        <input name="activity" required maxlength="140" dir="auto" value="${escapeHTML(fields.activity)}" placeholder="e.g. Software development">
      </label>
      <label class="full">Industry
        <select name="industry" required><option value="">Choose an industry</option>
          ${Object.entries(industries)
            .map(([key, name]) => opt(key, name, fields.industry))
            .join('')}
        </select>
      </label>
      <label>Budget (AED)<input name="budget_aed" inputmode="numeric" required value="${escapeHTML(fields.budget_aed || '')}" placeholder="25,000" maxlength="13"></label>
      <label>Number of visas<input name="visa_count" type="number" min="0" max="100" required inputmode="numeric" value="${escapeHTML(fields.visa_count ?? '')}" placeholder="0–100"></label>
      <fieldset class="full">
        <legend>What does your budget cover?</legend>
        <div class="choice">
          <label><input type="radio" name="budget_scope" value="licence" required ${fields.budget_scope === 'licence' ? 'checked' : ''}><span>Licence only</span></label>
          <label><input type="radio" name="budget_scope" value="first_year" required ${fields.budget_scope === 'first_year' ? 'checked' : ''}><span>Full first year</span></label>
        </div>
      </fieldset>
      <div class="checks full">
        <label><input type="checkbox" name="needs_local_trade" ${fields.needs_local_trade ? 'checked' : ''}>I need to operate on the Dubai mainland</label>
        <label><input type="checkbox" name="needs_physical_office" ${fields.needs_physical_office ? 'checked' : ''}>I need a physical workspace</label>
      </div>
      <p class="error full" role="alert"></p>
      <div class="actions full"><button type="button" class="quiet" data-action="close">Cancel</button><button class="primary">Generate plan ${icons('arrow-right')}</button></div>
    </form>`,
  );
  const form = $('#details');
  if (revision) {
    for (const field of form.elements) {
      if (field.name && active.brief[field.name] !== fields[field.name])
        (field.closest('fieldset') || field.closest('label'))?.classList.add('revised');
    }
  }
  form.elements.industry.onchange = () => {
    const activity = form.elements.activity;
    if (!activity.value || Object.values(industries).includes(activity.value))
      activity.value = industries[form.elements.industry.value] || '';
  };
  const budget = form.elements.budget_aed;
  budget.oninput = () => budget.setCustomValidity('');
  form.onsubmit = (event) => {
    event.preventDefault();
    const raw = budget.value.trim();
    const amount = Number(raw.replace(/,/g, ''));
    if (!/^(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(raw) || amount < 1 || amount > 1000000000) {
      budget.setCustomValidity('Enter a whole AED amount from 1 to 1,000,000,000.');
      budget.reportValidity();
      return;
    }
    const b = Object.fromEntries(new FormData(form));
    b.budget_aed = amount;
    b.visa_count = Number(b.visa_count);
    b.needs_local_trade = !!b.needs_local_trade;
    b.needs_physical_office = !!b.needs_physical_office;
    b.activity = b.activity.trim();
    const submit = $('.primary', form);
    busy(submit, 'Comparing', async () => {
      try {
        for (const field of form.elements) if (field.tagName !== 'BUTTON') field.disabled = true;
        await generate(b, active);
      } finally {
        for (const field of form.elements) field.disabled = false;
      }
    });
  };
}
function readIdea(button, text, previous) {
  if (button.disabled) return;
  if (!text.trim()) return review(previous);
  const id = ++runId;
  busy(
    button,
    connection ? 'Reading with ' + providers[connection.provider] : 'Reading brief',
    async () => {
      const parsed = await post('/api/interpret', { text, connection });
      if (id !== runId) return;
      const merged = { ...previous, ...parsed };
      const tip =
        Object.keys(parsed).length === 0
          ? 'I couldn’t identify a setup requirement. Enter the details below or try a different description.'
          : merged.budget_aed && !merged.budget_scope
            ? 'Does your budget cover the licence alone or the full first year? Confirm the details below.'
            : 'Check your budget and visas. If you’ll operate on the mainland, we’ll include permit checks.';
      review(merged, tip);
    },
  );
}
async function generate(brief, prior = null) {
  const id = runId;
  const plan = await post('/api/plan', brief);
  if (id !== runId) return;
  dismiss();
  beforeChange = prior;
  active = plan;
  remember(plan.brief);
  $('#start').hidden = true;
  report.hidden = false;
  renderPlan(plan);
  window.scrollTo(0, 0);
  $('#reportTitle').focus({ preventScroll: true });
}
function matchRow(m) {
  return `<details class="match">
    <summary><span>${escapeHTML(m.name)}<small>${escapeHTML(m.location)}</small></span>
      <span>${money(m.price)}<small>${escapeHTML(m.price_date)}</small></span>
      <span>Up to ${m.visas}<small>visas</small></span>${icons('chevron-down')}</summary>
    <div class="more"><p class="mobileLocation">${icons('map-pin')} ${escapeHTML(m.location)}</p><p>${escapeHTML(m.why)}</p><p>${escapeHTML(m.notes)}</p>
      ${external(m.url, 'Check with the authority')}</div>
    </details>`;
}
function describeChanges(a, b) {
  const edits = [];
  if (a.visa_count !== b.visa_count) edits.push('Visas ' + a.visa_count + ' → ' + b.visa_count);
  if (a.budget_aed !== b.budget_aed) edits.push(money(a.budget_aed) + ' → ' + money(b.budget_aed));
  if (a.budget_scope !== b.budget_scope)
    edits.push(b.budget_scope === 'licence' ? 'Licence only' : 'Full first year');
  if (a.needs_local_trade !== b.needs_local_trade)
    edits.push(b.needs_local_trade ? 'Mainland operations added' : 'Mainland operations removed');
  if (a.needs_physical_office !== b.needs_physical_office)
    edits.push(b.needs_physical_office ? 'Workspace required' : 'Workspace optional');
  if (a.industry !== b.industry || a.activity !== b.activity) edits.push('Activity updated');
  return edits;
}
function changeNote(plan) {
  if (!beforeChange) return '';
  const edits = describeChanges(beforeChange.brief, plan.brief);
  if (!edits.length) return '';
  edits.push('Options ' + beforeChange.matches.length + ' → ' + plan.matches.length);
  return `<div class="change between"><span>${edits.join(' · ')}</span><button class="quiet" data-action="undo">${icons('rotate-ccw')} Undo</button></div>`;
}
function renderPlan(p) {
  const b = p.brief,
    n = p.matches.length;
  const nextVisas = b.visa_count < 7 ? 7 : b.visa_count - 1;
  const routeNote =
    b.needs_local_trade || p.route === 'offshore'
      ? p.cautions.find((s) => s.includes('mainland') || s.includes('offshore'))
      : '';
  const route = `<h2>${escapeHTML(p.route_label)}</h2>
     <p>${icons('clock-3')} Indicative setup time · ${escapeHTML(p.timeline)}</p>
     ${routeNote ? `<p>${escapeHTML(routeNote)}</p>` : ''}`;
  const comparison = n
    ? `<div class="sectiontitle"><h2>Free zone comparison</h2><span class="badge">${n} ${n === 1 ? 'lead' : 'leads'}</span></div>
    <p>${escapeHTML(p.summary)}</p>
    <div class="tableHead"><span>Free zone</span><span>Subtotal</span><span>Visa limit</span><span></span></div>
    ${p.matches.map(matchRow).join('')}
    <p class="notice">${icons('info')} <span>Package subtotals exclude some fees. Verify eligibility, prices and visa limits with each authority.</span></p>`
    : `<div class="empty"><h2>No confirmed match</h2>
    <p>${escapeHTML(p.diagnosis || p.summary)}</p>
    <button class="outline" data-action="edit">${icons('sliders-horizontal')} Change requirements</button></div>`;
  report.innerHTML = `
    <div class="between reportbar"><button class="quiet" data-action="new">${icons('arrow-left')} New plan</button>
      <div class="row"><button class="outline" data-action="edit">${icons('pencil')} Edit details</button><button class="primary" data-action="export">${icons('download')} Download brief</button></div>
    </div>
    <div class="reporttitle"><h1 id="reportTitle" tabindex="-1" dir="auto">${escapeHTML(b.activity)}</h1>
      <p class="byline">${industries[b.industry] === b.activity ? '' : escapeHTML(industries[b.industry]) + ' · '}${money(b.budget_aed)} ${b.budget_scope === 'licence' ? 'licence budget' : 'first-year budget'} · ${b.visa_count} visa${b.visa_count === 1 ? '' : 's'}${b.needs_local_trade ? ' · Mainland operations' : ''}${b.needs_physical_office ? ' · Physical workspace' : ''}</p>
    </div>
    ${changeNote(p)}
    <div class="evidence">
      <button class="outline" id="scenario">${icons('users')} Try ${nextVisas} visas</button>
      <details class="detail activity"><summary>${icons('waypoints')} Agent activity · ${p.trace.length} calls ${icons('chevron-down')}</summary>
        <ol class="expand log">${p.trace.map((t) => `<li><code>${escapeHTML(t.tool)}</code><p>${escapeHTML(t.detail)}</p></li>`).join('')}</ol>
      </details>
    </div>
    <div class="planGrid">
      <div class="column">
        <article class="paper comparison">${comparison}</article>
        <form id="update" class="paper update">
          <label for="change">What would you like to change?</label>
          <div class="row"><input id="change" placeholder="What if I need ${nextVisas} visas?" required maxlength="1600"><button class="primary" aria-label="Update plan">${icons('arrow-right')}</button></div>
          <p class="error" role="alert"></p>
        </form>
        <details class="paper detail"><summary>${icons('book-open')} Sources and limits ${icons('chevron-down')}</summary>
          <div class="expand">${p.cautions.map((s) => `<p>${escapeHTML(s)}</p>`).join('')}
            ${p.sources.map((s) => `<div class="between">${external(s.url, s.label)}<small>${escapeHTML(s.date)}</small></div>`).join('')}</div>
        </details>
      </div>
      <aside class="column">
        ${
          n
            ? `<div class="paper advice" aria-label="Route to investigate">${route}</div>`
            : `<details class="paper detail"><summary>General route guidance ${icons('chevron-down')}</summary>
          <div class="expand advice-note"><p>This route is a starting point. The available records do not confirm a match.</p>${route}</div></details>`
        }
        <article class="paper steps">
          <h2>Next steps</h2><ol>${p.checklist.map((s) => `<li>${escapeHTML(s)}</li>`).join('')}</ol>
          <button class="primary" data-action="quote">${icons('file-text')} Review quote request</button>
          <p class="center">English and Arabic · No email sent</p>
        </article>
      </aside>
    </div>`;
  $('#scenario').onclick = () => review({ ...b, visa_count: nextVisas });
  $('#update').onsubmit = (e) => {
    e.preventDefault();
    readIdea($('#update button'), $('#change').value, b);
  };
}

function briefText(p) {
  const b = p.brief;
  return [
    'DUBAI SETUP AGENT',
    b.activity,
    industries[b.industry],
    money(b.budget_aed) + (b.budget_scope === 'licence' ? ' licence only' : ' first-year budget'),
    'Visas requested — ' + b.visa_count,
    'Mainland operations — ' + (b.needs_local_trade ? 'Yes' : 'No'),
    'Physical workspace — ' + (b.needs_physical_office ? 'Yes' : 'No'),
    '\nROUTE TO CHECK',
    p.route_label + ' · ' + p.timeline + ' (indicative)',
    p.summary,
    p.diagnosis,
    '\nPACKAGE SUBTOTALS',
    ...p.matches.map(
      (m) =>
        `${m.name} · ${money(m.price)} (${m.price_date}) · Up to ${m.visas} recorded visas\n${m.why} ${m.notes}\n${m.url}\n`,
    ),
    '\nLIMITS',
    ...p.cautions,
    '\nNEXT STEPS',
    ...p.checklist.map((s, i) => `${i + 1}. ${s}`),
    '\nSOURCES',
    ...p.sources.map((s) => `${s.label} (${s.date}) — ${s.url}`),
    '\nAGENT ACTIVITY',
    ...p.trace.map((t) => `${t.tool} — ${t.detail}`),
    '\nUNSENT DRAFTS FOR REVIEW',
    p.quote_en,
    '',
    p.quote_ar,
    '\nIndependent research using MCP-Dubai. Verify all terms with the authority.',
  ]
    .filter((x) => x != null)
    .join('\n');
}
function printBrief() {
  const p = active,
    b = p.brief;
  const area = document.createElement('section');
  area.id = 'printBrief';
  const list = (items) => items.map((s) => `<li>${escapeHTML(s)}</li>`).join('');
  area.innerHTML = `<section>
    <p class="printMeta">Dubai Setup Agent · ${new Date().toLocaleDateString('en-GB', { timeZone: 'Asia/Dubai' })}</p>
    <h1>${escapeHTML(b.activity)}</h1>
    <p>${industries[b.industry] === b.activity ? '' : escapeHTML(industries[b.industry]) + ' · '}${money(b.budget_aed)} ${b.budget_scope === 'licence' ? 'licence only' : 'full first year'} · ${b.visa_count} visa${b.visa_count === 1 ? '' : 's'}</p>
    <p>Mainland operations — ${b.needs_local_trade ? 'Yes' : 'No'} · Physical workspace — ${b.needs_physical_office ? 'Yes' : 'No'}</p>
    <h2>${escapeHTML(p.route_label)}</h2>
    <p>${escapeHTML(p.summary)} Indicative timeframe · ${escapeHTML(p.timeline)}</p>
    ${
      p.matches.length
        ? `<table><thead><tr><th>Free zone</th><th>Subtotal</th><th>Price date</th><th>Visa limit</th></tr></thead>
    <tbody>${p.matches
      .map(
        (m) => `<tr><td>${escapeHTML(m.name)}</td><td>${money(m.price)}</td>
      <td>${escapeHTML(m.price_date)}</td><td>${m.visas}</td></tr>`,
      )
      .join('')}</tbody></table>`
        : `<p>${escapeHTML(p.diagnosis)}</p>`
    }
    <h2>Next steps</h2><ol>${list(p.checklist)}</ol><h2>Before you commit</h2><ul>${list(p.cautions)}</ul>
    <h2>Sources</h2>${p.sources.map((s) => `<p>${external(s.url, s.label)} · ${escapeHTML(s.date)}</p>`).join('')}
    <small>Independent research using MCP-Dubai. Confirm current costs and eligibility with each authority.</small>
    </section><section><p class="printMeta">Dubai Setup Agent · Unsent drafts for review</p>
    <h2>Quote request</h2><p class="draft">${escapeHTML(p.quote_en)}</p>
    <hr><p class="draft" lang="ar" dir="rtl">${escapeHTML(p.quote_ar)}</p></section>`;
  document.body.append(area);
  modal.close();
  const done = () => area.remove();
  window.addEventListener('afterprint', done, { once: true });
  window.print();
  done();
}
function download(filename, text) {
  const url = URL.createObjectURL(new Blob(['\uFEFF', text], { type: 'text/plain;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
function quote(language = 'en') {
  const switching = modal.open && $('#letter');
  const arabic = language === 'ar';
  showDialog(
    'Quote request',
    `
    <p class="lead">Review this draft before sharing it. Your business activity stays in the language you entered. Nothing is sent by the agent.</p>
    <div class="tabs"><button aria-pressed="${!arabic}" data-action="quote">English</button><button aria-pressed="${arabic}" data-action="arabic" lang="ar">العربية</button></div>
    <div class="letter" role="region" tabindex="0" aria-label="Quote request draft" dir="${arabic ? 'rtl' : 'ltr'}" lang="${language}" id="letter">${escapeHTML(active['quote_' + language])}</div>
    <div class="actions"><button class="outline" data-copy="letter">${icons('copy')} Copy draft</button>
    <button class="primary" data-action="save-letter">${icons('download')} Save draft</button></div>`,
  );
  if (switching) $('.tabs [aria-pressed="true"]', modal).focus();
}

function snippet(id, value) {
  return `<div class="snippet"><code id="${id}">${escapeHTML(value)}</code><button class="square" aria-label="Copy to clipboard" data-copy="${id}">${icons('copy')}</button></div>`;
}
function connect(tab = 'codex') {
  const switching = modal.open && $('[data-tab]', modal);
  const tabs = [
    ['codex', 'Codex'],
    ['local', 'Local model'],
    ['other', 'Other agents'],
  ];
  const companion = `<h3>Use ${tab === 'codex' ? 'Codex' : 'a local model'} in the planner</h3>
    <p>Only the local app can connect to ${tab === 'codex' ? 'your signed-in Codex CLI' : 'Ollama, LM Studio or an OpenAI-compatible server on your computer'}. You’ll need Python 3.11 or later.</p>
    <a href="/companion.zip" download class="btn">${icons('download')} Download local app</a>
    <p>Unzip the app. Open <code>run.bat</code> on Windows or run <code>bash run.command</code> in the folder on Mac or Linux. The first launch installs packages from PyPI.</p>
    <p>In the local app, choose <strong>Connect agent</strong> and select <strong>${tab === 'codex' ? 'Codex' : 'Local model'}</strong>. ${tab === 'codex' ? 'Codex sends your description to OpenAI and uses your account allowance.' : 'Use a trusted server. Some forward prompts to the cloud.'}</p>`;
  const test = `<div class="row"><button class="outline" data-action="test">${icons('waypoints')} Test MCP endpoint</button><span id="mcpStatus" role="status"></span></div>`;
  const cli = `<h3>Use the planner in Codex</h3>
    <p>With the Codex CLI installed, run this command in a terminal to add the planner’s read-only MCP tools.</p>
    ${snippet('command', 'codex mcp add dubai-setup --url ' + mcpURL)}
    <p>Sign in with <code>codex login</code> if needed. In a new session, ask “Use dubai-setup to plan a SaaS company with AED 25,000 for a licence and two visas.”</p>
    ${test}`;
  const explain = `<p class="lead">The built-in planner works without an account.</p>`;
  const localIntro = `<h3>Use a local model in the planner</h3>
    <p>Load a chat model in Ollama, LM Studio or a trusted OpenAI-compatible server. Check the port, then find your model. Some servers forward prompts to the cloud.</p>`;
  const isLocal = onDevice && localEnabled;
  const direct =
    tab === 'codex'
      ? `<h3>Use Codex in the planner</h3>
    <p>Sign in to the Codex CLI with <code>codex login</code> in a terminal. Codex sends your description to OpenAI and uses your account allowance. You review the details before planning.</p>
    <button class="primary" data-action="discover" data-provider="codex">${icons('plug')} Connect Codex CLI</button>
    <p class="error" role="alert"></p>`
      : `${localIntro}<div class="fields"><label>Provider<select id="provider"><option value="ollama">Ollama</option><option value="lmstudio">LM Studio</option><option value="custom">OpenAI-compatible</option></select></label>
      <label>Port on 127.0.0.1<input id="port" type="number" value="11434" min="1" max="65535"></label></div>
      <button class="outline" data-action="discover">${icons('search')} Find models</button>
      <div id="found"></div><p class="error" role="alert"></p>`;
  const other = `<h3>Use the planner in another agent</h3>
    <p>If your agent supports Streamable HTTP, add this URL in its MCP settings. The tools are read-only and need no API key.</p>
    ${snippet('mcpEndpoint', mcpURL)}
    ${test}
    <p>If your agent uses JSON, adapt this example to its settings.</p>
    ${snippet('mcpConfig', JSON.stringify({ mcpServers: { 'dubai-setup': { type: 'http', url: mcpURL } } }, null, 2))}
    <p>Use <code>read_setup_request</code> to extract details. Confirm them before calling <code>plan_dubai_setup</code>.</p>`;
  let content = isLocal ? direct : companion;
  if (tab === 'other') content = other;
  if (tab === 'codex') content = isLocal ? direct + '<hr>' + cli : cli + '<hr>' + companion;
  showDialog(
    'Bring your own agent',
    `
    ${connection ? `<div class="between active"><span>${icons('circle-check')} Using ${escapeHTML(connection.model)}</span><button class="quiet" data-action="disconnect">Disconnect</button></div>` : explain}
    <div class="tabs" role="group" aria-label="Agent type">${tabs.map(([key, name]) => `<button aria-pressed="${tab === key}" data-tab="${key}">${name}</button>`).join('')}</div>
    <div class="prose">
      ${content}
      <p class="fine">Keep private data out of prompts. Never paste passwords, session tokens or API keys into this app.</p>
    </div>`,
  );
  if (switching) $('[data-tab][aria-pressed="true"]', modal).focus();
  if ($('#provider')) {
    const resetModels = () => {
      $('#found').replaceChildren();
      $('.error', modal).textContent = '';
      $('#port').removeAttribute('aria-invalid');
    };
    $('#provider').onchange = () => {
      $('#port').value = ports[$('#provider').value];
      resetModels();
    };
    $('#port').oninput = resetModels;
  }
}
let localEnabled = false;
config.then((data) => {
  localEnabled = data.local === true;
});
function setAgent(value) {
  connection = value;
  $('.connect').classList.toggle('connected', !!value);
  $('#connectText').textContent = value ? providers[value.provider] : 'Connect agent';
  $('#agentNote').hidden = !value;
  $('#agentNote').textContent = value
    ? 'Your description will be read by ' + value.model + '.'
    : '';
  modal.close();
  toast(value ? 'Connected to ' + value.model : 'Using the built-in agent');
}
function discover(button) {
  const provider = button.dataset.provider || $('#provider').value;
  const port = provider === 'codex' ? null : Number($('#port').value);
  $('.error', modal).textContent = '';
  if (provider !== 'codex' && (!Number.isInteger(port) || port < 1 || port > 65535)) {
    $('.error', modal).textContent = 'Enter a local port between 1 and 65535.';
    $('#port').setAttribute('aria-invalid', 'true');
    $('#port').focus();
    return;
  }
  if ($('#found')) $('#found').replaceChildren();
  const current = () =>
    modal.open &&
    button.isConnected &&
    (provider === 'codex' ||
      ($('#provider').value === provider && Number($('#port').value) === port));
  busy(button, 'Checking', async () => {
    let models;
    try {
      ({ models } = await post('/api/models', { provider, port }));
    } catch (error) {
      if (current()) throw error;
      return;
    }
    if (!current()) return;
    if (!models?.length)
      throw new Error(
        provider === 'codex'
          ? 'Sign in with codex login in your terminal, then reconnect.'
          : 'Load a chat model in your server, then choose Find models again.',
      );
    if (provider === 'codex') return setAgent({ provider, port, model: models[0] });
    $('#found').innerHTML =
      `<label>Model<select id="model">${models.map((m) => `<option>${escapeHTML(m)}</option>`).join('')}</select></label><button class="primary" id="choose">${icons('plug')} Use this model</button>`;
    $('#choose').onclick = () => setAgent({ provider, port, model: $('#model').value });
    if (document.activeElement === document.body) $('#model').focus();
  });
}
async function testMcp() {
  const status = $('#mcpStatus');
  status.textContent = '';
  const call = (id, method, params) =>
    post(
      '/mcp',
      { jsonrpc: '2.0', id, method, params },
      { Accept: 'application/json, text/event-stream' },
    );
  try {
    const info = await call(1, 'initialize', {
      protocolVersion: '2025-11-25',
      capabilities: {},
      clientInfo: { name: 'DubaiSetupCheck', version: '1.0' },
    });
    if (!info.result?.serverInfo) throw new Error();
    await post(
      '/mcp',
      { jsonrpc: '2.0', method: 'notifications/initialized' },
      { Accept: 'application/json, text/event-stream' },
    );
    const list = await call(2, 'tools/list', {});
    if (!Array.isArray(list.result?.tools)) {
      status.textContent = 'The server didn’t return a tool list. Test again in a moment.';
      return;
    }
    const tools = list.result.tools.map((t) => t.name);
    const missing = ['plan_dubai_setup', 'read_setup_request'].filter(
      (name) => !tools.includes(name),
    );
    if (missing.length) {
      status.textContent = `The server is missing ${missing.join(' and ')}. Try again later or use the built-in planner.`;
      return;
    }
    status.textContent = 'Online · Both planning tools available';
  } catch {
    status.textContent = 'Couldn’t reach the MCP server. Check your connection and try again.';
  }
}
function historyDialog(cleared = null) {
  showDialog(
    'My plans',
    `
    <p class="lead">${saved.length ? 'Choose a brief to rerun it against the current data. This tab remembers up to eight briefs.' : 'Your recent briefs appear here after you generate a plan. They stay in this browser tab.'}</p>
    ${saved
      .map((b, i) => {
        const current = active && JSON.stringify(b) === JSON.stringify(active.brief);
        return `<button class="item" data-history="${i}" ${current ? 'aria-current="true"' : ''}><span>${escapeHTML(b.activity)}
          ${current ? '<strong class="current">Current plan</strong>' : ''}
          <small>${money(b.budget_aed)} · ${b.budget_scope === 'licence' ? 'Licence' : 'First year'} · ${b.visa_count} visa${b.visa_count === 1 ? '' : 's'}</small>
          <small>${b.needs_local_trade ? 'Mainland operations' : 'No mainland operations'} · ${b.needs_physical_office ? 'Workspace required' : 'Workspace optional'}</small></span>${icons('arrow-right')}</button>`;
      })
      .join('')}
    ${cleared ? '<div class="between"><span role="status">History cleared</span><button class="outline" id="restoreHistory">Undo</button></div>' : ''}
    <p class="error" role="alert"></p>
    <div class="actions">${saved.length ? `<button class="quiet" data-action="clear">${icons('trash-2')} Clear history</button>` : ''}
    <button class="primary" data-action="new">${icons('plus')} New plan</button></div>`,
  );
  if (cleared) {
    $('#restoreHistory').onclick = () => {
      saved = cleared;
      writeHistory();
      historyDialog();
      $('.item', modal)?.focus();
    };
    $('#restoreHistory').focus();
  }
}
const help = () =>
  showDialog(
    'How it works',
    `<div class="prose">
  <h3>1. Describe your business</h3><p>Start with an example or enter your industry, budget and visa needs in English. The built-in classifier looks for your activity and requirements. You can also enter everything in a form.</p>
  <h3>2. Confirm and compare</h3><p>Check the details. MCP-Dubai looks up setup routes, package subtotals and visa limits. If there’s no match, the agent tests which constraint matters without changing your request.</p>
  <h3>3. Review your next steps</h3><p>Try a change like “What if we need seven visas?” Open each record to verify its source. Review a bilingual quotation request or download the brief. The app cannot file or send anything.</p>
  <button class="outline" data-action="connect">${icons('plug')} Bring your own agent</button>
</div>`,
  );
const sources = () =>
  showDialog(
    'Data and sources',
    `<div class="prose">
  <p>This independent planner runs ${external('https://github.com/mahdi-salmanzade/MCP-Dubai', 'MCP-Dubai')} tools on curated reference records. It has no government affiliation or live fee feed.</p>
  <h3>What the comparison checks</h3><p>Sector tags, published package subtotals, recorded visa limits and workspace options. The lowest known subtotals appear first. They are leads for research. Exact activity codes, eligibility and package availability require verification.</p>
  <h3>What still needs a quote</h3><p>Visa issuance, workspace, registration, renewals and approvals may cost extra. Both budget scopes screen published subtotals. This can exclude options with a lower licence-only fee.</p>
  <p>Check the dates and authority links in your plan. Confirm current terms with ${external('https://www.investindubai.gov.ae/', 'Invest in Dubai')} or the relevant free zone before committing.</p></div>`,
  );
const privacy = () =>
  showDialog(
    'Privacy',
    `<div class="prose">
  <p>Use a business description without names, personal contact details or identification numbers.</p>
  <h3>Your brief</h3><p>The planner processes requests in memory. It has no application database or tracking scripts. This browser tab keeps up to eight recent sets of confirmed details. Clear them under My plans. Hosting providers may process connection metadata.</p>
  <h3>Your agent</h3><p>The built-in model runs on the planner server. The public site can’t access your local models. In the local edition, selected providers receive your description when you ask them to read it. Codex uses your installed CLI and sends the description to OpenAI.</p>
  <p>If you connect an external MCP client, its own privacy settings also apply. Drafts and downloads are yours to share.</p>
</div>`,
  );
const actions = {
  new: home,
  help,
  privacy,
  sources,
  history: () => historyDialog(),
  close: dismiss,
  undo: (button) => rerun(button, 'Reverting', beforeChange.brief),
  print: printBrief,
  clear: () => {
    const previous = saved;
    saved = [];
    writeHistory();
    historyDialog(previous);
  },
  connect: async () => {
    await config;
    connect(connection && connection.provider !== 'codex' ? 'local' : 'codex');
  },
  discover,
  disconnect: () => setAgent(null),
  test: (button) => busy(button, 'Checking', testMcp),
  edit: () => review(active.brief),
  form: () => review(),
  quote: () => quote(),
  arabic: () => quote('ar'),
  'save-letter': () =>
    download('dubai-quote-' + $('#letter').lang + '.txt', $('#letter').textContent),
  export: () =>
    showDialog(
      'Download your brief',
      `
    <p class="lead">Review the setup details, dated subtotals, sources and both draft letters. Your file will be saved on this device.</p>
    <div class="letter preview" role="region" tabindex="0" aria-label="Brief preview">${escapeHTML(briefText(active))}</div>
    <div class="actions"><button class="outline" data-action="save">${icons('download')} Save as text</button><button class="primary" data-action="print">${icons('printer')} Print / Save PDF</button></div>`,
    ),
  save: () => {
    download('dubai-setup-brief.txt', briefText(active));
    modal.close();
  },
};
function rerun(button, label, brief) {
  if (button.disabled) return;
  ++runId;
  return busy(button, label, () => generate(brief));
}
document.addEventListener('click', async (e) => {
  const button = e.target.closest('button');
  if (!button) return;
  const { action, example, history, tab, copy } = button.dataset;
  if (action) return actions[action](button);
  if (example != null) {
    return readIdea($('#build'), samples[example]);
  }
  if (history != null) return rerun(button, 'Reopening', saved[history]);
  if (tab) return connect(tab);
  if (copy) {
    if (button.dataset.copying) return;
    button.dataset.copying = 'true';
    const el = document.getElementById(copy);
    try {
      await navigator.clipboard.writeText(el.textContent);
      const original = button.innerHTML;
      const label = button.getAttribute('aria-label');
      button.innerHTML = icons('check') + (copy === 'letter' ? ' Copied' : '');
      button.setAttribute('aria-label', 'Copied');
      setTimeout(() => {
        delete button.dataset.copying;
        button.innerHTML = original;
        if (label) button.setAttribute('aria-label', label);
        else button.removeAttribute('aria-label');
      }, 1600);
    } catch {
      delete button.dataset.copying;
      const range = document.createRange();
      range.selectNodeContents(el);
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
      const feedback = document.createElement('p');
      feedback.setAttribute('role', 'status');
      feedback.className = 'fine';
      feedback.textContent = 'Text selected. Use the Copy command on your device.';
      button.closest('.snippet, .actions').after(feedback);
      setTimeout(() => feedback.remove(), 6000);
    }
  }
});
$('#home').onclick = (e) => {
  e.preventDefault();
  home();
};
$('#prompt').onsubmit = (e) => {
  e.preventDefault();
  readIdea($('#build'), $('#idea').value);
};
$('#idea').onkeydown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    $('#prompt').requestSubmit();
  }
};
modal.addEventListener('cancel', () => {
  ++runId;
});
modal.addEventListener('click', (e) => {
  if (e.target !== modal) return;
  const r = modal.getBoundingClientRect();
  if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
    dismiss();
});
