import assert from 'node:assert/strict';
import test from 'node:test';
import {build} from 'esbuild';
import {toolCases} from './fixtures.mjs';

// Exercise the same browser-compatible module used in the Worker and explorer.
const source = await build({
  entryPoints: ['src/tools.js'], bundle: true, write: false, platform: 'browser',
  target: 'es2022', format: 'esm',
});
const {execute, TOOLS} = await import(
  'data:text/javascript;base64,' + Buffer.from(source.outputFiles[0].text).toString('base64')
);
const call = (name, input) => execute(name, input).data;
const zones = (budget_aed, visa_count) => call('compare_free_zones', {
  budget_aed, visa_count, limit: 50,
}).free_zones;

test('Public reference tools use all five reviewed packs with compatible input contracts', () => {
  assert.deepEqual(TOOLS.map(t => t.name).sort(), toolCases.map(t => t.name).sort());
  assert.equal(call('about').source_package_version, '0.6.0');
  const {domains} = call('get_knowledge_status');
  assert.equal(domains.length, 5);
  for (const pack of domains) {
    assert.equal(pack.knowledge_date, '2026-12-29');
    assert.equal(pack.full_review_date, pack.knowledge_date);
    assert.ok(pack.verify_at.startsWith('https://'));
  }
  const timeline = call('setup_timeline_estimate');
  assert.match(timeline.basis, /planning estimates/);
  assert.equal(call('common_founder_mistakes').count, 10);
});

test('Budget matching uses package subtotals, quota tiers and known premises costs', () => {
  assert.deepEqual(zones(12500, 1), []);
  assert.deepEqual(zones(25000, 2).filter(z => z.visa_quota_max != null)
    .map(z => [z.id, z.known_first_year_subtotal_aed]), [['meydan',16200],['dso_dtec',18000]]);
  const fixed = zones(24200, 3).find(z => z.id === 'dso_dtec');
  assert.equal(fixed.package, 'Fixed desk');
  assert.equal(fixed.visa_quota_max, 3);
  assert.ok(fixed.restrictions.some(r => r.includes('36 hours')));
  assert.equal(zones(27910, 1).some(z => z.id === 'difc_innovation'), false);
  const innovation = zones(27911, 1).find(z => z.id === 'difc_innovation');
  assert.equal(innovation.initial_license_aed, 5509);
  assert.equal(innovation.license_scope.first_year_usd.registration, 100);
  assert.equal(innovation.known_first_year_subtotal_aed, 27911);
  assert.equal(zones(100000, 5).some(z => z.id === 'difc_innovation'), false);
  assert.equal(zones(43780, 3).find(z => z.id === 'dmcc').package, 'Jump Start');
});

test('A missing visa limit or price stays unknown', () => {
  const all = zones(null, 7);
  assert.equal(all.some(z => z.id === 'meydan'), false);
  const historical = all.find(z => z.id === 'ifza');
  assert.equal(historical.price_requires_quote, true);
  assert.equal(historical.known_first_year_subtotal_aed, null);
  assert.equal(historical.visa_quota_max, null);
  assert.equal(zones(100000, 1).some(z => z.id === 'ifza'), false);
  assert.equal(zones(100000, 1).find(z => z.id === 'dhcc').visa_quota_max, null);
});

test('Bank balance filters consider relationship terms and exclude unknown amounts', () => {
  const accounts = amount => call('bank_recommendation', {
    budget_min_balance_aed: amount, limit: 20,
  }).banks;
  assert.equal(accounts(20000).some(b => b.id === 'hsbc'), false);
  assert.equal(accounts(100000).find(b => b.id === 'hsbc').relationship_balance_aed, 100000);
  assert.ok(accounts(100000).every(b => b.min_balance_aed !== null));
  assert.equal(accounts(null).some(b => b.id === 'liv'), false);
});

test('Rental medians retain direction and sample budgets include housing fees', () => {
  const rent = call('rent_estimate', {area:'Dubai Marina', bedrooms:'studio'});
  assert.equal(rent.median_month, '2026-11');
  assert.equal(rent.new_contract_median_aed, 62000);
  assert.equal(rent.renewal_median_aed, 56350);
  assert.deepEqual(rent.annual_rent_aed, [56350, 62000]);
  const sample = call('cost_of_living_overview').sample_monthly_budget_aed;
  assert.deepEqual(sample.single.housing_fee_aed, [235, 258]);
  assert.deepEqual(sample.single.total_monthly_aed, [6304, 7815]);
  assert.deepEqual(sample.family_of_four.total_monthly_aed, [14482, 18374]);
  assert.equal(call('grocery_estimate').branded_imported_monthly_aed, null);
  assert.ok(call('school_fee_estimate').sample_note);
});

test('Visa details distinguish residence screening from tourist visits', () => {
  const types = call('list_visa_types');
  assert.equal(types.count, 16);
  assert.ok(types.visas.some(v => v.id === 'green_investor_partner'));
  assert.ok(call('visa_details', {visa_id:'employment'}).dubai_medical_fitness);
  assert.equal(call('visa_details', {visa_id:'tourist_30'}).dubai_medical_fitness, undefined);
});
