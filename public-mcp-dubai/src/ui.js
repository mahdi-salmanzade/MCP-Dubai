import { App } from '@modelcontextprotocol/ext-apps';
import { createPicker } from './picker.js';
import { execute, TOOLS, PACKS, VERSION } from './tools.js';

const $ = (s) => document.querySelector(s);
const labels = {
  free_zones: 'Free zones',
  banking: 'Business banks',
  visas: 'Visa routes',
  cost_of_living: 'Living costs',
  founder_essentials: 'Setup guidance',
};
const names = {
  compare_free_zones: 'Compare free zones',
  list_free_zones: 'All free zones',
  free_zone_details: 'Free-zone details',
  list_offshore: 'Offshore references',
  bank_recommendation: 'Compare business banks',
  list_banks: 'All banks',
  bank_details: 'Bank details',
  list_visa_types: 'Visa categories',
  visa_details: 'Visa details',
  cost_of_living_overview: 'Cost of living overview',
  rent_estimate: 'Rent estimate',
  grocery_estimate: 'Grocery estimate',
  school_fee_estimate: 'School fee estimate',
  setup_timeline_estimate: 'Setup timelines',
  common_founder_mistakes: 'Common setup mistakes',
  search_dubai_knowledge: 'Search results',
  about: 'About MCP Dubai',
  list_features: 'Reference domains',
  get_knowledge_status: 'Knowledge & review dates',
  open_dubai_explorer: 'MCP Dubai explorer',
};
const descriptions = {
  compare_free_zones: 'Compare published first-year subtotals for the visa slots you need.',
  list_free_zones: 'Check starting prices and see which zones require a quote.',
  free_zone_details: 'Read one zone’s pricing basis, office options and requirements.',
  list_offshore: 'Compare the recorded offshore routes and their cost basis.',
  bank_recommendation: 'Compare banks by retained balance, account type and recorded onboarding time.',
  list_banks: 'Browse recorded account requirements. Minimum balances are not fees.',
  bank_details: 'Read the recorded plan, balance requirements and separate fees.',
  list_visa_types: 'Browse visa routes, then open a route for its requirements.',
  visa_details: 'Read recorded costs and eligibility requirements for one visa route.',
  cost_of_living_overview: 'Compare sample household budgets and the ranges behind them.',
  rent_estimate: 'Compare annual medians for new contracts and renewals by area and home size.',
  grocery_estimate: 'Estimate weekly and monthly spending for your household.',
  school_fee_estimate: 'See the recorded annual British-curriculum fee range for a school stage.',
  setup_timeline_estimate: 'Compare planning estimates for each setup step. Timing can vary.',
  common_founder_mistakes: 'Read common pitfalls and the practical checks to make before applying.',
};
const fieldLabels = {
  free_zone_id: 'Free zone',
  bank_id: 'Bank',
  visa_id: 'Visa route',
  budget_aed: 'First-year budget (AED)',
  visa_count: 'Visa slots needed',
  activity: 'Business activity',
  needs_physical_office: 'Physical office needed',
  sector: 'Sector',
  limit: 'Maximum results',
  industry: 'Business activity',
  is_high_risk: 'Higher-risk business activity',
  tier: 'Bank type',
  budget_min_balance_aed: 'Maximum retained balance (AED)',
  speed_priority: 'Prioritise recorded speed',
  area: 'Neighbourhood',
  bedrooms: 'Home size',
  household_size: 'Household',
  stage: 'School stage',
  category: 'Topic filter',
};
const fieldHints = {
  budget_aed: 'Filters known package subtotals. Budget separately for visa issuance, VAT and unquoted costs.',
  budget_min_balance_aed: 'Check both the account minimum and any relationship balance.',
  activity: 'For context only. Use Sector to narrow the list.',
  category: 'Leave blank to show all recorded mistakes.',
};
const keyLabels = {
  citywide_1br_average_aed: 'Citywide one-bedroom average',
  yoy_growth_note: 'Recorded rental market context',
  h1_2026_trend_note: 'Recorded area trends',
  areas_covered: 'Neighbourhoods covered',
  typical_monthly_bill_aed: 'Typical monthly utility bill',
  residential_pct_of_annual_rent: 'Residential housing fee',
  commercial_market_fee_pct: 'Commercial market fee',
  single: 'Single person',
  single_branded_imported: 'Single person · imported brands',
  couple: 'Couple',
  family_of_four: 'Family of four',
  foundation_primary: 'Foundation & primary',
  primary: 'Primary',
  secondary: 'Secondary',
  overall_range: 'Broad reference range',
  ultra_premium_up_to_aed: 'Highest tuition in sample',
  one_zone: 'One zone',
  two_adjacent: 'Two adjacent zones',
  all_zones: 'All zones',
  initial_aed: 'Initial licence or package price',
  renewal_aed: 'Renewal price',
  as_of: 'Price reference date',
  price_status: 'Price basis',
  relationship_balance_aed: 'Combined relationship balance',
  visa_quota: 'Visa slots',
  new_aed: 'New contract median',
  min_balance_aed: 'Recorded minimum balance',
  monthly_fee_aed: 'Recorded monthly fee',
  fall_below_fee_aed: 'Recorded fall-below fee',
  min_balance_note: 'Balance basis',
  monthly_fee_scope: 'Monthly fee basis',
  pricing_note: 'Pricing notes',
  pricing_status: 'Pricing basis',
  pricing_verified_as_of: 'Pricing checked on',
  source_urls: 'Sources',
  license: 'Licence',
  license_scope: 'Licence pricing basis',
  freezone_to_mainland: 'Free-zone activity on the mainland',
  developments_2026: 'Recorded 2026 developments',
  best_for: 'Recorded use cases',
  onboarding_speed_label: 'Recorded onboarding time',
  onboarding_days_min: 'Minimum recorded onboarding time',
  onboarding_days_max: 'Maximum recorded onboarding time',
  cost_aed_min: 'Indicative minimum route cost',
  cost_aed_max: 'Indicative maximum route cost',
  initial_usd: 'Recorded initial price (USD)',
  setup_usd: 'Recorded setup price (USD)',
  setup_aed_range: 'Indicative setup range',
  source_brief_section: 'Reference section',
};
const number = (v) => Number(v).toLocaleString('en-AE', { maximumFractionDigits: 3 });
const title = (s) =>
  keyLabels[s] ??
  String(s)
    .replaceAll('_', ' ')
    .replace(/\baed\b/gi, 'AED')
    .replace(/\busd\b/gi, 'USD')
    .replace(/\b1br\b/gi, '1 bedroom')
    .replace(/\b2br\b/gi, '2 bedrooms')
    .replace(/^./, (c) => c.toUpperCase());
const toolTitle = (n) => names[n] ?? title(n);
const date = (s) =>
  /^\d{4}-\d{2}-\d{2}$/.test(s ?? '')
    ? new Date(s + 'T12:00:00Z').toLocaleDateString('en-GB', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
      })
    : s;
let domain = 'free_zones',
  toolName = 'compare_free_zones',
  connected = false,
  app,
  latest,
  requestId = 0;
const selectValues = {
  free_zone_id: PACKS.free_zones.free_zones.map((x) => [x.id, x.name]),
  bank_id: PACKS.banking.banks.map((x) => [x.id, x.name]),
  visa_id: PACKS.visas.visas.map((x) => [x.id, x.name]),
  area: Object.keys(PACKS.cost_of_living.rents.areas).map((x) => [x, x]),
};
function element(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
function action(text, fn) {
  const b = element('button', text);
  b.type = 'button';
  b.addEventListener('click', fn);
  return b;
}
function paragraph(text, className = 'note') {
  return element('p', text, className);
}
function sourceLink(url) {
  try {
    const parsed = new URL(url);
    if (!['https:', 'http:'].includes(parsed.protocol)) return null;
    const a = element('a', parsed.hostname.replace(/^www\./, ''));
    a.href = url;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    a.title = url;
    return a;
  } catch {
    return null;
  }
}
function sources(urls = []) {
  const wrap = element('div', undefined, 'sources');
  const unique = [...new Set(urls.filter((x) => typeof x === 'string'))];
  if (!unique.length) return wrap;
  wrap.append(element('span', 'Sources', 'sources-label'));
  for (const url of unique) {
    const a = sourceLink(url);
    if (a) wrap.append(a);
  }
  return wrap;
}
function collectSources(value) {
  if (!value || typeof value !== 'object') return [];
  return Object.entries(value).flatMap(([key, inner]) => {
    if (key === 'source_urls' && Array.isArray(inner)) return inner;
    if (key === 'source_url' && typeof inner === 'string') return [inner];
    return collectSources(inner);
  });
}
function section(heading, subtitle) {
  const el = element('section', undefined, 'section');
  if (heading) el.append(element('h3', heading, 'section-title'));
  if (subtitle) el.append(paragraph(subtitle, 'section-subtitle'));
  return el;
}
function details(heading, content, open = false) {
  const el = element('details', undefined, 'plain-details');
  el.open = open;
  el.append(element('summary', heading), content);
  return el;
}
function money(value, currency = 'AED') {
  if (value == null) return 'Quote required';
  return `${currency} ${Array.isArray(value) ? value.map(number).join(' - ') : number(value)}`;
}
function amount(value, unit, currency = 'AED') {
  const el = element('span', money(value, currency), 'amount');
  if (unit) el.append(element('span', unit, 'unit'));
  return el;
}
function table(headers, rows, className = '') {
  const t = element('table', undefined, className);
  const head = element('thead'),
    tr = element('tr');
  for (const h of headers) {
    const th = element('th', h);
    th.scope = 'col';
    tr.append(th);
  }
  head.append(tr);
  const body = element('tbody');
  for (const row of rows) {
    const r = element('tr');
    row.forEach((v, i) => {
      const td = element('td');
      td.dataset.label = headers[i];
      td.append(v instanceof Node ? v : element('span', v));
      r.append(td);
    });
    body.append(r);
  }
  t.append(head, body);
  const wrap = element('div', undefined, 'table-wrap');
  wrap.append(t);
  return wrap;
}
function numericText(value, key, path, context) {
  const values = Array.isArray(value) ? value.map(number).join(' - ') : number(value);
  if (/pct|percent/.test(key)) return values + '%';
  if (/days/.test(key)) return values + ' days';
  if (/weeks/.test(key)) return values + ' weeks';
  if (/years/.test(key)) return values + ' years';
  if (/^(visa_quota|insurer_count|gates)$/.test(key)) return values;
  const basis = key + ' ' + path + ' ' + (context.unit ?? '');
  const ownCurrency = /(?:^|_)usd(?:_|$)/.test(key) ? 'USD' : /(?:^|_)aed(?:_|$)/.test(key) ? 'AED' : null;
  const currency =
    ownCurrency ??
    (/(?:^|[_. ])usd(?:[_. ]|$)/.test(basis)
      ? 'USD'
      : /(?:^|[_. ])aed(?:[_. ]|$)/.test(basis)
        ? 'AED'
        : null);
  const suffix = /per_litre/.test(basis)
    ? ' / litre'
    : /per_imperial_gallon/.test(key)
      ? ' / imperial gallon'
      : /annual|yearly/.test(basis)
        ? ' / year'
        : /monthly/.test(basis)
          ? ' / month'
          : /weekly/.test(basis)
            ? ' / week'
            : '';
  return (currency ? currency + ' ' : '') + values + (currency ? suffix : '');
}
function displayValue(value, key = '', path = '', context = {}) {
  if (value == null)
    return element(
      'span',
      /price|cost|fee|balance|initial|renewal/.test(key)
        ? 'Not recorded - confirm with provider'
        : 'Not recorded',
      'muted',
    );
  if (typeof value === 'number') return element('span', numericText(value, key, path, context));
  if (typeof value === 'boolean') return element('span', value ? 'Yes' : 'No');
  if (typeof value === 'string') {
    if (['price_status', 'pricing_status'].includes(key)) return element('span', title(value));
    if (/^https?:\/\//.test(value)) return sourceLink(value) ?? element('span', value);
    return element('span', value);
  }
  if (Array.isArray(value)) {
    if (value.length === 2 && value.every((x) => typeof x === 'number'))
      return element('span', numericText(value, key, path, context), 'range');
    if (value.every((x) => typeof x !== 'object')) {
      const list = element('ul');
      for (const v of value) {
        const item = element('li');
        item.append(displayValue(v, key, path, context));
        list.append(item);
      }
      return list;
    }
    const list = element('div');
    for (const v of value) {
      const item = element('div', undefined, 'detail-section');
      item.append(renderObject(v, path ? path + '.' + key : key, context));
      list.append(item);
    }
    return list;
  }
  return renderObject(value, path ? path + '.' + key : key, context);
}
function renderObject(value, path = '', inherited = {}) {
  if (!value || typeof value !== 'object') return displayValue(value, '', path, inherited);
  if (Array.isArray(value)) return displayValue(value, '', path, inherited);
  const context = {
    ...inherited,
    ...(value.unit ? { unit: value.unit } : {}),
    ...(value.currency ? { currency: value.currency } : {}),
  };
  const wrap = element('div');
  const flat = element('dl', undefined, 'facts');
  const nested = [];
  for (const [k, v] of Object.entries(value)) {
    if (['source_brief_section', 'score', 'currency', 'id', 'unit'].includes(k)) continue;
    if (v && typeof v === 'object' && !Array.isArray(v)) nested.push([k, v]);
    else {
      const row = element('div', undefined, 'fact');
      row.append(
        element('dt', k === 'renewal_aed' && path.startsWith('rents.') ? 'Renewal median' : title(k)),
        element('dd'),
      );
      row.lastChild.append(displayValue(v, k, path, context));
      flat.append(row);
    }
  }
  if (flat.childElementCount) wrap.append(flat);
  for (const [k, v] of nested) {
    const group = element('div', undefined, 'detail-section');
    group.append(element('h4', title(k)), renderObject(v, path ? path + '.' + k : k, context));
    wrap.append(group);
  }
  return wrap;
}
const fieldPickers = new Map();
const referencePicker = createPicker({
  id: 'tool-select',
  labelId: 'reference-label',
  onChange: (name) => {
    selectTool(name);
    run();
  },
});
$('#tool-picker').append(referencePicker.element);
function setArgs(args) {
  for (const [key, value] of Object.entries(args ?? {})) {
    if (value == null) continue;
    if (fieldPickers.has(key)) fieldPickers.get(key).setValue(value);
    else {
      const input = $('#fields').querySelector(`[name="${key}"]`);
      if (input) {
        if (input.type === 'checkbox') input.checked = value;
        else input.value = value;
      }
    }
  }
}
function renderForm() {
  const tool = TOOLS.find((t) => t.name === toolName),
    required = tool.inputSchema.required ?? [];
  for (const picker of fieldPickers.values()) picker.destroy();
  fieldPickers.clear();
  $('#tool-description').textContent =
    descriptions[tool.name] ?? tool.description.split(' Uses a bundled')[0];
  $('#fields').replaceChildren();
  const entries = Object.entries(tool.inputSchema.properties);
  $('#tool-title').hidden = !entries.length;
  $('#run').hidden = !entries.length;
  for (const [name, p] of entries) {
    const row = element('div', undefined, 'field'),
      label = element('label', fieldLabels[name] ?? title(name));
    label.id = 'label-' + name;
    label.htmlFor = 'field-' + name;
    row.append(label);
    const choices = selectValues[name] ?? (p.enum ?? p.anyOf?.[0]?.enum)?.map((x) => [x, title(x)]);
    let input;
    if (choices) {
      const options = [...choices];
      if (!required.includes(name) && (!Object.hasOwn(p, 'default') || p.default === null))
        options.unshift(['', 'Any']);
      const picker = createPicker({
        id: 'field-' + name,
        labelId: label.id,
        name,
        options,
        required: required.includes(name),
        value: p.default ?? options[0]?.[0],
        describedBy: fieldHints[name] ? 'hint-' + name : undefined,
      });
      fieldPickers.set(name, picker);
      row.append(picker.element);
      if (fieldHints[name]) {
        const hint = element('small', fieldHints[name]);
        hint.id = 'hint-' + name;
        row.append(hint);
      }
      $('#fields').append(row);
      continue;
    } else {
      input = element('input');
      input.type =
        p.type === 'boolean'
          ? 'checkbox'
          : p.type === 'integer' || p.anyOf?.[0]?.type === 'integer'
            ? 'number'
            : 'text';
      if (input.type === 'number') {
        input.min = p.minimum ?? p.anyOf?.[0]?.minimum ?? 0;
        input.step = '1';
        const max = p.maximum ?? p.anyOf?.[0]?.maximum;
        if (max !== undefined) input.max = max;
      } else if (input.type === 'text') input.maxLength = p.maxLength ?? p.anyOf?.[0]?.maxLength ?? 240;
    }
    input.name = name;
    input.id = 'field-' + name;
    if (p.default != null) {
      if (input.type === 'checkbox') input.checked = p.default;
      else input.value = p.default;
    } else if (input.tagName === 'INPUT' && input.type !== 'checkbox') input.value = '';
    if (required.includes(name)) input.required = true;
    if (name === 'budget_aed' || name === 'budget_min_balance_aed') input.placeholder = 'No limit';
    if (name === 'sector') input.placeholder = 'e.g. tech';
    if (name === 'category') input.placeholder = 'e.g. activity';
    row.append(input);
    if (input.type === 'checkbox') row.classList.add('check');
    if (fieldHints[name]) {
      const hint = element('small', fieldHints[name]);
      hint.id = 'hint-' + name;
      input.setAttribute('aria-describedby', hint.id);
      row.append(hint);
    }
    $('#fields').append(row);
  }
}
function selectTool(name) {
  referencePicker.close();
  toolName = name;
  referencePicker.setValue(name);
  renderForm();
}
function selectDomain(name) {
  domain = name;
  for (const b of document.querySelectorAll('[data-domain]')) {
    b.classList.toggle('active', b.dataset.domain === name);
    b.setAttribute('aria-pressed', String(b.dataset.domain === name));
  }
  const tools = TOOLS.filter((t) => t.feature === name);
  referencePicker.setOptions(tools.map((t) => [t.name, toolTitle(t.name)]));
  const defaults = {
    free_zones: 'compare_free_zones',
    banking: 'bank_recommendation',
    visas: 'list_visa_types',
    cost_of_living: 'cost_of_living_overview',
    founder_essentials: 'setup_timeline_estimate',
  };
  selectTool(defaults[name]);
}
function getArgs() {
  const args = {};
  for (const input of $('#fields').querySelectorAll('input,select')) {
    if (input.type === 'checkbox') args[input.name] = input.checked;
    else if (input.value !== '')
      args[input.name] = input.type === 'number' ? Number(input.value) : input.value;
  }
  return args;
}
function openReference(name, args = {}) {
  const feature = TOOLS.find((t) => t.name === name)?.feature;
  if (labels[feature] && domain !== feature) selectDomain(feature);
  selectTool(name);
  setArgs(args);
  run(name, args);
}
function disclosure(note) {
  $('#cost-note').replaceChildren();
  if (!note) return;
  const box = element('aside', undefined, 'result-disclosure');
  box.setAttribute('role', 'note');
  box.append(element('strong', note.title), paragraph(note.summary, ''));
  if (note.details?.length) {
    const d = element('details');
    d.append(element('summary', 'Read the estimate basis & exclusions'));
    const ul = element('ul');
    for (const text of note.details) ul.append(element('li', text));
    d.append(ul);
    box.append(d);
  }
  $('#cost-note').append(box);
}
function recordPriceNotes(record, kind) {
  const wrap = element('div', undefined, 'record-notes');
  if (kind === 'free_zones') {
    const basis = record.license_scope ?? record.license ?? {};
    const texts = [
      basis.price_note,
      basis.subsidy_notes,
      basis.official_range_note,
      basis.notes,
      basis.verified_note,
      record.price_note,
    ]
      .flat()
      .filter((x) => typeof x === 'string' && x);
    for (const text of [...new Set(texts)])
      wrap.append(
        paragraph(text, /subsid|historical|not a current|not.*quote/i.test(text) ? 'important' : ''),
      );
    if (basis.official_range_aed)
      wrap.append(
        paragraph(
          `Recorded official package range: ${money([basis.official_range_aed.min, basis.official_range_aed.max])}${basis.official_range_aed.as_of ? ' · checked ' + date(basis.official_range_aed.as_of) : ''}. Check the exact package and eligibility.`,
          'important',
        ),
      );
  }
  if (kind === 'banks') {
    for (const text of [
      record.min_balance_note,
      record.monthly_fee_scope,
      record.pricing_note,
      record.onboarding_note,
    ]
      .flat()
      .filter((x) => typeof x === 'string' && x))
      wrap.append(paragraph(text, ''));
  }
  return wrap;
}
function zonePricing(record, main, pricing) {
  const licence = record.license_scope ?? record.license ?? {};
  const historical = (record.price_status ?? licence.price_status) === 'dated_indicative_snapshot';
  const comparison = Object.hasOwn(record, 'known_first_year_subtotal_aed');
  const price = comparison
    ? record.known_first_year_subtotal_aed
    : (record.initial_license_aed ?? licence.initial_aed);
  const label =
    price == null
      ? 'Confirm package and fees with the zone'
      : comparison
        ? 'Known first-year subtotal'
        : historical
          ? 'Historical reference only'
          : 'Published starting price';
  pricing.append(element('span', money(price), 'price'), element('span', label, 'price-label'));
  if (price != null && (record.license_price_as_of || licence.as_of))
    pricing.append(paragraph(date(record.license_price_as_of ?? licence.as_of), 'basis'));
  if (comparison) {
    if (record.package) main.append(paragraph(record.package, 'basis'));
    main.append(
      paragraph(
        record.visa_quota_max == null
          ? 'Confirm the visa quota with the zone.'
          : `Visa slots available up to ${record.visa_quota_max}`,
        'basis',
      ),
    );
    if (record.visa_quota_note) main.append(paragraph(record.visa_quota_note, 'basis'));
    if (record.restrictions?.length) {
      const list = element('ul');
      for (const condition of record.restrictions) list.append(element('li', condition));
      main.append(details('Activity and workspace restrictions', list));
    }
  }
}
function bankPricing(record, main, pricing) {
  const retail = record.pricing_status === 'retail_only' || record.type === 'digital_retail';
  if (retail) {
    pricing.append(element('span', 'Personal accounts only', 'price-label'));
    return;
  }
  const balanceLabel = /monthly average/i.test(record.min_balance_note ?? '')
    ? 'Minimum monthly average balance'
    : 'Minimum balance for this plan';
  pricing.append(
    element(
      'span',
      record.min_balance_aed == null ? 'Confirm balance' : money(record.min_balance_aed),
      'price',
    ),
    element('span', balanceLabel, 'price-label'),
  );
  if (record.relationship_balance_aed != null)
    pricing.append(
      paragraph(`Combined relationship balance · ${money(record.relationship_balance_aed)}`, 'basis'),
    );
  pricing.append(
    paragraph(
      record.monthly_fee_aed == null
        ? 'Confirm monthly fee with bank'
        : `Monthly fee · ${money(record.monthly_fee_aed)}`,
      'basis',
    ),
  );
  if (record.fall_below_fee_aed != null)
    pricing.append(paragraph(`Fall-below fee · ${money(record.fall_below_fee_aed)}`, 'basis'));
  if (record.pricing_verified_as_of)
    pricing.append(paragraph(`Pricing checked ${date(record.pricing_verified_as_of)}`, 'basis'));
  if (record.onboarding_speed_label)
    main.append(paragraph(`Onboarding estimate · ${record.onboarding_speed_label}`, 'basis'));
}
function renderRecords(records, kind) {
  const wrap = element('div', undefined, 'reference-list');
  for (const r of records) {
    const item = element('article', undefined, 'reference-item');
    const main = element('div');
    main.append(element('h3', r.name ?? title(r.id)));
    const subtitle = kind === 'free_zones' ? r.sector : kind === 'banks' ? r.tier : r.track;
    if (subtitle) main.append(paragraph(title(subtitle), 'reference-subtitle'));
    if (r.best_for?.length) main.append(paragraph(r.best_for.join(' · '), 'basis'));
    const pricing = element('div');
    if (kind === 'free_zones') zonePricing(r, main, pricing);
    else if (kind === 'banks') bankPricing(r, main, pricing);
    else {
      pricing.append(
        element('span', r.duration_label ?? 'Confirm validity', 'price'),
        element('span', 'Recorded validity period', 'price-label'),
      );
    }
    item.append(main, pricing, recordPriceNotes(r, kind));
    const bottom = element('div', undefined, 'reference-bottom');
    bottom.append(sources(r.source_urls ?? []));
    const map = {
      free_zones: ['free_zone_details', 'free_zone_id'],
      banks: ['bank_details', 'bank_id'],
      visas: ['visa_details', 'visa_id'],
    };
    bottom.append(
      action('View details', () => {
        const [name, key] = map[kind];
        openReference(name, { [key]: r.id });
      }),
    );
    item.append(bottom);
    wrap.append(item);
  }
  return wrap;
}
function rangeTable(values, period) {
  return table(
    ['Reference', 'Indicative range'],
    Object.entries(values)
      .filter(([, v]) => Array.isArray(v) || typeof v === 'number')
      .map(([k, v]) => [title(k), amount(v, period)]),
  );
}
function livingOverview(data) {
  const stack = element('div', undefined, 'result-stack');
  const budget = section('Sample monthly household budgets', 'Dubai Marina · AED per month');
  const rows = Object.entries(data.sample_monthly_budget_aed).map(([k, v]) => [
    title(k),
    ...[
      'rent_aed',
      'housing_fee_aed',
      'utilities_aed',
      'groceries_aed',
      'transport_aed',
      'total_monthly_aed',
    ].map((key) =>
      element('span', Array.isArray(v[key]) ? v[key].map(number).join(' - ') : number(v[key]), 'range'),
    ),
  ]);
  budget.append(
    table(
      ['Household', 'Rent', 'Housing fee', 'Utilities', 'Groceries', 'Nol pass', 'Sample total'],
      rows,
      'budget-table',
    ),
    paragraph(data.budget_note),
  );
  stack.append(budget);
  const rent = section('Annual rent reference', 'Compare new and renewed contracts separately');
  rent.append(
    table(
      ['Reference', 'Recorded annual average'],
      [['Citywide one-bedroom home', amount(data.rents.citywide_1br_average_aed, 'per year')]],
    ),
    paragraph(data.rents.citywide_basis),
  );
  const rentDetails = element('div');
  for (const k of ['estimate_basis', 'yoy_growth_note', 'h1_2026_trend_note'])
    if (data.rents[k]) rentDetails.append(paragraph(data.rents[k]));
  rent.append(details('Recorded market context', rentDetails));
  const areaActions = element('div', undefined, 'section-actions');
  areaActions.append(
    action('Compare rents by neighbourhood', () =>
      openReference('rent_estimate', { area: 'Dubai Marina', bedrooms: '1BR' }),
    ),
  );
  rent.append(areaActions, sources(data.rents.source_urls));
  stack.append(rent);
  const utilities = section(
    'Utilities',
    'Typical monthly bill ranges · actual consumption and season matter',
  );
  utilities.append(rangeTable(data.utilities.typical_monthly_bill_aed, 'per month'));
  if (data.utilities.typical_monthly_bill_aed.note)
    utilities.append(paragraph(data.utilities.typical_monthly_bill_aed.note));
  utilities.append(
    details('Housing fee & billing basis', renderObject(data.utilities.housing_fee)),
    sources(PACKS.cost_of_living.utilities.source_urls),
  );
  stack.append(utilities);
  const grocery = section('Groceries', 'Indicative household ranges · AED per month');
  grocery.append(
    rangeTable(data.groceries.monthly_aed, 'per month'),
    paragraph(data.groceries.estimate_basis),
    sources(data.groceries.source_urls),
  );
  stack.append(grocery);
  const transport = section(
    'Public transport & road tolls',
    'Recorded fares and tariffs, not average transport spending',
  );
  transport.append(
    table(
      ['Transport reference', 'Recorded amount'],
      [
        ...Object.entries(data.transport.nol_monthly_pass_aed).map(([k, v]) => [
          `Nol pass · ${title(k).toLowerCase()}`,
          amount(v, 'per 30 days'),
        ]),
        ['Salik · peak crossing', amount(data.transport.salik_peak_toll_aed, 'per crossing · VAT inclusive')],
        [
          'Salik · off-peak crossing',
          amount(data.transport.salik_off_peak_toll_aed, 'per crossing · VAT inclusive'),
        ],
      ],
    ),
    paragraph(PACKS.cost_of_living.transport.nol.longer_pass_note),
    sources(collectSources(PACKS.cost_of_living.transport)),
  );
  stack.append(transport);
  const school = section(
    'School fees',
    'Annual British-curriculum reference ranges · excluded from the sample budgets',
  );
  school.append(
    rangeTable(data.schooling.british_curriculum_annual_aed, 'per year'),
    paragraph(data.schooling.sample_note),
    sources(data.schooling.source_urls),
  );
  stack.append(school);
  for (const topic of ['health_insurance', 'inflation_context']) {
    if (data[topic]) stack.append(details(title(topic), renderObject(data[topic])));
  }
  return stack;
}
function livingEstimate(data, name) {
  const stack = element('div', undefined, 'result-stack');
  if (name === 'rent_estimate') {
    const month = new Date(data.median_month + '-01T12:00:00Z').toLocaleDateString('en-GB', {
      month: 'long',
      year: 'numeric',
      timeZone: 'UTC',
    });
    const main = section(`${data.area} · ${title(data.bedrooms)}`, `Annual rent medians · ${month}`);
    main.append(
      table(
        ['Contract', 'Median annual rent'],
        [
          ['New lease', amount(data.new_contract_median_aed, 'per year')],
          ['Renewal', amount(data.renewal_median_aed, 'per year')],
        ],
      ),
      paragraph(data.estimate_basis),
      sources(data.source_urls),
    );
    stack.append(main);
    const context = section(
      'Citywide comparison',
      `One-bedroom average · ${money(data.citywide_1br_average_aed)} per year`,
    );
    for (const k of ['citywide_basis', 'yoy_growth_note', 'h1_2026_trend_note'])
      if (data[k]) context.append(paragraph(data[k], ''));
    stack.append(context);
  }
  if (name === 'grocery_estimate') {
    const main = section(
      `Groceries · ${title(data.household_size)}`,
      'Illustrative weekly basket and monthly equivalent',
    );
    const rows = [
      ['Monthly reference', amount(data.monthly_aed, 'per month')],
      ['Weekly reference', amount(data.weekly_aed, 'per week')],
    ];
    if (data.branded_imported_monthly_aed)
      rows.push(['Imported-brand alternative', amount(data.branded_imported_monthly_aed, 'per month')]);
    main.append(
      table(['Reference period', 'Indicative range'], rows),
      paragraph(data.estimate_basis),
      sources(data.source_urls),
    );
    stack.append(main);
    const staples = section(
      'Staple basket references',
      `AED per listed pack or unit · ${date(data.staples_as_of)}`,
    );
    staples.append(paragraph(data.staples_basis));
    staples.append(
      table(
        ['Item / pack', 'Indicative price'],
        Object.entries(data.staples_aed ?? {}).map(([k, v]) => [
          title(k).replace('5kg', '5 kg').replace('1l', '1 litre'),
          amount(v),
        ]),
      ),
    );
    stack.append(staples);
    if (data.chain_price_tiers?.length) {
      const retailers = section('Estimated retailer comparisons');
      retailers.append(
        table(
          ['Retailer', 'Recorded comparison'],
          data.chain_price_tiers.map((x) => [x.chain, x.vs_carrefour]),
        ),
      );
      stack.append(retailers);
    }
  }
  if (name === 'school_fee_estimate') {
    const main = section(
      `${title(data.stage === 'primary' ? 'foundation_primary' : data.stage)} · British curriculum`,
      'Indicative annual tuition reference',
    );
    main.append(
      table(
        ['Reference', 'Recorded annual amount'],
        [
          ['Selected school stage', amount(data.annual_fee_aed, 'per year')],
          ['Broad reference range', amount(data.overall_range_aed, 'per year')],
          ['Highest tuition in sample', amount(data.ultra_premium_up_to_aed, 'per year')],
        ],
      ),
      paragraph(data.sample_note),
      sources(data.source_urls),
    );
    stack.append(main);
    const policy = section('Recorded tuition rules');
    if (data.fee_freeze_2026_27) policy.append(renderObject(data.fee_freeze_2026_27));
    if (data.fee_increase_cap_rule) policy.append(paragraph(data.fee_increase_cap_rule));
    if (data.other_curricula_note) policy.append(paragraph(data.other_curricula_note));
    stack.append(policy);
  }
  return stack;
}
function detailRecord(data, kind) {
  const stack = element('div', undefined, 'result-stack');
  const main = section(
    data.name ?? data.full_name ?? 'Reference details',
    data.full_name && data.full_name !== data.name ? data.full_name : undefined,
  );
  const skip = new Set(['id', 'name', 'full_name', 'source_urls', 'website']);
  if (kind === 'free_zones' && data.license) {
    main.append(element('h4', 'Licence pricing basis'), renderObject(data.license));
    skip.add('license');
  }
  if (kind === 'banks') {
    const fields = {};
    for (const k of [
      'min_balance_aed',
      'relationship_balance_aed',
      'min_balance_note',
      'monthly_fee_aed',
      'monthly_fee_scope',
      'fall_below_fee_aed',
      'pricing_status',
      'pricing_verified_as_of',
      'pricing_note',
    ])
      if (Object.hasOwn(data, k)) {
        fields[k] = data[k];
        skip.add(k);
      }
    main.append(renderObject(fields));
  }
  if (kind === 'visas' && (data.cost_aed_min != null || data.cost_aed_max != null)) {
    const employerPays = data.id === 'employment' && data.cost_aed_min === 0 && data.cost_aed_max === 0;
    const price = employerPays
      ? 'Employer covers recruitment and deployment'
      : data.cost_aed_min != null && data.cost_aed_max != null
        ? money([data.cost_aed_min, data.cost_aed_max])
        : money(data.cost_aed_min ?? data.cost_aed_max);
    main.append(
      paragraph(price, 'rate'),
      paragraph(data.cost_scope ?? 'Check the current fee components and who pays them.'),
    );
    if (data.cost_notes) main.append(paragraph(data.cost_notes));
    for (const key of ['cost_aed_min', 'cost_aed_max', 'cost_notes', 'cost_scope']) skip.add(key);
  }
  main.append(sources(data.source_urls ?? []));
  stack.append(main);
  const remainder = Object.fromEntries(Object.entries(data).filter(([k]) => !skip.has(k)));
  for (const [k, v] of Object.entries(remainder)) {
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      const group = section(title(k));
      group.append(renderObject(v, k));
      stack.append(group);
    }
  }
  const flat = Object.fromEntries(
    Object.entries(remainder).filter(([, v]) => !v || typeof v !== 'object' || Array.isArray(v)),
  );
  if (Object.keys(flat).length) {
    const group = section(kind === 'visas' ? 'Route requirements & process' : 'Additional reference details');
    group.append(renderObject(flat));
    stack.append(group);
  }
  return stack;
}
function timelines(data) {
  const el = section(
    'Indicative setup timelines',
    'Recorded estimates · authority, bank and applicant requirements can change the timing',
  );
  const rows = [
    ['Trade name reservation', data.trade_name_reservation],
    [
      'DET initial approval',
      `${number(data.det_initial_approval_days_min)} - ${number(data.det_initial_approval_days_max)} days`,
    ],
    [
      'Mainland setup',
      `${number(data.mainland_setup_weeks_min)} - ${number(data.mainland_setup_weeks_max)} weeks`,
    ],
    [
      'Free-zone setup',
      `${number(data.free_zone_setup_days_min)} days - ${number(data.free_zone_setup_weeks_max)} weeks`,
    ],
    [
      'Bank account opening',
      `${number(data.bank_account_weeks_min)} - ${number(data.bank_account_weeks_max)} weeks`,
    ],
    [
      'Investor visa to Emirates ID',
      `${number(data.investor_visa_to_eid_weeks_min)} - ${number(data.investor_visa_to_eid_weeks_max)} weeks`,
    ],
    [
      'Spouse / family visa',
      `${number(data.spouse_family_visa_weeks_min)} - ${number(data.spouse_family_visa_weeks_max)} weeks`,
    ],
    [
      'MOFA attestation',
      `${number(data.mofa_attestation_weeks_min)} - ${number(data.mofa_attestation_weeks_max)} weeks`,
    ],
  ];
  el.append(table(['Setup step', 'Recorded time'], rows, 'timeline-table'));
  if (data.basis) el.append(paragraph(data.basis));
  el.append(sources(data.source_urls));
  return el;
}
function mistakes(data) {
  const el = section('Common setup mistakes');
  for (const m of data.mistakes) {
    const entry = element('article', undefined, 'mistake');
    entry.append(element('h3', m.title), paragraph(m.impact, ''));
    const fix = paragraph(m.fix, 'fix');
    fix.prepend(element('strong', 'What to check: '));
    entry.append(fix, sources(m.source_urls ?? []));
    el.append(entry);
  }
  return el;
}
function searchResults(data) {
  const el = section(`Matches for “${data.query}”`);
  for (const hit of data.results) {
    const r = hit.record,
      body = r.record ?? r;
    const item = element('article', undefined, 'search-hit');
    item.append(
      element('h3', r.name ? title(r.name) : title(r.id)),
      paragraph(
        `${labels[hit.domain] ?? title(hit.domain)} · snapshot ${date(hit.knowledge.knowledge_date)}`,
        'caption',
      ),
    );
    if (r.record) {
      item.append(details('Read this reference', renderObject(body, r.id)));
    } else {
      const intro = r.best_for?.join(' · ') ?? r.duration_label ?? r.location;
      if (intro) item.append(paragraph(intro));
      if (hit.domain === 'free_zones' && r.license) {
        const label =
          r.license.price_status === 'dated_indicative_snapshot'
            ? 'Historical reference only'
            : 'Published starting price';
        const price = r.license.initial_aed;
        item.append(
          paragraph(
            price == null ? 'Quote required' : `${money(price)} · ${label} · ${date(r.license.as_of)}`,
            'rate',
          ),
        );
      }
      if (hit.domain === 'banking' && r.min_balance_aed != null) {
        item.append(paragraph(`${money(r.min_balance_aed)} · minimum account balance`, 'rate'));
        if (r.relationship_balance_aed != null)
          item.append(
            paragraph(`${money(r.relationship_balance_aed)} · combined relationship balance`, 'rate'),
          );
      }
      const maps = {
        free_zones: ['free_zone_details', 'free_zone_id'],
        banking: ['bank_details', 'bank_id'],
        visas: ['visa_details', 'visa_id'],
      };
      if (
        maps[hit.domain] &&
        (!hit.domain.includes('free') || PACKS.free_zones.free_zones.some((z) => z.id === r.id))
      ) {
        const [name, key] = maps[hit.domain];
        item.append(action('Open reference', () => openReference(name, { [key]: r.id })));
      } else item.append(details('Read this reference', renderObject(body)));
    }
    item.append(sources(collectSources(body)));
    el.append(item);
  }
  return el;
}
function ancillary(data) {
  const extras = Object.entries(data).filter(
    ([k]) =>
      !['count', 'filters', 'free_zones', 'banks', 'visas', 'offshore', 'budget_scope', 'warnings'].includes(
        k,
      ),
  );
  if (!extras.length) return null;
  const content = element('div');
  for (const [k, v] of extras) {
    const group = element('section', undefined, 'detail-section');
    group.append(element('h4', title(k)), renderObject(v, k));
    content.append(group);
  }
  const el = section('Additional recorded context');
  el.append(details('Read the supporting references', content));
  return el;
}
function empty(titleText, message) {
  const box = element('div', undefined, 'empty');
  box.append(element('h3', titleText), paragraph(message, ''));
  return box;
}
function render(result, name = toolName) {
  latest = result;
  $('#copy').textContent = 'Copy data';
  $('#copy').disabled = !result.success;
  $('#results').replaceChildren();
  $('#result-title').textContent = toolTitle(name);
  $('#status').textContent = '';
  $('#status').className = '';
  if (!result.success) {
    $('#result-meta').textContent = '';
    $('#result-count').textContent = 'No result';
    disclosure(null);
    $('#results').append(
      empty(
        'This reference could not be loaded',
        result.error ?? 'Check the selected filters and try again.',
      ),
    );
    return;
  }
  const d = result.data;
  disclosure(result.cost_note);
  const kind = ['free_zones', 'banks', 'visas'].find((k) => Array.isArray(d?.[k]));
  const count = kind
    ? d[kind].length
    : Array.isArray(d?.mistakes)
      ? d.mistakes.length
      : Array.isArray(d?.offshore)
        ? d.offshore.length
        : name === 'search_dubai_knowledge'
          ? d.results.length
          : null;
  $('#result-count').textContent =
    count === null
      ? 'Recorded reference data'
      : `${count} ${name === 'search_dubai_knowledge' ? 'matching references' : 'recorded reference' + (count === 1 ? '' : 's')}`;
  const stack = element('div', undefined, 'result-stack');
  if (count === 0)
    stack.append(
      empty(
        'No recorded matches',
        'Try a broader search, increase the budget or remove a filter. This does not mean no current options exist.',
      ),
    );
  else if (kind) {
    stack.append(renderRecords(d[kind], kind));
    const extra = ancillary(d);
    if (extra) stack.append(extra);
  } else if (name === 'cost_of_living_overview') stack.append(livingOverview(d));
  else if (['rent_estimate', 'grocery_estimate', 'school_fee_estimate'].includes(name))
    stack.append(livingEstimate(d, name));
  else if (name === 'free_zone_details') stack.append(detailRecord(d, 'free_zones'));
  else if (name === 'bank_details') stack.append(detailRecord(d, 'banks'));
  else if (name === 'visa_details') stack.append(detailRecord(d, 'visas'));
  else if (name === 'setup_timeline_estimate') stack.append(timelines(d));
  else if (name === 'common_founder_mistakes') stack.append(mistakes(d));
  else if (name === 'search_dubai_knowledge') stack.append(searchResults(d));
  else if (name === 'list_offshore') {
    for (const record of d.offshore) {
      const group = section(record.name);
      group.append(renderObject(record));
      stack.append(group);
    }
  } else {
    const group = section();
    group.append(renderObject(d));
    stack.append(group);
  }
  if (d?.budget_scope) {
    const note = paragraph(d.budget_scope);
    note.className = 'caption';
    stack.append(note);
  }
  for (const warning of d?.warnings ?? []) {
    const note = element('aside', undefined, 'result-disclosure');
    note.append(paragraph(warning, ''));
    stack.append(note);
  }
  $('#results').append(stack);
  const k = result.knowledge;
  $('#result-meta').textContent = k
    ? `Snapshot ${date(k.knowledge_date)} · full review ${date(k.full_review_date)}`
    : name === 'search_dubai_knowledge'
      ? 'Each match carries its own snapshot date.'
      : 'Bundled reference data';
  $('#domain-meta').textContent = k
    ? `${labels[k.domain] ?? title(k.domain)} · snapshot ${date(k.knowledge_date)} · full review ${date(k.full_review_date)}`
    : 'Each reference retains the date of its source dataset.';
  $('#refresh-detail').textContent =
    k?.last_refresh_scope ?? 'No live re-verification happens when you open a reference.';
  $('#provenance-sources').replaceChildren(
    sources([
      ...collectSources(d),
      ...(Array.isArray(k?.verify_at) ? k.verify_at : k?.verify_at ? [k.verify_at] : []),
    ]),
  );
}
async function run(name = toolName, args = getArgs()) {
  const id = ++requestId;
  $('#run').disabled = true;
  $('#copy').disabled = true;
  $('#status').textContent = connected ? 'Loading reference…' : '';
  $('#result-section').setAttribute('aria-busy', 'true');
  if (connected) $('#results').replaceChildren(element('div', 'Loading the recorded reference…', 'loading'));
  try {
    let result;
    if (connected) {
      const response = await app.callServerTool({ name, arguments: args });
      result = response.structuredContent ?? JSON.parse(response.content.find((c) => c.type === 'text').text);
    } else result = execute(name, args);
    if (id === requestId) render(result, name);
  } catch (e) {
    if (id === requestId)
      render({ success: false, error: e.message ?? 'Check your connection and try again.' }, name);
  } finally {
    if (id === requestId) {
      $('#run').disabled = false;
      $('#result-section').setAttribute('aria-busy', 'false');
    }
  }
}
function inferTool(data) {
  if (data.sample_monthly_budget_aed) return 'cost_of_living_overview';
  if (data.annual_rent_aed) return 'rent_estimate';
  if (data.household_size) return 'grocery_estimate';
  if (data.annual_fee_aed) return 'school_fee_estimate';
  if (data.mistakes) return 'common_founder_mistakes';
  if (data.det_initial_approval_days_min) return 'setup_timeline_estimate';
  if (data.results && data.query) return 'search_dubai_knowledge';
  if (data.free_zones) return data.filters ? 'compare_free_zones' : 'list_free_zones';
  if (data.banks) return data.filters ? 'bank_recommendation' : 'list_banks';
  if (data.visas) return 'list_visa_types';
  if (data.offshore) return 'list_offshore';
  if (data.license) return 'free_zone_details';
  if (Object.hasOwn(data, 'min_balance_aed') || PACKS.banking.banks.some((b) => b.id === data.id))
    return 'bank_details';
  if (data.track && data.id) return 'visa_details';
  if (data.features) return 'list_features';
  if (data.domains && data.note) return 'get_knowledge_status';
  if (data.scope) return 'about';
  return toolName;
}
for (const [name, label] of Object.entries(labels)) {
  const b = element('button', label);
  b.dataset.domain = name;
  b.type = 'button';
  b.addEventListener('click', () => {
    selectDomain(name);
    run();
  });
  $('#domains').append(b);
}
$('#tool-form').addEventListener('submit', (e) => {
  e.preventDefault();
  run();
});
$('#search-form').addEventListener('submit', (e) => {
  e.preventDefault();
  const query = $('#search').value.trim();
  if (query) run('search_dubai_knowledge', { query, limit: 5 });
});
$('#copy').addEventListener('click', async () => {
  if (!latest?.success) return;
  try {
    await navigator.clipboard.writeText(JSON.stringify(latest, null, 2));
    $('#copy').textContent = 'Copied';
  } catch {
    $('#copy').textContent = 'Copy unavailable';
  }
});
$('#version').textContent = `v${VERSION} · ${TOOLS.length} tools`;
selectDomain('free_zones');
render(execute(toolName, getArgs()));
if (window.self !== window.top) {
  app = new App({ name: 'MCP Dubai Explorer', version: VERSION }, {}, { autoResize: true });
  app.ontoolresult = (params) => {
    const result = params.structuredContent;
    if (result?.success && result.data?.title !== 'MCP Dubai') {
      referencePicker.close();
      for (const picker of fieldPickers.values()) picker.close();
      const name = inferTool(result.data),
        feature = TOOLS.find((t) => t.name === name)?.feature;
      if (labels[feature] && domain !== feature) selectDomain(feature);
      if (TOOLS.some((t) => t.name === name && t.feature === domain)) selectTool(name);
      const idKeys = { free_zone_details: 'free_zone_id', bank_details: 'bank_id', visa_details: 'visa_id' };
      setArgs({
        ...result.data.filters,
        ...(idKeys[name] ? { [idKeys[name]]: result.data.id } : {}),
        ...Object.fromEntries(
          ['area', 'bedrooms', 'household_size', 'stage']
            .filter((k) => result.data[k] != null)
            .map((k) => [k, result.data[k]]),
        ),
      });
      ++requestId;
      $('#run').disabled = false;
      $('#result-section').setAttribute('aria-busy', 'false');
      render(result, name);
    }
  };
  app
    .connect()
    .then(() => {
      connected = true;
      $('#connection').textContent = 'Connected to ChatGPT';
    })
    .catch(() => {
      $('#connection').textContent = 'Reference explorer';
    });
}
