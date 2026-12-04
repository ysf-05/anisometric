/* Synthetic-only local browser regression. Never point this script at a real pilot. */
const { chromium } = require(process.env.CURATION_TEST_NODE_MODULES + '/playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const [url, output] = process.argv.slice(2);
const passed = [];
(async () => {
  const browser = await chromium.launch({channel: 'chrome', headless: true});
  const context = await browser.newContext({viewport: {width: 1350, height: 1000}});
  const page = await context.newPage();
  const failures = [], requests = [];
  page.on('pageerror', error => failures.push(error.message));
  page.on('request', req => requests.push(req.url()));
  const ready = async () => { await page.waitForFunction(() => document.querySelector('#queue').options.length === 20 && !document.querySelector('#save').disabled); };
  const click = async id => { await page.locator('#' + id).click(); await ready(); };
  const field = name => page.locator('[name="' + name + '"]');
  const check = async (name, fn) => { await fn(); passed.push(name); console.log('Passed: ' + name); };
  await page.goto(url); await ready();
  assert.match(await page.locator('#reported').textContent(), /SYNTHETIC TEST ONLY/); // Mandatory safety gate.
  await check('prepared briefs are escaped and never prefill or confirm decisions; stylesheet loads', async () => {
    assert.equal(await page.locator('#review-brief').isVisible(), true);
    assert.match(await page.locator('#review-brief').textContent(), /SYNTHETIC provisional assessment/);
    assert.equal(await page.locator('#review-brief img, #review-brief a').count(), 0);
    assert.equal(await field('verified_formula').inputValue(), '');
    assert.equal(await field('decision').inputValue(), 'pending');
    assert.equal(await field('criterion-original_measurement').inputValue(), 'unknown');
    assert.equal(await page.locator('#attest').isChecked(), false);
    const summary = JSON.parse(await page.locator('#summary').textContent());
    assert.equal(summary.human_adjudicated, 0); assert.equal(summary.drafts, 0); assert.equal(summary.audit_events, 0);
    assert.equal(await page.evaluate(() => getComputedStyle(document.querySelector('main')).display), 'grid');
  });
  await check('first20, explicit missing metadata, safe source links and escaped text', async () => {
    assert.equal(await page.locator('#queue option').count(), 20);
    assert.match(await page.locator('#progress').textContent(), /0\/20/);
    assert.match(await page.locator('#reported').textContent(), /Unavailable/);
    assert.match(await page.locator('#reported').textContent(), /SYNTHETIC EXTRACTION NOTES/);
    assert.equal(await page.locator('img').count(), 0);
    const link = page.locator('#source a'); assert.equal(await link.getAttribute('href'), 'https://doi.org/10.1234/synthetic-test');
    assert.equal(await link.getAttribute('target'), '_blank'); assert.match(await link.getAttribute('rel'), /noreferrer/);
  });
  await check('copy remains provisional and draft survives navigation and reload', async () => {
    await click('copy-source');
    assert.equal(await field('verified_formula').inputValue(), 'NaCl');
    assert.equal(await field('criterion-original_measurement').inputValue(), 'unknown');
    assert.equal(await field('original_measurement_doi').inputValue(), '');
    await field('reviewer').fill('SYNTHETIC BROWSER ROLE'); await field('reason').fill('Synthetic unfinished draft');
    await click('next'); await click('previous');
    assert.equal(await field('reason').inputValue(), 'Synthetic unfinished draft');
    await page.reload(); await ready(); assert.equal(await field('reason').inputValue(), 'Synthetic unfinished draft');
    assert.match(await page.locator('#progress').textContent(), /0\/20/);
  });
  await check('explicit human action and confirmed cutoff gate eligible decisions', async () => {
    await field('decision').selectOption('eligible'); await click('submit');
    assert.match(await page.locator('#error').textContent(), /attestation/);
    for (const key of ['formula_association','original_measurement','after_cutoff','comparability','provenance','permissions','source_access']) await field('criterion-' + key).selectOption('yes');
    await field('duplicate_status').selectOption('distinct'); await field('source_locations').fill('Synthetic experimental section');
    await field('original_measurement_doi').fill('10.1234/synthetic-test'); await field('first_reported_date').fill('2020');
    await page.locator('#attest').check(); await click('submit'); assert.match(await page.locator('#error').textContent(), /cutoff_unconfirmed/);
    await page.locator('#setup').evaluate(n => { n.open = true; }); await page.locator('#setup-reviewer').fill('SYNTHETIC BROWSER ROLE'); await page.locator('#cutoff-ack').check(); await click('configure');
    await page.locator('#attest').check(); await click('submit');
    assert.match(await page.locator('#record-state').textContent(), /eligible/); assert.match(await page.locator('#progress').textContent(), /1\/20/);
    assert.equal(await page.locator('#attest').isChecked(), false);
  });
  await check('late timer response cannot overwrite newly navigated record', async () => {
    await page.clock.install();
    let release, observed;
    const gate = new Promise(resolve => { release = resolve; });
    const seen = new Promise(resolve => { observed = resolve; });
    await page.route('**/api/record/*/time', async route => {
      if (route.request().postDataJSON().action === 'heartbeat') {
        observed(); await gate;
        await route.fulfill({json: {active: 1, total: 99999, reported: 0}});
      } else await route.continue();
    });
    await click('time-start'); await page.clock.fastForward(10001); await seen;
    await click('next'); release(); await page.waitForTimeout(100);
    assert.match(await page.locator('#record-title').textContent(), /record 2 of 20/);
    assert.doesNotMatch(await page.locator('#timer').textContent(), /99999/);
    assert.match(await page.locator('#timer').textContent(), /Paused/);
    await page.unroute('**/api/record/*/time');
  });
  await check('concurrent-tab stale save is rejected without replacing saved content', async () => {
    const path = await page.evaluate(() => '/api/record/' + document.querySelector('#queue').value + '/draft');
    await page.evaluate(async path => {
      const token = document.querySelector('meta[name="curation-token"]').content;
      const headers = {'X-Curation-Token': token};
      const record = await (await fetch(path.replace('/draft',''), {headers})).json();
      await fetch(path, {method:'POST', headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({expected_version:record.review.version,data:{...record.review.data,reason:'SYNTHETIC OTHER TAB'}})});
    }, path);
    await field('reason').fill('SYNTHETIC STALE CONTENT'); await click('save');
    assert.match(await page.locator('#error').textContent(), /stale_review/);
    page.once('dialog', dialog => dialog.accept()); await click('reload');
    assert.equal(await field('reason').inputValue(), 'SYNTHETIC OTHER TAB');
  });
  await check('duplicate exclusion, blocked access, separate off-tool time and local export', async () => {
    await field('reviewer').fill('SYNTHETIC BROWSER ROLE'); await field('decision').selectOption('excluded');
    await field('duplicate_status').selectOption('duplicate'); const first = await page.locator('#queue option').first().getAttribute('value'); await field('duplicate_of').selectOption(first);
    await field('source_locations').fill('Synthetic duplicate evidence'); await field('reason').fill('Synthetic same measurement');
    await page.locator('#attest').check(); await click('submit'); assert.match(await page.locator('#progress').textContent(), /2\/20/);
    await click('next'); await field('reviewer').fill('SYNTHETIC BROWSER ROLE'); await field('decision').selectOption('access_blocked'); await field('source_locations').fill('Synthetic failed access route'); await field('reason').fill('Synthetic access unresolved');
    await page.locator('#offtool-minutes').fill('2'); await page.locator('#offtool-reason').fill('Synthetic source access effort'); await click('time-report');
    await page.locator('#attest').check(); await click('submit'); assert.match(await page.locator('#progress').textContent(), /3\/20/);
    const summary = JSON.parse(await page.locator('#summary').textContent()); assert.equal(summary.initial20_report, null); assert.equal(summary.human_reported_off_tool_seconds, 120);
    await click('export-local'); assert.match(await page.locator('#save-status').textContent(), /Private ignored export/);
  });
  await check('mobile layout and local-only network', async () => {
    await page.setViewportSize({width: 390, height: 844});
    const overflow = await page.evaluate(() => [...document.querySelectorAll('body *')].filter(n => n.getBoundingClientRect().right > innerWidth + 1).map(n => ({tag:n.tagName,id:n.id,width:n.getBoundingClientRect().width,right:n.getBoundingClientRect().right})));
    assert.deepEqual(overflow, []);
    assert.equal(requests.every(request => request.startsWith(url)), true); assert.deepEqual(failures, []);
    await page.screenshot({path: output + '/synthetic-mobile.png', fullPage: true});
  });
  fs.writeFileSync(output + '/browser.json', JSON.stringify({passed: true, synthetic_only: true, checks: passed, browser: await browser.version(), page_errors: failures, no_external_requests: true}, null, 2) + '\n');
  await browser.close();
})().catch(error => { console.error(error); process.exit(1); });
