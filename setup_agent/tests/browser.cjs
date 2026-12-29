// Run with Playwright and Chrome. Supply an optional live URL as the first argument.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const base = process.argv[2] || 'http://127.0.0.1:8766';
(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    page.setDefaultTimeout(20000);
    const click = (selector) => page.locator(selector).click();
    const visible = (selector) => page.locator(selector).waitFor({ state: 'visible' });
    const button = (action) => click(`[data-action="${action}"]:visible`);
    const checkWidth = async () =>
      assert(
        await page.evaluate(
          () =>
            document.body.scrollWidth <= innerWidth &&
            [...document.querySelectorAll('dialog[open], dialog[open] .letter')].every(
              (d) => d.scrollWidth <= d.clientWidth,
            ),
        ),
      );
    const downloaded = async (action) => {
      const [file] = await Promise.all([page.waitForEvent('download'), button(action)]);
      return require('node:fs').readFileSync(await file.path(), 'utf8');
    };
    const generate = async () => {
      const [response] = await Promise.all([
        page.waitForResponse((r) => new URL(r.url()).pathname === '/api/plan'),
        click('#details .primary'),
      ]);
      assert(response.ok(), 'Plan request failed');
      await page.locator('dialog').waitFor({ state: 'hidden' });
      await visible('#reportTitle:focus');
      return response.json();
    };
    const checkTrace = async (plan) => {
      await page.locator('details:has(.log) summary').press('Enter');
      await visible('.log');
      assert.deepEqual(
        await page.locator('.log code').allTextContents(),
        plan.trace.map((entry) => entry.tool),
      );
      await checkWidth();
    };
    const switchTab = async (move, key, tab) => {
      await page.keyboard.press(move);
      await page.keyboard.press(key);
      assert(
        await page.locator(`[data-tab="${tab}"][aria-pressed="true"]:focus`).isVisible(),
        `Expected focus on selected ${tab} button`,
      );
      await checkWidth();
    };
    for (const width of [1440, 390, 320]) {
      await page.setViewportSize({ width, height: width > 800 ? 900 : 780 });
      await page.goto(base, { waitUntil: 'domcontentloaded' });
      await checkWidth();
      const draftIdea = 'A design studio with a small team';
      await page.fill('#idea', draftIdea);
      await click('[data-example="1"]');
      await visible('#details');
      await page.keyboard.press('Escape');
      assert.equal(await page.inputValue('#idea'), draftIdea);
      await click('[data-example="0"]');
      await visible('#details');
      assert.equal(await page.inputValue('[name="visa_count"]'), '2');
      assert(await page.isChecked('[value="licence"]'));
      await checkWidth();
      const original = await generate();
      assert.equal(await page.locator('.match').count(), 2);
      assert((await page.locator('#scenario').boundingBox()).y < page.viewportSize().height);
      await click('#scenario');
      await visible('#details .revised input[name="visa_count"]');
      assert.equal(await page.inputValue('[name="visa_count"]'), '7');
      await page.keyboard.press('Escape');
      await checkTrace(original);
      await page.locator('.match summary').first().press('Space');
      const lead = page.locator('.match[open]');
      assert.equal(await lead.locator('a').getAttribute('href'), original.matches[0].url);
      assert((await lead.locator('summary').innerText()).includes(original.matches[0].price_date));
      await button('quote');
      await visible('#letter[lang="en"][dir="ltr"]');
      await button('arabic');
      await visible('#letter[lang="ar"][dir="rtl"]');
      await visible('[data-action="arabic"]:focus');
      await page.keyboard.press('Tab');
      await visible('#letter:focus');
      await checkWidth();
      const draft = await page.textContent('#letter');
      assert.match(draft, /\p{Script=Arabic}/u);
      assert.equal((await downloaded('save-letter')).replace(/^\uFEFF/, ''), draft);
      await button('close');
      await click('#change');
      await page.keyboard.type('What if we need seven visas instead?');
      await page.keyboard.press('Enter');
      await visible('#details');
      assert.equal(await page.inputValue('[name="visa_count"]'), '7');
      assert.equal(await page.inputValue('[name="budget_aed"]'), '25000');
      assert.equal(await page.inputValue('[name="industry"]'), 'saas');
      const revised = await generate();
      await visible('.comparison .empty');
      assert.equal(await page.locator('.match').count(), 0);
      assert(!(await page.locator('.advice').isVisible()));
      assert.match(await page.innerText('.empty'), /cannot confirm capacity for 7 visas/);
      assert.match(await page.innerText('#scenario'), /6 visas/);
      await checkTrace(revised);
      assert(revised.trace.filter((entry) => entry.tool === 'compare_free_zones').length >= 2);
      await button('export');
      const brief = await downloaded('save');
      assert(
        brief.includes('7 visas') &&
          brief.includes('compare_free_zones') &&
          brief.includes('UNSENT'),
      );
      await button('undo');
      await page.locator('.match').first().waitFor();
      assert.equal(await page.locator('.match').count(), original.matches.length);
      assert.equal(await page.locator('[data-action="undo"]').count(), 0);
      await button('history');
      assert.equal(await page.locator('.item').count(), 2);
      assert.equal(await page.locator('#restoreHistory').count(), 0);
      assert.equal(await page.locator('[data-history="0"]').getAttribute('aria-current'), 'true');
      await button('clear');
      await visible('#restoreHistory:focus');
      await page.keyboard.press('Enter');
      assert.equal(await page.locator('.item').count(), 2);
      await click('[data-history="1"]');
      await page.locator('dialog').waitFor({ state: 'hidden' });
      await visible('.comparison .empty');
      await button('new');
      await visible('#idea:focus');
      await button('connect');
      await page.focus('[data-tab="codex"][aria-pressed="true"]');
      await checkWidth();
      await switchTab('Tab', 'Enter', 'local');
      await switchTab('Tab', 'Space', 'other');
      assert.equal(await page.textContent('#mcpEndpoint'), new URL('/mcp', page.url()).href);
      await button('test');
      await page
        .locator('#mcpStatus')
        .filter({ hasText: /^Online\b/ })
        .waitFor();
      await checkWidth();
      await page.focus('[data-tab="other"]');
      await switchTab('Shift+Tab', 'Enter', 'local');
      await page.keyboard.press('Escape');
      await visible('[data-action="connect"]:focus');
      console.log(width + 'px · form, evidence, 2 → 7 visas, downloads, history, MCP passed');
    }
    await click('#idea');
    await page.keyboard.type('I want a software startup with 35000 AED and two visas.');
    await page.press('#idea', 'Shift+Enter');
    assert((await page.inputValue('#idea')).includes('\n'));
    await page.press('#idea', 'Enter');
    await visible('#details');
    assert.equal(await page.locator('input[name=budget_scope]:checked').count(), 0);
    const activity = 'Software'.repeat(17) + 'SaaS';
    await page.fill('[name=activity]', activity);
    await page.locator('.choice label').last().click();
    await page.check('input[name=needs_local_trade]');
    const mainland = await generate();
    assert.equal(mainland.route, 'mainland_or_eligible_free_zone');
    assert.equal(await page.textContent('.advice h2'), mainland.route_label);
    assert.equal(await page.textContent('#reportTitle'), activity);
    await checkWidth();
    await button('quote');
    assert((await page.textContent('#letter')).includes(activity));
    await checkWidth();
    await button('close');
    await button('history');
    assert((await page.textContent('[data-history="0"]')).includes(activity));
    await checkWidth();
    await button('clear');
    assert.equal(await page.locator('[data-history]').count(), 0);
    await page.reload();
    await button('history');
    await visible('dialog[open]');
    assert.equal(await page.locator('[data-history]').count(), 0);
    assert.deepEqual(errors, []);
    console.log(
      'Ambiguous budget, mainland route, long content, history clearing and page error checks passed',
    );
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
