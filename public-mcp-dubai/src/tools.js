import zones from '../../src/mcp_dubai/biz/_data/free_zones.json';
import banks from '../../src/mcp_dubai/biz/_data/banks.json';
import visas from '../../src/mcp_dubai/biz/_data/visas.json';
import living from '../../src/mcp_dubai/biz/_data/cost_of_living.json';
import founder from '../../src/mcp_dubai/biz/_data/founder_essentials.json';
import specs from './tool-specs.json';

export const VERSION = '0.2.0';
export const PACKS = {free_zones: zones, banking: banks, visas, cost_of_living: living, founder_essentials: founder};
export const UI_URI = 'ui://mcp-dubai/explorer';
const DISCLAIMER = 'Bundled reference information, not a live quotation or professional advice. Verify prices, rules and eligibility with the linked authority or provider. No applications, payments, private records or approval guarantees are available.';
const objSchema = (properties = {}, required = []) => ({type: 'object', properties, required, additionalProperties: false});
export const TOOLS = specs.map(({name, description, feature, inputSchema}) => ({name, description, inputSchema, feature})).concat([
  {name: 'about', description: 'Describe the public MCP Dubai version, scope and limitations. This release contains business reference tools, not the complete Python package.', inputSchema: objSchema(), feature: 'discovery'},
  {name: 'list_features', description: 'List the five reference domains and available tools in this release.', inputSchema: objSchema(), feature: 'discovery'},
  {name: 'get_knowledge_status', description: 'Get snapshot dates, full review dates, targeted refresh scope and official verification links for bundled reference datasets.', inputSchema: objSchema(), feature: 'discovery'},
  {name: 'search_dubai_knowledge', description: 'Search the five bundled Dubai reference packs with English or Arabic keywords. Returns matching public records and provenance; cannot search personal or live government records.', inputSchema: objSchema({query: {type: 'string', minLength: 1, maxLength: 240}, domain: {type: 'string', enum: Object.keys(PACKS)}, limit: {type: 'integer', minimum: 1, maximum: 20, default: 5}}, ['query']), feature: 'discovery'},
  {name: 'open_dubai_explorer', description: 'Open the MCP Dubai reference explorer in the ChatGPT sidebar or beside a conversation. Browse free zones, visa routes, business banks and living-cost references.', inputSchema: objSchema(), feature: 'explorer', _meta: {ui: {resourceUri: UI_URI}, 'openai/ui': {entrypoints: [{type: 'global'}, {type: 'thread'}]}}},
]).map(t => ({...t, annotations: {readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false}}));

// Narrow the original contracts to their documented ranges at the boundary.
const props = name => TOOLS.find(t => t.name === name).inputSchema.properties;
Object.assign(props('compare_free_zones').visa_count, {minimum: 0});
Object.assign(props('compare_free_zones').limit, {minimum: 1, maximum: 50});
props('compare_free_zones').budget_aed.anyOf[0].minimum = 0;
Object.assign(props('bank_recommendation').limit, {minimum: 1, maximum: 20});
props('bank_recommendation').budget_min_balance_aed.anyOf[0].minimum = 0;
const INDUSTRIES = ['general','saas','tech','ecommerce','consulting','fintech','trading','import_export','manufacturing','logistics','healthcare','media','real_estate','fb','retail','crypto','forex','jewelry','msb','used_cars'];
props('bank_recommendation').industry.enum = INDUSTRIES;
props('bank_recommendation').tier.anyOf[0].enum = ['digital','traditional','international'];
props('rent_estimate').bedrooms.enum = ['studio','1BR','2BR'];
props('grocery_estimate').household_size.enum = ['single','couple','family_of_four'];
props('school_fee_estimate').stage.enum = ['foundation_primary','primary','secondary'];
for (const [name, key] of [['free_zone_details','free_zone_id'], ['bank_details','bank_id'], ['visa_details','visa_id']]) props(name)[key].minLength = 1;

export function knowledge(domain) {
  const p = PACKS[domain];
  return Object.fromEntries(['domain','knowledge_date','full_review_date','previous_knowledge_date','last_refresh_scope','volatility','verify_at','disclaimer'].map(k => [k, p[k] ?? null]));
}
export const ok = (data, domain) => ({success: true, data, error: null, knowledge: domain ? knowledge(domain) : null, source: 'curated_reference', retrieved_at: null, disclaimer: DISCLAIMER});

// Keep cost interpretation separate from the unchanged source data. This note is
// also returned to MCP clients so a quoted number retains its scope outside the UI.
const costNote = (title, summary, details) => ({title, summary, details});
const LICENCE_COST_NOTE = costNote('Licence and package prices',
  'Published and historical prices, not current quotes. Your total cost can vary substantially.', [
    'Initial prices cover different items. Compare known first-year subtotals for the requested visa quota. Historical prices and packages requiring a quote are excluded from budget matches.',
    'Visa allocation differs from visa issuance. Confirm unknown quotas and ask about VAT, premises, approvals and other charges.',
    'Confirm the current package, inclusions and total directly with the linked authority or provider.'
  ]);
const BANK_COST_NOTE = costNote('Bank balances and fees',
  'Minimum balances are recorded account requirements, not expenses or average costs. Fees depend on the bank and plan.', [
    'Check both account and relationship balance requirements. Monthly charges and fall-below fees are separate costs.',
    'Check the plan, published schedule, date and fee scope. Unpublished fees require a quote from the bank.',
    'Confirm the current required balance, fees, VAT scope and eligibility with the bank. Onboarding time estimates are not guarantees.'
  ]);
const VISA_COST_NOTE = costNote('Indicative visa fees',
  'Visa fee estimates and ranges are reference figures. Actual charges can vary substantially.', [
    'Recorded fees are not average costs or an approval guarantee; the route, duration, sponsor and package can affect the quote.',
    'Confirm the current total and included services with the linked authority or provider before applying.'
  ]);
const COST_NOTES = {
  list_free_zones: LICENCE_COST_NOTE,
  free_zone_details: LICENCE_COST_NOTE,
  compare_free_zones: LICENCE_COST_NOTE,
  list_offshore: costNote('Indicative offshore setup prices',
    'Historical setup figures and ranges are references. Actual quotes can vary substantially.', [
      'Use the currency shown on each record: some figures are AED and others are USD. These are not averages or guaranteed all-inclusive prices.',
      'Check the record’s price date and obtain a current quote with the package inclusions and any additional fees.'
    ]),
  list_banks: BANK_COST_NOTE,
  bank_details: BANK_COST_NOTE,
  bank_recommendation: BANK_COST_NOTE,
  list_visa_types: VISA_COST_NOTE,
  visa_details: VISA_COST_NOTE,
  cost_of_living_overview: costNote('Approximate living costs',
    'These are a mix of averages, indicative ranges, sample budgets and recorded tariffs. Actual spending can vary substantially.', [
      'Rent references and school tuition are annual AED amounts. Utilities, groceries, transport passes and the sample budgets are monthly AED amounts; Salik tolls are per charge.',
      'Only fields explicitly labelled “average” are averages. Sample budgets are rough illustrations, not a personalised forecast or a complete cost of living.',
      'The sample monthly budgets include Dubai Marina rent, housing fees, utilities, groceries and one nol pass. They exclude school fees, healthcare and discretionary spending.',
      'Rent and grocery ranges can move with the market. Household, area, property, consumption and provider choices change actual costs; verify current figures with the linked sources.'
    ]),
  rent_estimate: costNote('Approximate annual rent',
    'The annual range spans two registered lease medians. Actual rent can vary substantially.', [
      'The endpoints are new and renewal annual medians in AED, sorted by price. The citywide one-bedroom average has a separate basis.',
      'Property, building, location, condition and market timing affect the agreed rent. The range is a rent reference, not a complete housing budget.',
      'Check the record’s dates and the official rental source before budgeting or signing.'
    ]),
  grocery_estimate: costNote('Approximate grocery spending',
    'These household spending ranges are rough references. Your grocery costs can vary substantially.', [
      'Weekly illustrative baskets are scaled by 52 weeks divided by 12 and rounded to monthly AED amounts.',
      'Staple prices use the quantities or units named in their fields. Brands, imports, shopping choices and market changes affect actual spending.',
      'Select the appropriate household size and check current retail prices for your usual brands.'
    ]),
  school_fee_estimate: costNote('Approximate annual tuition',
    'These are indicative annual tuition ranges, not a school quote. Actual school costs can vary substantially.', [
      'Amounts are AED per year and use British-curriculum schools as a benchmark. Other curricula and individual schools vary.',
      'Tuition ranges are not averages or a complete education budget; confirm what each school includes and any separate charges.',
      'Check the current school fee fact sheet and the dated fee-freeze information with the linked official sources.'
    ]),
  search_dubai_knowledge: costNote('Read each figure’s scope',
    'Search results mix indicative costs, averages, recorded tariffs and account requirements. Actual quotes and spending can vary substantially.', [
      'Only explicitly labelled averages are averages. Keep each record’s currency, annual or monthly unit, price date, inclusions and source note with any quoted figure.',
      'Minimum bank balances are requirements, not expenses. Historical fee estimates and sample budgets are not current all-inclusive quotes.',
      'Verify current figures with the linked authority or provider before making a decision.'
    ])
};
const pick = (o, keys) => Object.fromEntries(keys.map(k => [k, o[k] ?? null]));
const initial = z => typeof z.license?.initial_aed === 'number' && z.license.initial_aed > 0 ? Math.trunc(z.license.initial_aed) : null;
const lookup = (list, id, key) => {
  const record = list.find(x => String(x.id).toLowerCase() === id.trim().toLowerCase());
  if (!record) throw new Error(`Unknown ${key} '${id}'. Valid IDs: ${list.map(x => x.id).sort().join(', ')}`);
  return record;
};

function validate(value, schema, path) {
  if (schema.anyOf) {
    if (!schema.anyOf.some(s => {try {validate(value, s, path); return true;} catch {return false;}})) throw new Error(`${path} does not match its permitted types or values.`);
    return;
  }
  const type = schema.type;
  if (type === 'null' ? value !== null : type === 'integer' ? !Number.isSafeInteger(value) : type === 'object' ? !value || typeof value !== 'object' || Array.isArray(value) : typeof value !== type) throw new Error(`${path} must be ${type}.`);
  if (schema.enum && !schema.enum.includes(value)) throw new Error(`${path} must be one of: ${schema.enum.join(', ')}.`);
  if (typeof value === 'string' && (value.length < (schema.minLength ?? 0) || value.length > (schema.maxLength ?? 240))) throw new Error(`${path} has an invalid length.`);
  if (typeof value === 'number' && (value < (schema.minimum ?? -Infinity) || value > (schema.maximum ?? Infinity))) throw new Error(`${path} is outside the permitted range.`);
  if (type === 'object') {
    for (const k of Object.keys(value)) {
      if (!Object.hasOwn(schema.properties, k)) throw new Error(`Unknown argument ${k}.`);
      validate(value[k], schema.properties[k], k);
    }
    for (const k of schema.required ?? []) if (!Object.hasOwn(value, k)) throw new Error(`Required argument ${k} is missing.`);
  }
}
export function normalizeArgs(tool, args = {}) {
  validate(args, tool.inputSchema, 'arguments');
  const out = {...args};
  for (const [key, schema] of Object.entries(tool.inputSchema.properties)) if (!Object.hasOwn(out, key) && Object.hasOwn(schema, 'default')) out[key] = schema.default;
  return out;
}

const aliasGroups = [
  ['free zone','freezone','منطقة حرة','مناطق حرة'], ['visa','visas','تأشيرة','تأشيرات','إقامة'], ['bank','banks','بنك','بنوك','مصرف'],
  ['rent','rental','إيجار'], ['grocery','groceries','بقالة'], ['setup','business','تأسيس','شركة'], ['school','tuition','مدرسة','مدارس']
];
function terms(query) {
  let text = query.toLowerCase();
  for (const group of aliasGroups) if (group.some(x => text.includes(x))) text += ' '+group.join(' ');
  return [...new Set(text.match(/[\p{L}\p{N}_]+/gu) ?? [])].filter(x => x.length > 1);
}
function search({query, domain, limit}) {
  const words = terms(query);
  const records = [];
  for (const [name, p] of Object.entries(PACKS)) {
    if (domain && name !== domain) continue;
    const entries = name === 'free_zones' ? [...p.free_zones, ...p.offshore] : name === 'banking' ? p.banks : name === 'visas' ? p.visas : Object.entries(p).filter(([k,v]) => v && typeof v === 'object' && !['verify_at','source_brief_section'].includes(k)).map(([id, record]) => ({id, name: id.replaceAll('_',' '), record}));
    for (const record of entries) {
      const text = JSON.stringify(record).toLowerCase();
      const title = String(record.name ?? record.id).toLowerCase();
      const matches = words.filter(x => text.includes(x));
      if (!matches.length) continue;
      const score = matches.length + words.filter(x => title.includes(x)).length * 3;
      records.push({domain: name, record, knowledge: knowledge(name), score});
    }
  }
  records.sort((a,b) => b.score - a.score);
  return ok({query, count: Math.min(records.length,limit), results: records.slice(0,limit).map(({score,...r}) => r)});
}

export function execute(name, input = {}) {
  const result = executeReference(name, input);
  return {...result, cost_note: COST_NOTES[name] ?? null};
}

// Keep package selection and eligibility boundaries in step with
// mcp_dubai.biz.free_zones.pricing. No quota is inferred for a larger office.
function withPromotionStatus(zone) {
  const promotion = zone.license.promotion;
  if (!promotion) return zone;
  const today = new Date(Date.now() + 4 * 3600000).toISOString().slice(0, 10);
  return {...zone, license: {...zone.license, promotion: {
    ...promotion,
    first_stage_deadline_passed: today > promotion.first_stage_deadline,
    second_stage_deadline_passed: today > promotion.second_stage_deadline,
  }}};
}

function zoneSummary(zone) {
  const licence = withPromotionStatus(zone).license;
  return {
    ...pick(zone, ['id','name','sector','location','source_urls']),
    initial_license_aed: initial(zone),
    license_price_as_of: licence.as_of,
    price_status: licence.price_status,
    price_note: licence.price_note ?? null,
    license_scope: licence,
  };
}

function packageForQuota(zone, count) {
  const {license: licence, visas} = zone;
  let maximum = visas.max;
  if (maximum != null && count > maximum) return null;
  let cost = initial(zone);
  let selected = null;
  if (licence.packages?.length) {
    selected = licence.packages.filter(p => p.visa_quota >= count)
      .sort((a,b) => a.initial_aed - b.initial_aed)[0];
    cost = selected?.initial_aed ?? null;
    maximum = selected?.visa_quota ?? maximum;
  }
  let subtotal = null;
  if (cost !== null && licence.price_status === 'official_published_price') {
    subtotal = cost + count * (visas.allocation_fee_aed ?? 0);
    if (licence.first_year_usd) {
      const usd = licence.first_year_usd;
      subtotal = Math.round((usd.licence + usd.registration + 12 * usd.flexi_desk_monthly_before_vat) * 3.6725);
    }
  }
  return {
    ...zoneSummary(zone),
    best_for: zone.best_for,
    restrictions: zone.restrictions ?? [],
    initial_license_aed: cost,
    price_requires_quote: subtotal === null,
    price_status: cost == null ? 'quote_required' : licence.price_status,
    package: selected?.name ?? null,
    known_first_year_subtotal_aed: subtotal,
    visa_quota_note: visas.tiers_described,
    visa_quota_max: maximum,
    bank_acceptance: zone.banking.acceptance,
  };
}

function compareZones(args) {
  const officeTypes = ['flexi','coworking','private','warehouse','studio','clinic'];
  const rows = [];
  for (const zone of zones.free_zones) {
    if (args.needs_physical_office && !zone.office.options.some(x => officeTypes.includes(x))) continue;
    const sector = args.sector?.toLowerCase();
    if (sector && !zone.sector.toLowerCase().includes(sector) &&
        !zone.tags.join(' ').toLowerCase().includes(sector)) continue;
    const row = packageForQuota(zone, args.visa_count);
    if (!row) continue;
    if (args.budget_aed != null && (row.price_requires_quote || row.known_first_year_subtotal_aed > args.budget_aed)) continue;
    rows.push(row);
  }
  const selected = rows.sort((a,b) => (a.known_first_year_subtotal_aed ?? Infinity) -
    (b.known_first_year_subtotal_aed ?? Infinity)).slice(0, args.limit);
  return ok({
    count: selected.length, filters: args, free_zones: selected,
    budget_scope: 'Published licence or package, plus known Meydan visa allocations or DIFC Innovation registration and one desk for 12 months. Excludes unquoted fees, VAT, visa issuance and other premises. No conditional discounts applied. Budget filters exclude historical and quote-only prices. A null visa maximum needs authority confirmation.',
  }, 'free_zones');
}

const BANK_FIELDS = [
  'id','name','tier','type','onboarding_speed_label','min_balance_aed','relationship_balance_aed',
  'min_balance_note','monthly_fee_aed','monthly_fee_scope','pricing_note','pricing_verified_as_of',
  'fall_below_fee_aed','source_urls','pricing_status',
];

function recommendBanks(args) {
  const high = args.is_high_risk || ['crypto','forex','jewelry','used_cars','msb'].includes(args.industry);
  const rows = [];
  for (const bank of banks.banks) {
    if (bank.type === 'digital_retail' || (args.tier && args.tier !== bank.tier)) continue;
    const balance = Math.max(bank.min_balance_aed ?? Infinity, bank.relationship_balance_aed ?? 0);
    if (args.budget_min_balance_aed != null && balance > args.budget_min_balance_aed) continue;
    const days = bank.onboarding_days_min ?? 14;
    rows.push({bank, score: args.speed_priority ? days * 5000 : days * 1000 + balance});
  }
  const selected = rows.sort((a,b) => a.score - b.score).slice(0, args.limit)
    .map(({bank}) => pick(bank, [...BANK_FIELDS, 'onboarding_days_min','onboarding_days_max',
      'onboarding_note','crypto_friendly','crypto_status_note','notes']));
  const warnings = ['Ranking uses recorded onboarding and balance estimates. Legacy founder reports are not current bank commitments. Confirm the exact account plan, monthly fees, minimum balance and eligibility before applying.'];
  if (high) warnings.unshift('High-risk industry onboarding is bank-, licence- and applicant-specific. Zand publishes institutional digital-asset custody services, but this does not guarantee acceptance of every crypto business. Confirm your activity with the bank and prepare source-of-funds documentation.');
  return ok({count: selected.length, banks: selected, warnings, filters: {...args, is_high_risk: high}}, 'banking');
}

const annualMedians = row => [row.new_aed, row.renewal_aed].sort((a,b) => a - b);
const RENT_FIELDS = ['median_month','estimate_basis','citywide_basis','citywide_1br_average_aed','yoy_growth_note','h1_2026_trend_note'];

// The Python tool rounds individual monthly components to whole AED, ties to even.
function roundAed(value) {
  const lower = Math.floor(value);
  return value - lower === 0.5 && lower % 2 === 0 ? lower : Math.round(value);
}

function livingOverview() {
  const {rents, utilities, groceries, transport, schooling} = living;
  const marina = rents.areas['Dubai Marina'];
  const passes = transport.nol.monthly_pass_aed;
  const housingPct = utilities.housing_fee.residential_pct_of_annual_rent;
  function sample(unit, household, pass) {
    const annual = annualMedians(marina[unit]);
    const rent = annual.map(amount => roundAed(amount / 12));
    const housing = annual.map(amount => roundAed(amount * housingPct / 1200));
    const bills = utilities.typical_monthly_bill_aed[unit];
    const food = groceries.monthly_aed[household];
    const fare = passes[pass];
    return {
      rent_aed: rent, housing_fee_aed: housing, utilities_aed: bills, groceries_aed: food,
      transport_aed: fare, total_monthly_aed: rent.map((value,i) => value + housing[i] + bills[i] + food[i] + fare),
    };
  }
  return ok({
    ...pick(living,['currency','inflation_context','health_insurance']),
    rents: {
      ...pick(rents, RENT_FIELDS),
      areas_covered: Object.keys(rents.areas).sort(),
      source_urls: [...rents.source_urls, ...Object.values(marina).map(row => row.source_url)],
    },
    utilities: pick(utilities,['typical_monthly_bill_aed','housing_fee']),
    groceries: pick(groceries,['monthly_aed','estimate_basis','source_urls']),
    transport: {
      nol_monthly_pass_aed: passes, salik_peak_toll_aed: transport.salik.peak_toll_aed,
      salik_off_peak_toll_aed: transport.salik.off_peak_toll_aed,
    },
    schooling: pick(schooling, ['sample_note','source_urls','british_curriculum_annual_aed']),
    sample_monthly_budget_aed: {
      single: sample('studio','single','one_zone'),
      couple: sample('1BR','couple','two_adjacent'),
      family_of_four: sample('2BR','family_of_four','all_zones'),
    },
    budget_note: 'Illustrations for Dubai Marina studios, one- and two-bedroom apartments using November 2026 new and renewal medians. Includes 5% housing fee, electricity and water estimates, groceries and one 30-day nol pass per household. Excludes other riders, sewerage, separate cooling, school, healthcare and discretionary costs.',
  }, 'cost_of_living');
}

function executeReference(name, input = {}) {
  const tool = TOOLS.find(t => t.name === name);
  if (!tool) throw new Error(`Unknown tool: ${name}`);
  const a = normalizeArgs(tool, input);
  switch (name) {
    case 'about': return ok({name: 'MCP Dubai', version: VERSION, source_package_version: '0.6.0', tools: TOOLS.length, domains: Object.keys(PACKS), repository: 'https://github.com/mahdi-salmanzade/MCP-Dubai', scope: 'Public business reference edition. The Python project has additional live API and business tools not included here.', limitations: DISCLAIMER});
    case 'list_features': return ok({features: Object.keys(PACKS).map(name => ({name, tools: TOOLS.filter(t => t.feature === name).map(t => t.name)}))});
    case 'get_knowledge_status': return ok({domains: Object.keys(PACKS).map(knowledge), note: 'Targeted refresh dates are distinct from complete review dates. No live re-verification is performed during a tool call.'});
    case 'open_dubai_explorer': return ok({title: 'MCP Dubai', tools: TOOLS.length, domains: Object.keys(PACKS), snapshot: true});
    case 'search_dubai_knowledge': return search(a);

    case 'list_free_zones': return ok({
      count: zones.free_zones.length,
      free_zones: zones.free_zones.map(zoneSummary),
      freezone_to_mainland: zones.freezone_to_mainland,
      developments_2026: zones.developments_2026,
    }, 'free_zones');
    case 'free_zone_details': return ok(withPromotionStatus(lookup(zones.free_zones,a.free_zone_id,'free_zone_id')), 'free_zones');
    case 'list_offshore': return ok({count: zones.offshore.length, offshore: zones.offshore}, 'free_zones');
    case 'compare_free_zones': return compareZones(a);
    case 'list_banks': return ok({
      count: banks.banks.length,
      banks: banks.banks.map(bank => pick(bank, BANK_FIELDS)),
      ...pick(banks,['process_summary','payment_gateways','open_finance','recent_entrants_2026','regulators']),
    }, 'banking');
    case 'bank_details': return ok(lookup(banks.banks,a.bank_id,'bank_id'),'banking');
    case 'bank_recommendation': return recommendBanks(a);
    case 'list_visa_types': return ok({
      count: visas.visas.length,
      visas: visas.visas.map(v=>pick(v,['id','name','track','duration_label','source_urls'])),
      upcoming: visas.upcoming, myth_busters: visas.myth_busters,
    }, 'visas');
    case 'visa_details': {
      const route = lookup(visas.visas,a.visa_id,'visa_id');
      return ok(route.track === 'tourist' ? route : {...route, dubai_medical_fitness: visas.dubai_medical_fitness}, 'visas');
    }
    case 'cost_of_living_overview': return livingOverview();
    case 'rent_estimate': {
      const rents = living.rents;
      const area = Object.keys(rents.areas).find(k=>k.toLowerCase()===a.area.trim().toLowerCase());
      if (!area) throw new Error(`Unknown area '${a.area}'. Valid areas: ${Object.keys(rents.areas).join(', ')}`);
      const medians = rents.areas[area][a.bedrooms];
      if (!medians) throw new Error(`No ${a.bedrooms} data for ${area}.`);
      return ok({
        area, bedrooms: a.bedrooms, annual_rent_aed: annualMedians(medians), unit: 'annual_aed',
        new_contract_median_aed: medians.new_aed, renewal_median_aed: medians.renewal_aed,
        ...pick(rents, RENT_FIELDS), source_urls: [medians.source_url, ...rents.source_urls],
      }, 'cost_of_living');
    }
    case 'grocery_estimate': {
      const food = living.groceries;
      return ok({
        household_size: a.household_size, monthly_aed: food.monthly_aed[a.household_size],
        weekly_aed: food.weekly_aed[a.household_size],
        branded_imported_monthly_aed: a.household_size === 'single' ? food.monthly_aed.single_branded_imported ?? null : null,
        ...pick(food,['estimate_basis','staples_as_of','staples_basis','staples_aed','chain_price_tiers','source_urls']),
      }, 'cost_of_living');
    }
    case 'school_fee_estimate': {
      const school = living.schooling;
      const fees = school.british_curriculum_annual_aed;
      return ok({
        stage: a.stage, curriculum: school.curriculum ?? 'british',
        annual_fee_aed: fees[a.stage==='secondary'?'secondary':'foundation_primary'],
        overall_range_aed: fees.overall_range, ultra_premium_up_to_aed: fees.ultra_premium_up_to_aed,
        ...pick(school,['sample_note','fee_freeze_2026_27','fee_increase_cap_rule','other_curricula_note','source_urls']),
      }, 'cost_of_living');
    }
    case 'setup_timeline_estimate': return ok(founder.timelines,'founder_essentials');
    case 'common_founder_mistakes': {
      const mistakes=founder.common_mistakes.filter(m=>!a.category || String(m.title+' '+m.id).toLowerCase().includes(a.category.toLowerCase()));
      return ok({count:mistakes.length,mistakes},'founder_essentials');
    }
  }
  throw new Error(`Tool '${name}' has no implementation.`);
}
