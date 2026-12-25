// Click through the real dashboard in Chromium and stop at the first thing that does not work.
// Called by tools/browser_check.py, which starts the server and writes the plan; not run on its own.
// Usage: node tools/browser_check.js <plan.json>
// Prints "ok <what was checked>" for each check; on a failure prints "FAILED: <plain words>" and exits 1.
// Prints "a11y <facts>" for each page it reads for accessibility (decisions 0201, 0204); browser_check.py judges them.
const fs = require('fs');
const { chromium } = require('playwright');
const { readA11y, readKeyboard, readZoomed, readForced, hasForcedParts, sentScript } = require('./browser_a11y');

class Failed extends Error {}
function expect(condition, message) { if (!condition) throw new Failed(message); }

(async () => {
  const plan = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const base = plan.base.replace(/\/$/, '');
  const browser = await chromium.launch(plan.executablePath ? { executablePath: plan.executablePath } : {});
  const page = await browser.newPage({ locale: plan.locale, timezoneId: plan.timezone });
  page.setDefaultTimeout(10000);
  const problems = [];  // browser console errors and refused requests, reported together at the end
  let refusalExpected = false;  // set around the one save that is meant to be refused
  let revisiting = false;  // opening earlier pages again for accessibility: one deleted since may answer 404
  const expected = (text) => (refusalExpected && /\b422\b/.test(text)) || (revisiting && /\b404\b/.test(text));
  page.on('console', (msg) => {
    if (msg.type() === 'error' && !expected(msg.text())) problems.push(`console error on ${page.url()}: ${msg.text()}`);
  });
  // Content-Security-Policy (decision 0139): any refused script, style or request is a failure, named as such.
  await page.exposeFunction('reportCspViolation', (what) => problems.push(`Content-Security-Policy refused ${what} on ${page.url()}`));
  await page.addInitScript(() => {
    document.addEventListener('securitypolicyviolation', (e) => {
      window.reportCspViolation(`${e.violatedDirective} for ${e.blockedURI || 'inline code'}`);
    });
  });
  page.on('console', (msg) => {
    if (/Refused to|Content Security Policy/i.test(msg.text())) problems.push(`Content-Security-Policy message on ${page.url()}: ${msg.text()}`);
  });
  // Messages after a form is sent (decision 0204): each page reports its messages and where the keyboard is as it
  // finishes loading; the report is kept only when that page came from a form being sent (a POST, or its redirect).
  let sending = false;
  page.on('request', (request) => {
    if (!request.isNavigationRequest() || request.frame() !== page.mainFrame()) return;
    if (request.method() === 'POST') sending = true;
    else if (!request.redirectedFrom()) sending = false;
  });
  await page.exposeFunction('reportSent', (json) => {
    if (!sending) return;
    sending = false;
    const url = new URL(page.url());
    console.log('a11y ' + JSON.stringify({ path: `${url.pathname}${url.search} (after a form was sent)`, sent: JSON.parse(json) }));
  });
  await page.addInitScript(sentScript);
  page.on('pageerror', (error) => problems.push(`script error on ${page.url()}: ${error.message}`));
  page.on('response', (response) => {
    if (response.status() >= 400 && !expected(String(response.status()))) {
      problems.push(`${response.request().method()} ${response.url().replace(base, '')} answered ${response.status()}`);
    }
  });
  const ok = (what) => console.log('ok ' + what);
  // Accessibility (decision 0201): every page this run opens is read once, as it was opened (the setup pages) or
  // opened again by its address at the end of the 320px sweep, in the light and the dark colour scheme.
  const visited = [];
  page.on('request', (request) => {  // pages opened by address or link; a page shown after a form is sent is not
    if (!request.isNavigationRequest() || request.method() !== 'GET' || request.frame() !== page.mainFrame()) return;
    if (!request.url().startsWith(base)) return;
    const url = new URL(request.url());
    visited.push(url.pathname + url.search);
  });
  const a11yRead = new Set();
  const forcedRead = new Set();
  const forced = async (path) => {
    forcedRead.add(path);
    console.log('a11y ' + JSON.stringify(await readForced(page, path)));
  };
  const a11y = async (path) => {
    if (a11yRead.has(path)) return;
    a11yRead.add(path);
    console.log('a11y ' + JSON.stringify(await readA11y(page, path)));
    // Forced colours (decision 0204) on pages with charts, calendars, toggles or Show, at most 30 a run.
    if (forcedRead.size < 30 && await hasForcedParts(page)) await forced(path);
  };
  // Tab through every control on the page as it is now (decision 0204): order, reach and no trap.
  const keys = async (label) => console.log('a11y ' + JSON.stringify(await readKeyboard(page, `${label} (Tab order)`)));
  const goto = async (path) => {
    const response = await page.goto(base + path);
    expect(response && response.ok(), `Opening ${path} answered ${response ? response.status() : 'nothing'}.`);
    const policy = response.headers()['content-security-policy'] || '';
    expect(policy.includes("script-src 'self'") && !policy.includes("script-src 'self' 'unsafe"),
           `${path} was sent without the strict Content-Security-Policy.`);
  };
  const submit = async (selector) => {
    const [response] = await Promise.all([page.waitForNavigation(), page.click(selector)]);
    expect(response && response.ok(), `Saving the form at ${page.url()} answered ${response ? response.status() : 'nothing'}.`);
    const refused = await page.locator('.problem').allTextContents();
    expect(!refused.length, `The form at ${page.url()} was not saved: ${refused.join(' ').trim()}`);
  };
  const html = () => page.content();
  // A record's page reads first (decision 0148): Edit opens its form, and a form value is read from the edit view.
  const editRecord = async () => {
    await Promise.all([page.waitForNavigation(), page.click('#edit-record')]);
    expect(await page.locator('#record-form').count() === 1, `Edit on ${page.url()} should open the form; it did not.`);
  };
  const formValue = (selector) => page.evaluate(async ([address, wanted]) => {  // fetched, so this page stays as it is
    const reply = await fetch(address, { credentials: 'same-origin' });
    const field = new DOMParser().parseFromString(await reply.text(), 'text/html').querySelector(wanted);
    return field ? field.value : null;
  }, [new URL(page.url()).pathname + '?mode=edit', selector]);
  const text = (selector) => page.locator(selector).innerText();

  async function steps(list) {  // the wizard's steps, written by make_screenshots.wizard_steps
    for (const step of list) {
      if (step.goto) { await goto(step.goto); await a11y(step.goto); }
      if (step.fill) await page.fill(step.fill, String(step.value));
      if (step.select) await page.selectOption(step.select, String(step.value));
      if (step.check) await page.setChecked(step.check, step.value !== false);
      if (step.click) await page.click(step.click);
    }
  }

  async function checkHomeSetup() {  // Set up my home (decision 0103): rooms, a spot inside one, a connection, with the keyboard
    const card = (name) => page.locator(`section.room:has(h3:text-is("${name}"))`);
    for (const name of ['Check room A', 'Check room B']) {
      await page.focus('#new-room');
      await page.keyboard.type(name);
      await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
      expect(await card(name).count() === 1, `Adding the room "${name}" should show its card; it did not.`);
    }
    await card('Check room A').locator('summary', { hasText: 'Add a storage spot' }).click();
    await card('Check room A').locator('input[name=name]').first().fill('Check shelf');
    await submit(`section.room:has(h3:text-is("Check room A")) button:text-is("Add storage spot")`);
    expect((await card('Check room A').innerText()).includes('Check shelf'), 'The new storage spot should show inside its room.');
    const join = async () => {
      await card('Check room A').locator('summary', { hasText: 'Connect Check room A' }).click();
      const select = card('Check room A').locator('select[name=connects_to]');
      const value = await select.locator('option', { hasText: 'Check room B' }).getAttribute('value');
      await select.selectOption(value);
      await Promise.all([page.waitForNavigation(), card('Check room A').locator('button:text-is("Add connection")').click()]);
    };
    await join();
    expect((await card('Check room B').innerText()).includes('Check room A'), 'A connection should show on both rooms.');
    refusalExpected = true;  // the same two rooms again is refused, in words
    await join();
    refusalExpected = false;
    const refused = (await page.locator('.problem').allTextContents()).join(' ');
    expect(refused.includes('already joined'), `Connecting the same two rooms twice should be refused; the page said "${refused}".`);
    await page.goto(base + '/set-up-home?welcome=1');
    await card('Check room A').locator('summary', { hasText: 'Rename, move or delete Check shelf' }).click();
    await submit(`section.room:has(h3:text-is("Check room A")) button:text-is("Delete Check shelf")`);
    await card('Check room A').locator('summary', { hasText: 'Rename, move or delete Check room A' }).click();
    await submit(`section.room:has(h3:text-is("Check room A")) button:text-is("Delete Check room A")`);
    expect(await card('Check room A').count() === 0, 'A deleted room should leave the page.');
    expect(!(await card('Check room B').innerText()).includes('Check room A'), "A deleted room's connections should go with it.");
    await card('Check room B').locator('summary', { hasText: 'Rename, move or delete Check room B' }).click();
    await submit(`section.room:has(h3:text-is("Check room B")) button:text-is("Delete Check room B")`);
    expect(await page.locator('#skip').count() === 1, 'Set up my home should still offer "Skip for now" after changes.');
    ok('Set up my home: rooms added with the keyboard, a storage spot, a connection on both rooms, a repeat refused, deleting a room takes its connections');
  }

  async function checkSetup() {
    await goto(plan.launch);
    expect(new URL(page.url()).pathname === '/setup', `A new data folder should open the setup questions, but opened ${page.url()}.`);
    await keys('/setup');
    await steps(plan.wizard);
    await submit('form.record button[type=submit]');
    expect(new URL(page.url()).pathname === '/', `After setup the browser should land on Home (decision 0270), but is on ${page.url()}.`);
    expect(await page.locator('#welcome-saved a[href="/set-up-home"]').count() === 1, 'After setup Home should say setup is saved and offer Set up my home as optional.');
    await a11y('/?welcome=1');
    await page.goto(base + '/set-up-home?welcome=1');
    await a11y('/set-up-home');
    await keys('/set-up-home');
    await checkHomeSetup();
    await Promise.all([page.waitForNavigation(), page.click('#skip')]);
    expect(new URL(page.url()).pathname === '/', `"Skip for now" should go to Home, but went to ${page.url()}.`);
    expect(await page.locator('#my-home a[href="/set-up-home"]').count() === 1, 'Home should always link to Set up my home.');
    const areas = await page.locator('#home-cards > section.area h2').allTextContents();
    expect(areas.length >= 2, `Home should show a card for each area, but showed ${areas.length}.`);
    expect(areas.includes('People'), `Home should have a People card; it has: ${areas.join(', ')}.`);
    ok(`setup wizard saves; Home shows ${areas.length} area cards`);
  }

  async function checkHomeIcons() {  // each area's outline beside its name (decision 0169), at 320px, forced colours and print
    const read = () => page.evaluate(() => [...document.querySelectorAll('#home-cards > section.area h2')].map((h) => {
      const svg = h.querySelector('svg.area-icon');
      const box = svg ? svg.getBoundingClientRect() : null;
      const name = h.querySelector('span');
      return { words: h.textContent.trim(), name: name ? name.textContent.trim() : '', hidden: svg ? svg.getAttribute('aria-hidden') : null,
               width: box ? box.width : 0, height: box ? box.height : 0, text: getComputedStyle(h).color,
               paints: svg ? [...svg.querySelectorAll('[class^="ic-"]:not([class*="ic-w"])')].map((e) => { const s = getComputedStyle(e); return s.fill === 'none' ? s.stroke : s.fill; }) : [] };
    }));
    const sideways = () => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    await page.setViewportSize({ width: 320, height: 800 });
    await goto('/');
    let areas = await read();
    const drawn = areas.filter((a) => a.width);
    expect(drawn.length >= 2, `At 320px Home should show an outline beside its area names; it showed ${drawn.length}.`);
    for (const a of areas) {
      expect(a.words && a.words === a.name, `An area heading should read its name alone, but read "${a.words}".`);
      if (!a.width) continue;
      expect(a.width === 52 && a.height === 52, `The picture beside ${a.name} should be on a 52px tile; it is ${a.width}x${a.height}.`);
      expect(a.hidden === 'true', `The outline beside ${a.name} should be hidden from screen readers.`);
      expect(new Set(a.paints).size === 2, `The picture beside ${a.name} should be in two colours, not ${[...new Set(a.paints)].join(', ')}.`);
    }
    expect(await sideways() <= 0, 'At 320px Home with its area outlines scrolls sideways.');
    await page.emulateMedia({ forcedColors: 'active' });  // as Windows High Contrast does
    await goto('/');
    areas = (await read()).filter((a) => a.width);
    expect(areas.length === drawn.length, `With forced colours Home showed ${areas.length} outlines, not ${drawn.length}.`);
    for (const a of areas) expect(a.paints.every((c) => c === a.text), `With forced colours the picture beside ${a.name} should follow the text colour ${a.text}, not ${a.paints.join(', ')}.`);
    expect(await sideways() <= 0, 'At 320px with forced colours Home scrolls sideways.');
    await page.emulateMedia({ forcedColors: 'none', media: 'print' });
    areas = (await read()).filter((a) => a.width);
    for (const a of areas) expect(a.paints.every((c) => c === 'rgb(0, 0, 0)'), `In print the picture beside ${a.name} should be black, not ${a.paints.join(', ')}.`);
    await page.emulateMedia({ media: 'screen' });
    await page.setViewportSize({ width: 1280, height: 900 });
    ok(`Home: ${drawn.length} area pictures in two colours on 52px tiles beside unchanged names, hidden from screen readers, at 320px, with forced colours and in print`);
  }

  // The menu (decision 0374): on the left of a wide screen, behind Menu on a phone, with the Dashboard+ button and one
  // red for every issue light, each beside a word.
  async function checkMenu() {
    await goto('/attention');
    const wide = await page.evaluate(() => ({ side: document.querySelector('.side').getBoundingClientRect(), main: document.querySelector('main').getBoundingClientRect().left,
      areas: document.querySelectorAll('.side [aria-labelledby="side-areas"] a').length, menu: document.querySelector('.menu-button').offsetHeight,
      brand: document.querySelector('.brand').getBoundingClientRect().height }));
    expect(wide.side.width > 200 && wide.main >= wide.side.right && !wide.menu, 'On a wide screen the menu should sit to the left of the page, with no Menu button.');
    expect(wide.areas >= 2 && wide.brand >= 44, `The menu should list the areas and the Dashboard+ button be at least 44px tall; it lists ${wide.areas} and the button is ${wide.brand}px.`);
    const lights = await page.evaluate(() => [...document.querySelectorAll('.status')].map((e) => ({ words: e.textContent.trim(),
      kind: e.classList.contains('status-issue') ? 'issue' : 'warning', colour: getComputedStyle(e, '::before').backgroundColor })));
    for (const kind of ['issue', 'warning']) {
      const colours = new Set(lights.filter((l) => l.kind === kind).map((l) => l.colour));
      expect(colours.size <= 1, `Every ${kind} light should be one colour, not ${[...colours].join(', ')}.`);
    }
    expect(lights.every((l) => l.words), 'A status light has no word beside it.');
    await page.setViewportSize({ width: 320, height: 800 });
    await goto('/attention');
    expect(!(await page.isVisible('.side')) && await page.isVisible('.menu-button'), 'At 320px the menu should be folded behind the Menu button.');
    await page.click('.menu-button');
    expect(await page.isVisible('.side') && await page.getAttribute('.menu-button', 'aria-expanded') === 'true', 'At 320px Menu should open the menu.');
    await keys('/attention with the menu open at 320px');
    await page.focus('.side a');
    await page.keyboard.press('Escape');
    expect(!(await page.isVisible('.side')) && await page.evaluate(() => document.activeElement.className === 'menu-button'), 'Escape should close the menu and put the keyboard back on Menu.');
    await page.setViewportSize({ width: 1280, height: 900 });
    await goto('/attention');
    await Promise.all([page.waitForNavigation(), page.click('.brand')]);
    expect(new URL(page.url()).pathname === '/', `The Dashboard+ button should open the launch page, but opened ${page.url()}.`);
    ok(`menu (0374): ${wide.areas} areas on the left, folded behind Menu at 320px; ${lights.length} status lights each with a word; Dashboard+ opens the launch page`);
  }

  async function checkDates() {
    const d = plan.dates;
    await goto('/t/stock__items/new');
    await page.focus('#f-name');
    await page.keyboard.type(d.item);
    await page.locator('#f-name-list:not([hidden])').waitFor({ timeout: 5000 });
    await page.keyboard.press('Escape');  // Escape closes the suggestions and leaves the keyboard in the box (0204)
    const closed = await page.evaluate(() => ({ hidden: document.getElementById('f-name-list').hidden,
      expanded: document.getElementById('f-name').getAttribute('aria-expanded'), at: document.activeElement.id }));
    expect(closed.hidden && closed.expanded === 'false' && closed.at === 'f-name',
           `Escape should close the name suggestions and keep the keyboard in the box; the list is ${closed.hidden ? 'closed' : 'open'} and the keyboard is on "${closed.at}".`);
    // "Is this water safe to drink now?" is asked only for water (show_when in labels.toml).
    await page.selectOption('#f-category', 'water');
    expect(await page.isVisible('#f-drinking-yes'), 'Choosing "Water" should ask whether it is safe to drink; it did not.');
    await page.selectOption('#f-category', 'pantry');
    expect(!(await page.isVisible('#f-drinking-yes')), 'The drinking-water question should go away for pantry items.');
    await page.fill('#f-expires', d.typed);
    const preview = await text('#f-expires-preview');
    expect(preview.includes(d.words), `Typing ${d.typed} should show "${d.words}" beside the date, but showed "${preview}".`);
    await page.fill('#f-expires', d.wrongOrder);
    const hint = await text('#f-expires-preview');
    expect(hint.includes(d.hint), `Typing ${d.wrongOrder} (the other country's order) should say "${d.hint}", but said "${hint}".`);
    await page.fill('#f-expires', d.typed);
    await page.fill('#f-quantity', '4');  // an item's use-by shows on the list only while its batch holds some
    await submit('button[name=then][value=done]');
    const cells = await itemCells(d.item);
    expect(cells.expires === d.typed, `On the stock list the saved use-by date should read ${d.typed}, not "${cells.expires}" (the row reads: ${cells.all}).`);
    await Promise.all([page.waitForNavigation(), page.locator('tr', { hasText: d.item }).locator('a', { hasText: 'Open' }).click()]);
    // Once saved, the use-by date belongs to the item's first batch, shown under Batches.
    const body = await text('main');
    expect(body.includes('use by ' + d.typed), `The item's page should list its batch "use by ${d.typed}"; it does not.`);
    ok(`${plan.locale}: drinking-water question follows the category; typed date ${d.typed} saves and shows back the same; preview "${d.words}"; wrong order hints "${d.hint}"`);
  }

  async function itemCells(name) {  // one row of the stock list, read by its column headings
    await goto('/t/stock__items');
    const row = page.locator('tbody tr', { hasText: name });
    expect(await row.count() === 1, `"${name}" should be on the stock list once; it is there ${await row.count()} times.`);
    const heads = (await page.locator('thead th').allInnerTexts()).map((h) => h.replace(/[↑↓]/g, '').trim());
    const cells = (await row.locator('td').allInnerTexts()).map((c) => c.trim());
    const cell = (heading) => cells[heads.indexOf(heading)];
    return { quantity: Number(cell('Amount on hand')), expires: cell('Use by'), all: heads.map((h, i) => `${h}=${cells[i]}`).join(', ') };
  }

  async function checkStockIn() {
    const name = plan.stock.item;
    await goto('/t/stock__movements/new');
    const itemId = await page.$eval('#f-item', (s, n) => (Array.from(s.options).find((o) => o.text.trim() === n) || {}).value, name);
    expect(itemId, `"${name}" is not offered as an Item on the stock in form.`);
    const before = (await itemCells(name)).quantity;
    await goto('/t/stock__movements/new');
    await keys('/t/stock__movements/new');
    const note = await text('[data-follows-note="f-lot"]');
    expect(note.includes('Choose the item first'), `Before an item is chosen, "Which batch" should say to choose the item first; it said "${note}".`);
    // Typing in the find box picks the item, as a person would on a long list.
    const find = page.locator('input.find[data-find-for="f-item"]');
    if (await find.count()) {
      await find.fill(name);
      expect(await page.inputValue('#f-item') === itemId, `Typing "${name}" in the find box did not choose it.`);
    } else {
      await page.selectOption('#f-item', itemId);
    }
    const lots = await page.$eval('#f-lot', (s) => Array.from(s.options).filter((o) => o.value && !o.hidden)
      .map((o) => ({ value: o.value, owner: o.dataset.owner, text: o.text })));
    expect(lots.length >= 2, `"${name}" has ${plan.stock.batches} batches but "Which batch" lists ${lots.length}.`);
    const strays = lots.filter((o) => o.owner !== itemId).map((o) => o.text);
    expect(!strays.length, `"Which batch" lists other items' batches: ${strays.join('; ')}.`);
    await page.selectOption('#f-reason', 'bought');
    let blank = await page.$eval('#f-lot option[value=""]', (o) => o.textContent);
    expect(blank === plan.stock.blankAdds, `With Reason "bought", a blank batch should read "${plan.stock.blankAdds}", not "${blank}".`);
    await page.selectOption('#f-reason', 'used');
    blank = await page.$eval('#f-lot option[value=""]', (o) => o.textContent);
    expect(blank === plan.stock.blankTakes, `With Reason "used", a blank batch should read "${plan.stock.blankTakes}", not "${blank}".`);
    expect(!(await page.isVisible('#f-expires')), '"Use by" should be hidden when the reason is not "bought".');
    await page.selectOption('#f-reason', 'bought');
    expect(await page.isVisible('#f-expires') && await page.isVisible('#f-place'),
      '"Use by" and "Where you put it" should show for stock bought into a new batch.');
    await page.selectOption('#f-lot', lots[0].value);
    expect(!(await page.isVisible('#f-expires')) && !(await page.isVisible('#f-place')),
      '"Use by" and "Where you put it" should hide once a batch is chosen.');
    await page.fill('#f-amount', '2');
    await submit('button[name=then][value=done]');
    const after = (await itemCells(name)).quantity;
    expect(Math.abs(after - before - 2) < 1e-9, `Stock in of 2 should take "${name}" from ${before} to ${before + 2}, but it shows ${after}.`);
    ok(`stock in: batches follow the item; blank wording follows Reason; Use by and place hide for a batch; ${before} -> ${after}`);
  }

  async function checkStocktake() {  // Count this batch: one correction of the difference, never the count on top
    const name = plan.stock.item;
    const before = (await itemCells(name)).quantity;
    await page.click(`a[aria-label="Open ${name}"]`);
    const count = page.locator('a[aria-label^="Count "]').first();
    expect(await count.count(), `"${name}" should offer Count next to each batch; it does not.`);
    await Promise.all([page.waitForNavigation(), count.click()]);
    await keys(new URL(page.url()).pathname);
    const recorded = Number(((await text('form.record')).match(/Recorded here: ([\d.]+)/) || [])[1]);
    expect(!Number.isNaN(recorded), 'Count this batch should say how many are recorded here.');
    await page.fill('#f-counted', String(recorded + 2));
    await submit('button:has-text("Review count")');
    const review = await text('main');
    expect(review.includes('This adds 2') && review.includes('stocktake correction'), `The review should say it adds 2 as a stocktake correction; it says "${review}".`);
    await submit('button:has-text("Save correction")');
    const saved = await text('[role=status]');
    expect(saved.includes(`This batch has ${recorded + 2}`) && saved.includes('Stocktake correction: +2'), `After saving, the page should say the batch has ${recorded + 2} and show the +2 correction; it says "${saved}".`);
    const after = (await itemCells(name)).quantity;
    expect(Math.abs(after - before - 2) < 1e-9, `Counting ${recorded + 2} where ${recorded} were recorded should take "${name}" from ${before} to ${before + 2}, but it shows ${after}.`);
    ok(`stocktake: counted ${recorded + 2} where ${recorded} were recorded; one correction of +2; ${before} -> ${after}`);
  }

  async function checkMarkReturned() {  // a one-step action declared in tables.toml (decision 0075)
    const name = plan.loan.name;
    await goto('/t/lent_out__loans');
    await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${name}"]`)]);
    const button = 'button[data-action="returned"]';
    expect(await page.locator(button).count() === 1, `The page for "${name}" should offer Mark returned while it is still out; it does not.`);
    await submit(button);
    const said = await text('[role=status]');
    expect(said.includes('Marked returned today'), `After Mark returned the page should say "Marked returned today"; it says "${said}".`);
    expect(await formValue('#f-status') === 'returned', 'After Mark returned, "Is it back?" should read Yes, returned.');
    expect(await formValue('#f-returned_on') !== '', 'After Mark returned, Returned on should be filled in with today.');
    expect(!(await page.locator(button).count()), 'Mark returned should go away once the loan is back.');
    // The press is named in history, so it can be undone straight away (decision 0112).
    expect((await text('button[data-undo]')).includes('Undo Mark returned'), 'After Mark returned the notice should offer "Undo Mark returned".');
    await submit('button[data-undo]');
    expect((await text('[role=status]')).includes('Undone. Mark returned was taken back'), `Undo should say the press was taken back; it says "${await text('[role=status]')}".`);
    expect(await formValue('#f-status') === 'out', 'After Undo, "Is it back?" should read No, still out again.');
    expect(await page.locator(button).count() === 1, 'After Undo, Mark returned should be offered again.');
    await submit(button);
    expect(await formValue('#f-status') === 'returned', 'Mark returned should work again after an Undo.');
    ok(`Mark returned: one press on "${name}" saves it as back today, says so, the button goes, and Undo puts it back`);
  }

  async function checkCollections() {  // Collections (decision 0174): a sale put back to Owned asks to clear or keep, at 320px
    const c = plan.collections;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/t/collections__items');
      expect(!(await html()).includes(c.private), 'The Collection items list sent a private amount before Show was pressed.');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${c.item}"]`)]);
      const recordUrl = new URL(page.url()).pathname;
      expect(!(await html()).includes(c.private), 'An item opened with its private amount in the page before Show was pressed.');
      await editRecord();
      expect(await formValue('#f-status') === 'sold', `"${c.item}" should start as sold.`);
      await page.selectOption('#f-status', 'owned');
      await Promise.all([page.waitForNavigation(), page.click('button[type=submit]:has-text("Save changes")')]);
      const asked = await text('#confirm-box');
      expect(asked.includes('Nothing is saved yet.') && asked.includes('Clear the sale date and price') && asked.includes('Keep them saved'),
             `Putting a sold item back to Owned should ask whether to clear or keep the sale; it says "${asked}".`);
      expect(!(await html()).includes(c.private), 'The question about the sale sent the private amount.');
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the sale question is ${wide}px wide; it should not scroll sideways.`);
      await goto(recordUrl + '?mode=edit');
      expect(await formValue('#f-status') === 'sold', 'Nothing should have been saved before the question was answered.');
      await page.selectOption('#f-status', 'owned');
      await Promise.all([page.waitForNavigation(), page.click('button[type=submit]:has-text("Save changes")')]);
      await submit('#confirm-box button[data-clear]');
      await goto(recordUrl + '?mode=edit');
      expect(await formValue('#f-status') === 'owned' && await formValue('#f-sold_on') === '', 'Clearing should save Owned with no sale date.');
      ok(`Collections: "${c.item}" put back to Owned asks to clear or keep its sale at 320px, saves nothing until answered, and Clear leaves no sale date`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkMarkDone() {  // an action with a small form that adds Work done, saved once, with Undo (decision 0091)
    const job = plan.job;
    await goto('/t/home_care__jobs');
    await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${job.name}"]`)]);
    const jobUrl = page.url();
    const before = await formValue('#f-next_due');
    await Promise.all([page.waitForNavigation(), page.click('a[data-action="done"]')]);
    expect((await text('h1')).includes(job.name), `Mark done should open a form named after "${job.name}"; it shows "${await text('h1')}".`);
    expect(!(await page.locator('input[name=next_choice]:checked').count()), 'No next-date choice should be chosen before the person chooses one.');
    expect(await page.inputValue('#f-done_by') === '', 'Who did it should start blank even though someone usually does this job.');
    await page.fill('#f-next_date', job.next);
    expect(await page.isChecked('#next-date-choice'), 'Typing a next date should choose "Choose a date".');
    const [response] = await Promise.all([page.waitForNavigation(), page.dblclick('form.record button[type=submit]')]);
    expect(response && response.ok(), `Saving Mark done answered ${response ? response.status() : 'nothing'}.`);
    const said = await text('[role=status]');
    expect(said.includes('Marked done on') && said.includes(`Do again by ${job.next}`), `After Mark done the page should name both dates; it says "${said}".`);
    expect(await formValue('#f-next_due') === job.next, `After Mark done, Do again by should read ${job.next}.`);
    const added = (await html()).split('used Mark done').length - 1;
    expect(added === 1, `A double click should save one completion; history shows ${added}.`);
    await Promise.all([page.waitForNavigation(), page.click('button[data-undo]')]);
    expect((await text('[role=status]')).startsWith('Undone.'), `Undo should say "Undone."; it says "${await text('[role=status]')}".`);
    expect(await formValue('#f-next_due') === before, `After Undo, Do again by should be back to ${before}.`);
    expect(page.url().startsWith(jobUrl.split('?')[0]), 'Undo should come back to the job.');
    ok(`Mark done: "${job.name}" saved once with Do again by ${job.next} (double click), then undone back to ${before}`);
  }

  async function checkThingsToDo() {  // Things to do (decision 0107): a late routine once, ticked once, undone, at phone width
    const name = plan.routine.name;
    await page.setViewportSize({ width: 320, height: 900 });
    await goto('/to-do');
    const wide = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(wide <= 320, `Things to do should fit a 320 pixel phone screen; it is ${wide} pixels wide.`);
    const row = page.locator('li.todo-row', { hasText: name });
    expect(await row.count() === 1, `"${name}" should show once on Today; it shows ${await row.count()} times.`);
    const when = await row.locator('.todo-when').innerText();
    expect(when.startsWith('Due since'), `A late routine should say "Due since"; it says "${when}".`);
    await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Mark done: ${name}"]`)]);
    expect(!(await page.locator('input[name=next_choice]:checked').count()), 'No next date should be chosen before the person chooses one.');
    await page.check('input[name=next_choice][value=repeat]');
    const [response] = await Promise.all([page.waitForNavigation(), page.dblclick('form.record button[type=submit]')]);
    expect(response && response.ok(), `Saving the routine answered ${response ? response.status() : 'nothing'}.`);
    expect(new URL(page.url()).pathname === '/to-do', `Saving from Things to do should come back to it; it went to ${page.url()}.`);
    const said = await text('[role=status]');
    expect(said.includes('Marked done on'), `After the tick Things to do should say "Marked done on"; it says "${said}".`);
    expect(await page.locator('#done-title + ul li', { hasText: name }).count() === 1, `"${name}" should be listed once under Done today after a double click.`);
    expect(!(await page.locator('section:not([aria-labelledby=done-title]) li.todo-row', { hasText: name }).count()), `"${name}" should leave From before today once it is done.`);
    await Promise.all([page.waitForNavigation(), page.click(`button[aria-label="Undo this tick: ${name}"]`)]);
    expect((await text('[role=status]')).startsWith('Undone.'), `Undo should say "Undone."; it says "${await text('[role=status]')}".`);
    const back = await page.locator('li.todo-row', { hasText: name }).locator('.todo-when').innerText();
    expect(back === when, `After Undo "${name}" should be back as "${when}"; it says "${back}".`);
    await goto('/');  // This week at a glance (decision 0179): the late routine once on today, a words version, no sideways scroll
    const glance = page.locator('#week-glance');
    expect(await glance.count() === 1, 'Home should show This week at a glance while a routine is due.');
    expect(await glance.locator('ul.week-days a', { hasText: name }).count() === 1, `"${name}" should show once in the days of This week at a glance.`);
    expect((await glance.locator('.week-today').innerText()).includes('Due since'), 'A late routine should sit on today as "Due since".');
    expect(await glance.locator('details.week-words').count() === 1, 'This week at a glance should have its words version.');
    const glanceWide = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(glanceWide <= 320, `Home with This week at a glance should fit a 320 pixel phone screen; it is ${glanceWide} pixels wide.`);
    const order = await page.evaluate(() => [...document.querySelectorAll('#home-cards > section')].map((s) => s.dataset.card));
    expect(order.indexOf('week-glance') > order.indexOf('things-to-do'), 'This week at a glance should come after Things to do on Home.');
    await goto('/to-do/year');  // This year's month summary must not widen the page (batch 21 item 98, decision 0113)
    const yearWide = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(yearWide <= 320, `Things to do, This year should fit a 320 pixel phone screen; it is ${yearWide} pixels wide.`);
    const months = await page.locator('table.todo-months tbody tr').count();
    expect(months === 12, `This year should list twelve months; it lists ${months}.`);
    const label = await page.locator('table.todo-months tbody td').first().evaluate((e) => getComputedStyle(e, '::before').content);
    expect(label.includes('Due'), `At 320 pixels each month's numbers should be labelled; the first says ${label}.`);
    await page.setViewportSize({ width: 1280, height: 900 });
    ok(`Things to do: "${name}" shown once as ${when}, ticked once at 320 pixels, then undone back to the same date; This year fits 320 pixels with 12 labelled months`);
  }

  async function checkReceiptLine(r) {  // a receipt line the helper could not match (decision 0105)
    expect((await text('[data-line=waiting]')).includes(r.line), 'The unmatched receipt line should still wait after Accept all.');
    await page.setViewportSize({ width: 320, height: 800 });
    const wide = async (what) => {
      const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(sideways <= 0, `At 320px wide, ${what} scrolls sideways by ${sideways}px.`);
    };
    await wide('Review with a receipt line');
    await Promise.all([page.waitForNavigation(), page.click('[data-line=waiting] a:has-text("Choose item")')]);
    await wide('Choose item');
    const choice = await page.locator('#line-item option').evaluateAll(
      (els, name) => (els.find((e) => e.textContent.startsWith(name)) || {}).value, r.existing);
    expect(choice, `Choose item should offer ${r.existing}.`);
    await page.selectOption('#line-item', choice);
    await Promise.all([page.waitForNavigation(), page.click('button:has-text("Next")')]);
    expect(await page.inputValue('#line-amount') === r.hint, 'A hint in the item\'s own unit should fill the amount for the person to check.');
    await wide('the amount form');
    await submit('button:has-text("Save this Stock in")');
    const said = await text('[role=status]');
    expect(said.includes(`Added 1 tin of ${r.existing}`) && said.includes('from this line'), `Saving should say what the line added; Review says "${said}".`);
    await submit('button:has-text("Finish receipt review")');
    expect((await text('[role=status]')).includes('Finished this receipt'), 'Finish receipt review should close the receipt.');
    await page.setViewportSize({ width: 1280, height: 900 });
    ok(`Review: an unmatched receipt line waits after Accept all, Choose item adds 1 tin of ${r.existing} at 320px, and Finish receipt review closes it`);
  }

  async function checkImport() {  // Import from a spreadsheet: read in the page, checked, sent to Review, accepted (decision 0080)
    const c = plan.csv;
    await goto('/settings/import?table=stock__items');
    await page.setInputFiles('#import-file', { name: c.file, mimeType: 'text/csv', buffer: Buffer.from(c.text, 'utf8') });
    await submit('button[type=submit]:has-text("Read the file")');
    expect(await page.inputValue('#match_1') === 'minimum', 'The heading "Keep at least" should be matched to Keep at least by itself.');
    await Promise.all([page.waitForNavigation(), page.click('button:has-text("Check the rows")')]);
    const summary = await text('#dry-run');
    expect(summary.includes(`${c.ready} rows ready, ${c.fixing} needs fixing`), `The check should say "${c.ready} rows ready, ${c.fixing} needs fixing"; it says "${summary}".`);
    const full = await text('section[aria-labelledby="dry-run"]');
    await page.setViewportSize({ width: 320, height: 800 });  // the unused column is named, the dates are read day first, and nothing scrolls sideways (decision 0180)
    expect(full.includes('Not brought in: Colour.') && full.includes('only adds new records'), `The check should say "Not brought in: Colour." and that the import only adds; it says "${full}".`);
    expect(full.includes('Use by is read day first'), `The check should say how Use by is read; it says "${full}".`);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth) <= 0, 'At 320px the import check scrolls sideways.');
    await page.setViewportSize({ width: 1280, height: 900 });
    await Promise.all([page.waitForNavigation(), page.click(`button:has-text("Send ${c.ready} rows to Review")`)]);
    expect(new URL(page.url()).pathname === '/review', `Send to Review should open Review, not ${page.url()}.`);
    expect((await html()).includes(`Import &#39;${c.file}&#39;`) || (await html()).includes(`Import '${c.file}'`), 'Review does not show the import by its file name.');
    await page.click(`summary:has-text("Accept all ${c.ready}")`);  // Accept all asks first (decision 0101)
    expect((await text('details.confirm-all[open]')).includes(`This adds ${c.ready} new records`), 'Accept all should say how many records it adds before it adds them.');
    await submit(`button:has-text("Yes, accept all ${c.ready}")`);
    await goto('/t/stock__items');
    await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${c.item}"]`)]);
    const note = await formValue('#f-notes');
    expect(note.replace(/\r\n/g, '\n') === c.note, `The imported note should read "${c.note}"; it reads "${note}".`);
    ok(`spreadsheet import: ${c.ready} rows ready and ${c.fixing} to fix, sent to Review, accepted; a quoted two-line note kept; at 320px the unused column is named and dates read day first`);
  }

  async function sameColumn(width) {  // Accept and Reject sit in one fixed column on every row, grouped or not
    await page.setViewportSize({ width, height: 900 });
    for (const which of ['[data-accept]', '[data-reject]']) {
      const boxes = await page.locator(`[data-row] ${which}`).evaluateAll((els) => els.map((e) => {
        const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.width)];
      }));
      expect(boxes.length === plan.review.rows, `Review should show ${which} on every row; found ${boxes.length}.`);
      const moved = boxes.filter((b) => Math.abs(b[0] - boxes[0][0]) > 1 || Math.abs(b[1] - boxes[0][1]) > 1);
      expect(!moved.length, `At ${width}px wide, the ${which} buttons are not all in the same place: ${JSON.stringify(boxes)}.`);
    }
    const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(sideways <= 0, `At ${width}px wide, Review scrolls sideways by ${sideways}px.`);
  }

  async function checkReview() {  // a helper's receipt: fixed buttons, keys, group ticking, Accept all (decision 0101)
    const r = plan.review;
    await goto('/review');
    await keys('/review');
    await goto('/review');
    const rows = () => page.locator('[data-row]').count();
    expect(await rows() === r.rows, `Review should show ${r.rows} rows from ${r.helper}.`);
    expect(await page.isVisible('#review-keys'), 'Review should show the keys hint when its script runs.');
    expect((await text('.review-group .group-label')).includes('Added together'), 'The group should be labelled "Added together".');
    await sameColumn(1280);
    await sameColumn(375);
    await page.setViewportSize({ width: 1280, height: 900 });
    const current = () => page.evaluate(() => Array.from(document.querySelectorAll('[data-row]')).findIndex((e) => e.classList.contains('current')));
    const ticks = async () => JSON.stringify(await page.locator('[data-row] input[type=checkbox]').evaluateAll((els) => els.map((e) => e.checked)));
    expect(await current() === 0, 'The first row should be highlighted when Review opens.');
    await page.keyboard.press('j');
    expect(await current() === 1, 'J should move the highlight to the next row.');
    await page.keyboard.press('ArrowUp');
    await page.keyboard.press('ArrowDown');
    expect(await current() === 1, 'Up and Down should move the highlight.');
    await page.keyboard.press(' ');
    expect(await ticks() === '[true,true,false]', `Space should tick the row and the rest of its group; ticks are ${await ticks()}.`);
    await page.keyboard.press(' ');
    expect(await ticks() === '[false,false,false]', 'Space again should untick the whole group.');
    await page.evaluate(() => { const i = document.createElement('input'); i.id = 'typing'; i.type = 'text'; document.querySelector('h1').after(i); });
    await page.focus('#typing');
    await page.keyboard.type('ar jk');
    expect(new URL(page.url()).pathname === '/review' && await current() === 1 && await rows() === r.rows && await ticks() === '[false,false,false]',
      'Keys typed in a field should not move, tick, accept or reject anything.');
    await page.click('h1');
    for (const key of ['k', 'k', 'j', 'j']) await page.keyboard.press(key);
    expect(await current() === 2, 'K and J should move the highlight up and down.');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('a')]);
    expect((await text('[role=status]')).includes('Added to Stock in and out.'), `A should accept the highlighted row; Review says "${await text('[role=status]')}".`);
    expect(await rows() === r.rows - 1, 'After A, the accepted row should be gone from Review.');
    expect((await text('.review-group .group-label')).includes('Accepting only the Stock item leaves the Stock in waiting'), 'The group should say what accepting only the new item does.');
    await page.click(`summary:has-text("Accept ${r.rows - 1} ready rows; 1 line still needs your choice")`);
    expect((await text('details.confirm-all[open]')).includes('1 to Stock items and 1 to Stock in and out'), 'Accept all should say which lists get records.');
    await submit(`button:has-text("Yes, accept these ${r.rows - 1}")`);
    expect((await text('[role=status]')).includes('Added 1 to Stock items and 1 to Stock in and out.'), `Accept all should add the group and name what it added; Review says "${await text('[role=status]')}".`);
    await submit('[data-review-undo] button');  // decision 0164: one Undo takes the group off again
    expect((await text('[role=status]')).startsWith('Undone. 2 suggestions are waiting on Review again'), `Undo should put the group back; Review says "${await text('[role=status]')}".`);
    expect(await rows() === r.rows - 1, 'After Undo, the group should be waiting on Review again.');
    await page.click(`summary:has-text("Accept ${r.rows - 1} ready rows; 1 line still needs your choice")`);
    await submit(`button:has-text("Yes, accept these ${r.rows - 1}")`);
    expect((await text('[role=status]')).includes('Added 1 to Stock items and 1 to Stock in and out.'), `Accept all after Undo should add the group again; Review says "${await text('[role=status]')}".`);
    ok(`Review: Accept and Reject stay in one column at 1280px and 375px; J, K and arrows move, Space ticks a whole group, A accepts, keys in a field do nothing; Accept all asks first, then adds "${r.item}" with its Stock in; Undo puts the group back`);
    await checkReceiptLine(r);
  }

  async function checkChange() {  // a helper's suggested change on Review at 320px, accepted, then undone (0173)
    const c = plan.change;
    await page.setViewportSize({ width: 320, height: 640 });
    await goto('/review');
    const row = page.locator('[data-change]');
    expect(await row.count() === 1, `Review should show ${c.helper}'s one suggested change; found ${await row.count()}.`);
    const words = (await row.first().innerText()).replace(/\s+/g, ' ');
    for (const want of [`${c.helper} suggests changing ${c.item} in ${c.table}`, c.field, `Was ${c.was}`, `Suggested ${c.suggested}`, 'Nothing is deleted.']) {
      expect(words.includes(want), `The suggested change should say "${want}"; it says "${words}".`);
    }
    const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(sideways <= 0, `At 320px wide, Review with a suggested change scrolls sideways by ${sideways}px.`);
    expect(await row.first().locator('[data-reject]').count() === 1, 'A suggested change should offer Reject.');
    await submit('[data-change] [data-accept]');
    const said = await text('[role=status]');
    expect(said.includes(`Changed ${c.item} in ${c.table}.`), `Accept should say what it changed; Review says "${said}".`);
    await submit('[data-review-undo] button');
    const undone = await text('[role=status]');
    expect(undone.includes('the earlier values are back'), `Undo should put the earlier value back; Review says "${undone}".`);
    expect(await page.locator('[data-change]').count() === 1, 'After Undo, the change should be waiting on Review again.');
    const after = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(after <= 0, `At 320px wide, Review after Undo scrolls sideways by ${after}px.`);
    await page.setViewportSize({ width: 1280, height: 900 });
    ok(`a suggested change (0173): ${c.helper}'s "${c.field}: Was ${c.was}, Suggested ${c.suggested}" for ${c.item} on Review at 320px with no sideways scroll, accepted, then undone so it waits again`);
  }

  async function checkQuestions() {  // Have you thought about…? (decision 0104): a record offered, a person answers
    const q = plan.questions;
    await goto('/questions/readiness');
    const before = await text('.card strong');
    const looked = Number((before.match(/^(\d+) of/) || [])[1]);
    expect(!Number.isNaN(looked), `The Questions page should start with "N of M ... looked at"; it says "${before}".`);
    expect((await html()).includes('It does not say whether your household is safe or ready.'), 'The Questions page lost its "not a safety score" caption.');
    await Promise.all([page.waitForNavigation(), page.click(`a[href="/questions/readiness/${q.id}"]`)]);
    await page.setViewportSize({ width: 320, height: 800 });
    const wide = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(wide <= 321, `The question page is ${wide} pixels wide on a 320-pixel screen.`);
    await page.setViewportSize({ width: 1280, height: 800 });
    expect(await page.isVisible('text=You already recorded this. Does it answer the question?'), `"${q.id}" should offer the household's own record.`);
    expect(!(await page.isChecked(`input[name=record][value^="${q.table}:"]`)), 'The record must not be chosen before the person chooses it.');
    await page.check(`input[name=record][value^="${q.table}:"]`);
    await page.click('summary:has-text("Tell me more")');
    expect(await page.isVisible('details[open] >> text=checked'), 'Tell me more should show the source and the date it was checked.');
    await submit('button[name=answer][value=yes]');
    expect((await text('[role=status]')).includes('Saved your answer. You can change it later.'), 'Answering Yes should say "Saved your answer. You can change it later."');
    expect((await text('main')).includes('You used one of your records for this answer.'), 'The answer should say a record was used.');
    await goto('/questions/readiness');
    const after = await text('.card strong');
    expect(after.startsWith(`${looked + 1} of`), `After one Yes the count should read ${looked + 1}; it says "${after}".`);
    ok(`questions: "${q.id}" offered the household's record, Yes saved with it, count ${looked} -> ${looked + 1}, fits 320 pixels`);
  }

  async function checkCharts() {  // the first charts (decision 0109): drawn on the server, readable at 320px, keyboard reachable
    const c = plan.charts;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/');
      await Promise.all([page.waitForNavigation(), page.click('a:has-text("What is counted")')]);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the drinking-water page is ${wide}px wide; it should not scroll sideways.`);
      const bars = await page.locator('svg.chart-svg a').count();
      const counted = await page.locator('table.chart-table tbody tr:not(.left-out)').count();
      expect(bars > 0 && bars <= counted, `The water chart should draw a bar for each counted item (${counted}); it drew ${bars}.`);
      const size = await page.$eval('svg.chart-svg text', (t) => t.getBoundingClientRect().height);
      expect(size >= 10, `Chart labels at 320px should stay readable; they are ${size.toFixed(1)}px tall.`);
      await page.focus('svg.chart-svg a');
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => /-row-\d+$/.test(location.href), null, { timeout: 5000 }).catch(() => {});
      expect(/-row-\d+$/.test(page.url()), `Choosing a bar with the keyboard should go to its table row; the page is at ${page.url()}.`);
      await goto('/t/pets__pets');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${c.pet}"]`)]);
      const dots = await page.locator('section.chart-page:not(.bars) svg.chart-svg > a').count();  // notes on the chart (0214) sit in their own layer
      const rows = await page.locator('section.chart-page:not(.bars) table.chart-table tbody tr').count();
      expect(dots === c.dots && rows === c.dots, `${c.pet}'s page should show ${c.dots} weigh-in dots and ${c.dots} table rows; it shows ${dots} and ${rows}.`);
      const pwide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(pwide <= 320, `At 320px ${c.pet}'s page is ${pwide}px wide; it should not scroll sideways.`);
      ok(`charts at 320px: ${bars} water bars for ${counted} counted items, keyboard reaches a row; ${c.pet}: ${dots} dots, ${rows} rows`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkExitSketch() {  // the way-out sketch (decision 0118): drawn on the server, same facts as text, 320px
    const e = plan.exit;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/set-up-home');
      await Promise.all([page.waitForNavigation(), page.click('#way-out a[href="/exit-sketch"]')]);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the way-out sketch page is ${wide}px wide; only the drawing should scroll sideways.`);
      const scrolls = await page.$eval('.sketch-scroll', (d) => d.scrollWidth > d.clientWidth);
      expect(scrolls, 'At 320px the drawing should scroll inside its own labelled box.');
      const ids = async (scope, what) => [...new Set(await page.$$eval(`${scope} [data-${what}]`, (els, w) => els.map((x) => x.dataset[w]), what))].sort().join(',');
      const drawnRooms = await ids('.sketch-scroll', 'room');
      const textRooms = await ids('#as-text', 'room');
      expect(drawnRooms && drawnRooms === textRooms, `The drawing's rooms (${drawnRooms}) and the text version's (${textRooms}) should be the same.`);
      const drawnLinks = await ids('.sketch-scroll', 'connection');
      const textLinks = await ids('#as-text', 'connection');
      expect(drawnLinks === textLinks, `The drawing's connections (${drawnLinks}) and the text version's (${textLinks}) should be the same.`);
      expect((await text('#as-text')).includes(e.room), `The text version should list ${e.room}.`);
      await page.focus('#read-as-text');
      await page.keyboard.press('Enter');
      // Following an in-page link updates the address a moment later in newer Chromium; wait for it, then check.
      await page.waitForFunction(() => location.hash === '#as-text', null, { timeout: 5000 }).catch(() => {});
      expect(page.url().endsWith('#as-text'), `"Read the connections as text" should go to the text version; the page is at ${page.url()}.`);
      for (const w of e.words) expect((await text('main')).includes(w), `The sketch page should say "${w}".`);
      await Promise.all([page.waitForNavigation(), page.click('#print-a4')]);
      expect((await text('main')).includes('Page 1 of'), 'The printable sketch should number its pages.');
      const pwide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(pwide <= 320, `At 320px the printable sketch is ${pwide}px wide; it should not scroll sideways.`);
      ok(`way-out sketch at 320px: rooms ${drawnRooms} drawn and listed as text, keyboard reaches the text, sheet numbered`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkFeeding() {  // Pet feeding log (decision 0110): Add food at 320px, last choices shown, back to the pet
    const f = plan.feeding;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/t/pets__pets');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${f.pet}"]`)]);
      expect((await text('main')).includes('Food put out today'), `${f.pet}'s page should show "Food put out today".`);
      await Promise.all([page.waitForNavigation(), page.click('a[data-add-food]')]);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the Add food form is ${wide}px wide; it should not scroll sideways.`);
      expect((await text('main')).includes('Filled in from a recent entry'), 'Add food should say it filled in a recent entry.');
      const amount = await page.inputValue('#f-amount');
      const when = await page.inputValue('#f-given_at');
      expect(amount === f.amount, `Add food should show the last amount (${f.amount}) for checking; it shows "${amount}".`);
      expect(/^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(when), `Add food should fill in the time now; it shows "${when}".`);
      const box = await page.locator('button[name=then][value=back]').boundingBox();
      expect(box && box.height >= 40, 'The Save button should be easy to press with one thumb (at least 40px tall).');
      await submit('button[name=then][value=back]');
      const words = await text('main');
      expect(words.includes(f.after), `After Add food, ${f.pet}'s page should say "${f.after}".`);
      const pwide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(pwide <= 320, `At 320px ${f.pet}'s page is ${pwide}px wide; it should not scroll sideways.`);
      await goto('/');
      expect((await text('main')).includes(`${f.pet} · 1 feeding recorded today`), `Home should say "${f.pet} · 1 feeding recorded today".`);
      ok(`pet feeding at 320px: Add food showed the last ${f.amount} ${f.unit}, saved, and ${f.pet}'s page and Home say so`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkFoodFromStock() {  // Taken from Stock (decision 0182): asked on the same save at 320px, Undo once
    const s = plan.foodFromStock;
    const fits = async (what) => {
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px ${what} is ${wide}px wide; it should not scroll sideways.`);
    };
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto(`/t/pet_feeding__servings/new?pet=${s.pet}`);
      await page.fill('#f-food', s.food);
      await page.fill('#f-amount', s.amount);
      await page.selectOption('#f-unit', s.unit);
      await Promise.all([page.waitForNavigation(), page.click('button[name=then][value=back]')]);
      const asked = await text('#stock-box');
      expect(asked.includes('Nothing is saved yet.') && asked.includes(s.question), `Saving food put out as ${s.food} should ask "${s.question}" first; it says "${asked}".`);
      expect(!/\beaten\b/.test(asked.replace('not food eaten', '')), `The question should say "put out", never "eaten": "${asked}".`);
      await fits('the question before saving');
      const box = await page.locator('#stock-take').boundingBox();
      expect(box && box.height >= 40, 'The take button should be easy to press with one thumb (at least 40px tall).');
      await submit('#stock-take');
      const saved = await text('main');
      expect(saved.includes(s.taken), `After "Save and take", the feeding's page should say "${s.taken}"; it says "${saved.slice(0, 300)}".`);
      await fits("the feeding's page after taking from Stock");
      await submit('button[data-undo]');
      expect((await text('main')).includes(s.undone), `Undo should say "${s.undone}".`);
      ok(`taken from Stock at 320px: ${s.food} asked first on the same save, ${s.amount} ${s.unit} taken off Stock when pressed, and put back with Undo`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkCalendar() {  // Calendars and trends (decision 0119): month grids and range presets at 320px
    const c = plan.calendar;
    const fits = async (what) => {
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px ${what} is ${wide}px wide; it should not scroll sideways.`);
    };
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/t/pets__pets');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${c.pet}"]`)]);
      await fits(`${c.pet}'s page with its feeding calendar`);
      await Promise.all([page.waitForNavigation(), page.click('a:has-text("Open the feeding calendar")')]);
      await fits('the feeding calendar');
      const heads = await page.locator('table.cal thead th').count();
      expect(heads === 7, `The calendar should name 7 weekdays; it has ${heads}.`);
      const today = page.locator('table.cal td[aria-current="date"]');
      expect(await today.count() === 1, 'The calendar should mark today once.');
      const said = await today.locator('.vh').innerText();
      expect(said.includes(c.today), `Today's cell should say "${c.today}" in words; it says "${said}".`);
      const symbol = await today.locator('.cal-chip').first().innerText();
      expect(symbol.includes('●'), `A day with a feeding should show its symbol, not only a colour; it shows "${symbol}".`);
      await page.focus('table.cal td[aria-current="date"] a.cal-num');
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => /-d-\d{4}-\d\d-\d\d$/.test(location.href), null, { timeout: 5000 }).catch(() => {});  // the jump is in-page; let the address catch up
      expect(/-d-\d{4}-\d\d-\d\d$/.test(page.url()), `Choosing a day with the keyboard should go to its words; the page is at ${page.url()}.`);
      await Promise.all([page.waitForNavigation(), page.click('a[rel=prev]')]);
      expect((await text('main')).includes('A blank day has no feeding entry recorded'), 'The previous month should say what a blank day means.');
      await goto('/to-do/calendar');
      await fits('Things to do, Calendar');
      const legend = await page.locator('.cal-legend li').count();
      expect(legend === 5, `The routines legend should explain done, skipped, due, planned and a blank day; it has ${legend} lines.`);
      const shows = await page.locator('.cal-show a').count();  // decision 0122: Show links keep one list
      if (shows > 2) {
        await Promise.all([page.waitForNavigation(), page.locator('.cal-show a').nth(1).click()]);
        await fits('Things to do, Calendar showing one list');
        const chosen = await page.locator('.cal-show a[aria-current="page"]').count();
        expect(chosen === 1, `One Show link should be marked as chosen; ${chosen} are.`);
      }
      await goto(`/charts/pets__weigh_ins`);
      await Promise.all([page.waitForNavigation(), page.click('.chart-ranges a:has-text("Last year")')]);
      await fits('the weights chart with a range chosen');
      expect(await page.locator('.chart-ranges a[aria-current="page"]').innerText() === 'Last year', 'Last year should be marked as chosen.');
      expect((await text('main')).includes('Since the reading before'), 'The weights page should say the change since the reading before.');
      // Bars over time (decision 0124): food put out per day from the pet's page, then by week, at 320px.
      await goto('/t/pets__pets');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${c.pet}"]`)]);
      // The pet's page folds each bars panel under a summary (decision 0131); vet visits have their own fold (decision 0286), so open the food one.
      const foodFold = 'details.panel-fold:has(a[href^="/bars/pet_feeding__servings/food"])';
      expect(!(await page.locator(`${foodFold} svg.chart-svg`).first().isVisible()), 'The pet page should fold the food bars until their summary is pressed.');
      await page.click(`${foodFold} > summary`);
      expect(await page.locator(`${foodFold} svg.chart-svg`).first().isVisible(), 'Pressing the bars summary should show the drawing.');
      await fits('the pet page with its bars opened');
      await Promise.all([page.waitForNavigation(), page.click('a[href^="/bars/pet_feeding__servings/food"]:has-text("Open food put out")')]);
      await fits('the food put out bars');
      const bars = page.locator('svg.chart-svg[role="group"] a.chart-mark');
      expect(await bars.count() === 14, `Food put out per day should have 14 days, each a link; it has ${await bars.count()}.`);
      const todayBar = await bars.last().getAttribute('aria-label');
      expect(/\(so far\)/.test(todayBar), `Today's bar should say "so far" in words; it says "${todayBar}".`);
      await Promise.all([page.waitForNavigation(), page.click('.chart-ranges a:has-text("By week")')]);
      await fits('the food put out bars by week');
      expect(await page.locator('.chart-ranges a[aria-current="page"]').first().innerText() === 'By week', 'By week should be marked as chosen.');
      const main = await text('main');
      expect(main.includes('put out') && !/\bmissed\b/.test(main.replace('it does not mean anything was missed', '')), 'The bars should say what was put out and never call a week missed.');
      // Spent per month (decision 0128): Stock ins counted until a pressed Show, then the typed prices, at 320px.
      await goto('/bars/stock__movements/spending');
      await fits('Spent per month before Show');
      expect(!/\d\.\d\d [A-Z]{3}/.test(await text('main')), 'Spent per month should show no amount before Show.');
      await Promise.all([page.waitForNavigation(), page.click('button[data-show-bars]')]);
      await fits('Spent per month after Show');
      const spent = await text('main');
      expect(/\d\.\d\d [A-Z]{3} spent/.test(spent) && spent.includes('Each category on its own'), 'After Show, Spent per month should add up the typed prices and give each category its own bars.');
      expect(spent.includes('less 1.20 refunded'), 'After Show, the money back (decision 0133) should be said as "less 1.20 refunded", never as a smaller or negative bar.');
      await Promise.all([page.waitForNavigation(), page.click('.chart-ranges button:has-text("By week")')]);
      await fits('Spent per week after Show');
      expect((await text('main')).includes('Spent per week'), 'By week after Show should keep the amounts shown.');
      ok('spent per month at 320px: counted until Show, then the typed prices and each category, and By week keeps them shown (0128)');
      // One timeline (decision 0126): what happened, newest first, on the pet's page and its own page, at 320px.
      await goto('/t/pets__pets');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${c.pet}"]`)]);
      const tl = page.locator('section.timeline');
      expect(await tl.count() === 1, `${c.pet}'s page should end with one "What happened, newest first".`);
      expect(await tl.locator('.tl-month').count() >= 1, 'The timeline should have month headings.');
      const marks = await tl.locator('.tl-mark').allInnerTexts();
      expect(marks.includes('◆') && marks.includes('●'), `Weigh-ins and feedings should each show their own symbol; the marks are ${marks.join(' ')}.`);
      const tlText = await tl.innerText();
      expect(/Weigh-in/.test(tlText) && / since /.test(tlText), 'A weigh-in after another should say the change since it in words.');
      await Promise.all([page.waitForNavigation(), page.click('section.timeline a:has-text("Open the whole timeline")')]);
      await fits(`${c.pet}'s whole timeline`);
      expect(!(await html()).match(/<script src="(?!\/static\/common\.js")/), 'The timeline page should need no script of its own beyond the shared one.');
      ok(`calendars at 320px: ${c.pet}'s feeding month with today in words and a symbol, keyboard reaches the day, routines legend of 5, weights for the last year with the change in words, food put out by day and by week (0124), and what happened with symbols, months and the change since the weigh-in before (0126)`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkCompare() {  // Food and weight (decision 0151): two charts on one week axis, a week checked and taken back, at 320px
    const c = plan.compare;
    const fits = async (what) => {
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px ${what} is ${wide}px wide; it should not scroll sideways.`);
    };
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/t/pets__pets');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${c.pet}"]`)]);
      const card = page.locator('section[data-card^="compare:"]');
      expect(await card.count() === 1, `${c.pet}'s page should have one Food and weight card.`);
      const said = await card.innerText();
      const whose = c.pet.endsWith('s') ? `${c.pet}'` : `${c.pet}'s`;  // "Whiskers' weight", as the card says it
      expect(said.includes('Food put out is not food eaten.') && said.includes(`cannot tell why ${whose} weight changed`), 'The Food and weight card should say plainly that food put out is not food eaten and the chart cannot tell why the weight changed.');
      expect(said.includes('not feeding or medical advice'), 'The Food and weight card should say it is not feeding or medical advice.');
      expect(await card.locator('svg.chart-svg').count() === 2, `With enough checked weeks and weigh-ins, ${c.pet}'s card should draw two charts.`);
      expect(await card.locator('svg.chart-svg').first().isVisible(), 'The food chart should be visible at 320px.');
      expect(!/correlat/i.test(said), 'The card should never give a correlation.');
      await fits(`${c.pet}'s page with Food and weight`);
      await Promise.all([page.waitForNavigation(), card.locator('a:has-text("See food and weight by week")').click()]);
      await fits('the Food and weight page');
      const rows = await page.locator('table.compare-table tbody tr').count();
      expect(rows === 26, `Food and weight should list 26 weeks in its table; it lists ${rows}.`);
      const main = await text('main');
      expect(main.includes('No entries') && main.includes('Partial — not compared'), 'The table should mark weeks with no entries and partial weeks in words.');
      expect(!/\b0 g put out/.test(main), 'A week with no entries should never read as 0 g.');
      const check = page.locator('button[data-check-week]').first();
      const row = await check.evaluate((b) => b.closest('tr').id);
      await Promise.all([page.waitForNavigation(), check.click()]);
      expect((await text('main')).includes('Checked as complete'), 'Pressing Check as complete should say so.');
      await fits('the Food and weight page after checking a week');
      await Promise.all([page.waitForNavigation(), page.click(`tr[id="${row}"] button[data-uncheck-week]`)]);
      expect((await text('main')).includes('Taken back'), 'Pressing Take back should say the week is no longer checked.');
      ok(`food and weight at 320px: ${whose} card says food put out is not food eaten and draws two charts, the page lists ${rows} weeks with no entries and partial weeks in words, and a week is checked and taken back (0151)`);
      // Do you know why? (decision 0171): the change noticed in complete weeks, answered Yes with a note, on the
      // timeline, undone; then "That doesn't look right" goes to the weeks, and is undone there. All at 320px.
      await goto('/t/pets__pets');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${c.pet}"]`)]);
      const asked = page.locator('section[data-card^="compare:"] [data-question]');
      expect(await asked.count() === 1, `${c.pet}'s Food and weight card should ask "Do you know why?" about the change in the Smiths' records.`);
      const question = await asked.innerText();
      expect(question.includes('Noticed in the records') && question.includes('This does not say why'), 'The question should show the records and say it does not say why.');
      expect(!/because|caused|correlat/i.test(question), 'The question should never claim a cause.');
      expect(await asked.locator('[data-no-secrets]').count() === 1, 'The note box should carry the calm line about passwords and ID numbers (decision 0146).');
      await fits(`${c.pet}'s page asking "Do you know why?"`);
      await asked.locator('input[name="answer"][value="yes"]').check();
      await asked.locator('input[name="note"]').fill('Browser check: a made-up change of food');
      await Promise.all([page.waitForNavigation(), asked.locator('button[data-question-save]').click()]);
      let answered = await text('main');
      expect(answered.includes('Saved your answer: Yes.'), 'Saving Yes with a note should say so.');
      expect(answered.includes('Do you know why? Yes · Browser check: a made-up change of food'), `The answer should be on ${c.pet}'s timeline.`);
      expect(await page.locator('[data-question]').count() === 0, 'Once answered, the same weeks should not be asked about again.');
      await fits(`${c.pet}'s page with a remembered answer`);
      await Promise.all([page.waitForNavigation(), page.click('button[data-question-undo]')]);
      answered = await text('main');
      expect(answered.includes('Undone.') && await page.locator('[data-question]').count() === 1, 'Undo should take the answer off and ask again.');
      await page.locator('[data-question] input[name="answer"][value="looks_wrong"]').check();
      await Promise.all([page.waitForNavigation(), page.click('button[data-question-save]')]);
      expect(page.url().includes('/compare/') && page.url().endsWith('-weeks'), 'That doesn\'t look right should go to the weeks, to check them.');
      expect((await text('main')).includes('Check the weeks below'), 'That doesn\'t look right should say how to check the weeks.');
      await fits('the Food and weight page after "That doesn\'t look right"');
      await Promise.all([page.waitForNavigation(), page.click('button[data-question-undo]')]);
      expect(await page.locator('[data-question]').count() === 1, 'Undo of "That doesn\'t look right" should ask again.');
      ok(`do you know why at 320px: ${whose} card noticed a change in complete weeks, Yes with a note went to the timeline and was undone, and "That doesn't look right" (looks_wrong) went to the weeks and was undone (0171)`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkVisits() {  // Doctor and other visits (decision 0181): Add a visit from a person's page at 320px, that person already chosen
    const v = plan.visits;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/t/people__people');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${v.person}"]`)]);
      const personUrl = new URL(page.url()).pathname;
      await page.click('details.tools-more summary');  // on a phone the Add buttons fold under More (decision 0156)
      await Promise.all([page.waitForNavigation(), page.click(`details.tools-more a:has-text("${v.button}")`)]);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the ${v.button} form is ${wide}px wide; it should not scroll sideways.`);
      const chosen = await page.locator('#f-person option:checked').innerText();
      expect(chosen.includes(v.person), `${v.button} from ${v.person}'s page should have ${v.person} chosen; it has "${chosen}".`);
      await page.selectOption('#f-kind', { index: 1 });
      await page.fill('#f-reason', v.reason);
      await submit('button[name=then][value=back]');
      expect(new URL(page.url()).pathname === personUrl, `Saving a visit should come back to ${v.person}'s page.`);
      expect(!(await html()).includes(v.reason), `${v.person}'s page showed the reason for a visit before Show was pressed.`);
      const line = await page.locator('section.timeline').innerText();
      expect(/\d+ visits? recorded on /.test(line) && !line.includes(v.reason), `${v.person}'s timeline should say only how many visits a day before Show; it says "${line.slice(0, 120)}".`);
      const pwide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(pwide <= 320, `At 320px ${v.person}'s page with visits is ${pwide}px wide; it should not scroll sideways.`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    ok(`Add a visit at 320px: ${v.person} already chosen, saved back to their page, the reason hidden before Show, fits the screen (0181)`);
  }

  async function checkWeightWatch() {  // "Tell me if the weight goes below" (decision 0183): one plain line, stopped for this crossing and undone, at 320px
    const w = plan.weightWatch;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/attention');
      const line = page.locator('[data-weight-line]');
      expect(await line.count() === 1, `Needs attention should show one weight line for ${w.pet}.`);
      const said = await line.innerText();
      expect(said.includes(`${w.pet} weighed`) && said.includes(`below the target weight of ${w.below} kg`), `The line should give the weight, the date and the bound: "${said}".`);
      expect(!/should|vet|healthy|advice|danger/i.test(said), 'The weight line should give no advice or conclusion.');
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px Needs attention with a weight line is ${wide}px wide; it should not scroll sideways.`);
      await Promise.all([page.waitForNavigation(), page.click('button[data-weight-stop]')]);
      expect(await page.locator('[data-weight-line]').count() === 0, 'Stop telling me about this one should take the line away.');
      await Promise.all([page.waitForNavigation(), page.click('button[data-weight-undo]')]);
      expect(await page.locator('[data-weight-line]').count() === 1, 'Undo should bring the weight line back.');
      ok(`weight watch at 320px: ${w.pet}'s weigh-in below the ${w.below} kg chosen is one plain line on Needs attention, stopped for this crossing and put back with Undo (0183)`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkOutcomes() {  // Month by month (decision 0185): never a zero without the household's word; said, taken back and undone, at 320px
    const o = plan.outcomes;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/');
      expect(await page.locator('#month-by-month a[href="/outcomes"]').count() === 1, 'Home should have one quiet Month by month link.');
      await goto('/outcomes');
      const section = page.locator(`#${o.section}`);
      const month = () => section.locator(`li[data-month="${o.month}"]`).innerText();
      expect((await month()).includes(o.notCounted), `Before anything is said, ${o.month} should read "${o.notCounted}"; it reads "${await month()}".`);
      expect(!/\b0 entries\b/.test(await section.innerText()), 'No month should read 0 entries before the household says every entry is in.');
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px Month by month is ${wide}px wide; it should not scroll sideways.`);
      await section.locator('summary').click();
      await section.locator('input[name=since]').fill(o.since);
      await section.locator('input[name=through]').fill(o.through);
      await submit(`#${o.section} button[data-outcome-save]`);
      expect((await text('[role=status]')).startsWith('Saved:'), `Saving should say "Saved:"; it says "${await text('[role=status]')}".`);
      const counted = await month();
      expect(/\d+ (entry|entries)/.test(counted) && !counted.includes(o.notCounted), `After saying every entry is in, ${o.month} should show a count; it reads "${counted}".`);
      await Promise.all([page.waitForNavigation(), page.click(`#${o.section} button[data-outcome-take-back]`)]);
      expect((await month()).includes(o.notCounted), 'Take this back should make the month not counted again.');
      await Promise.all([page.waitForNavigation(), page.click('button[data-outcome-undo]')]);
      expect((await month()) === counted, `Undo should put the count back ("${counted}"); it reads "${await month()}".`);
      const after = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(after <= 320, `At 320px Month by month with a notice is ${after}px wide; it should not scroll sideways.`);
      ok(`Month by month at 320px: ${o.month} not counted until said, then "${counted.split(' How worked out')[0]}", taken back and put back with Undo (0185)`);
      // How worked out (decision 0190): the counted month's own entries, as many as its number, at 320px.
      const number = Number(/(\d+) (entry|entries)/.exec(counted)[1]);
      await Promise.all([page.waitForNavigation(), section.locator(`li[data-month="${o.month}"] a[data-outcome-how]`).click()]);
      const listed = await page.locator('ol[data-outcome-entries] > li').count();
      expect(listed === number, `How worked out should list ${number} entries for ${o.month}; it lists ${listed}.`);
      const words = `${number} ${number === 1 ? 'entry' : 'entries'}`;
      expect((await text('[data-outcome-total]')).startsWith(words), `How worked out should start with "${words}".`);
      const how = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(how <= 320, `At 320px How worked out is ${how}px wide; it should not scroll sideways.`);
      // The printable view (decision 0190): no sideways scrolling, no button in print, one page on A4 and on Letter.
      await goto('/outcomes');
      await Promise.all([page.waitForNavigation(), page.click('a[data-outcome-print]')]);
      const sheet = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(sheet <= 320, `At 320px the printable Month by month is ${sheet}px wide; it should not scroll sideways.`);
      await page.emulateMedia({ media: 'print' });
      const buttons = await page.locator('button:visible, form:visible, header:visible').count();
      await page.emulateMedia({ media: 'screen' });
      expect(buttons === 0, `The printed Month by month should show no buttons, forms or menu; ${buttons} would print.`);
      for (const format of ['A4', 'Letter']) {
        await page.emulateMedia({ media: 'print' });  // as a printer sees it; page.pdf keeps an emulated screen
        const buf = await page.pdf({ format });
        await page.emulateMedia({ media: 'screen' });
        const pdf = buf.toString('latin1');
        const pages = (pdf.match(/\/Type\s*\/Page[^s]/g) || []).length;
        expect(pages === 1, `The printable Month by month should be one ${format} page for six months; it is ${pages}.`);
      }
      ok(`Month by month at 320px: How worked out lists the ${number} counted entries of ${o.month}, and the printable view has no buttons and is one A4 and one Letter page (0190)`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkMedicinePlan() {  // Medicine plan (decision 0184): planned times beside doses, never missed, closed until Show
    const d = plan.doses;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/t/people__people');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${d.person}"]`)]);
      const personId = new URL(page.url()).pathname.split('/').pop();
      await goto(`/t/medicine_plan__plans/new?person=${personId}`);
      await page.selectOption('#f-medication', { index: 1 });
      await page.fill('#f-times', '8:00 am, 8:00 pm');
      await Promise.all([page.waitForNavigation(), page.click('button[name=then][value=back]')]);
      await goto(`/calendar/medicine_doses__doses?subject=${personId}`);
      const cal = page.locator('section.cal-wrap[id^="cal-medicine_doses__doses-"]');
      expect(await cal.locator('td[aria-current="date"] .cal-chip.cal-planned').count() >= 1, "Today's cell should show the ◇ mark for a planned time.");
      expect(await cal.locator('td[aria-current="date"] .cal-chip.cal-recorded').count() === 1, "Today's cell should still show the ● mark for recorded doses.");
      expect((await cal.innerText()).includes("Planned in this person's medication plan"), 'The legend should say what ◇ means.');
      expect(!(await html()).includes(d.secret), `${d.person}'s Dose calendar sent the medicine before Show was pressed.`);
      expect(!/missed|overdue/i.test((await cal.innerText()).replace(/does not mean anything was missed/g, '')), 'The Dose calendar must never say a planned time was missed or overdue.');
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the Dose calendar with a plan is ${wide}px wide; it should not scroll sideways.`);
      await submit('button[data-show-calendar]');
      expect((await text('main')).includes('8:00 pm'), 'Show on the Dose calendar should list the planned times.');
      const shown = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(shown <= 320, `At 320px the shown Dose calendar with a plan is ${shown}px wide; it should not scroll sideways.`);
      await goto(`/daily/medicine_doses__doses?subject=${personId}`);  // a person's own mark, with Undo (decision 0329)
      await submit('button[data-show-details]');
      await submit('button[name=do][value=not_needed] >> nth=0');
      expect((await text('[data-plan-notice]')).includes('is marked as not needed this time'), 'Not needed this time should say what was marked.');
      const marked = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(marked <= 320, `At 320px the day page with a marked time is ${marked}px wide; it should not scroll sideways.`);
      await submit('button[name=do][value=undo]');
      expect((await text('[data-plan-notice]')).includes('no longer marked'), 'Undo should take the mark off a planned time.');
      ok('medicine plan at 320px: planned times beside the doses on the Dose calendar, medicine and times only after Show, never missed or overdue, and Not needed this time with Undo (0184, 0329)');
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkDoses() {  // Medicine doses (decision 0120): Record a dose at 320px, medicine behind Show, repeat asks
    const d = plan.doses;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/t/people__people');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${d.person}"]`)]);
      const personUrl = new URL(page.url()).pathname;
      expect((await text('main')).includes('Medicine given today'), `${d.person}'s page should show "Medicine given today".`);
      expect(!(await html()).includes(d.secret), `${d.person}'s page sent the medication detail before Show was pressed.`);
      await Promise.all([page.waitForNavigation(), page.click('a[data-add-entry]')]);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the Record a dose form is ${wide}px wide; it should not scroll sideways.`);
      expect(!(await html()).includes(d.secret), 'The Record a dose form sent the medication detail before Show was pressed.');
      expect(await page.inputValue('#f-amount') === '', 'Record a dose must not fill in an amount from an earlier dose.');
      await page.selectOption('#f-medication', { index: 1 });  // nothing is chosen from an earlier dose (decision 0123)
      await page.click('[data-reveal-link]');
      await page.locator('#f-medication-shown', { hasText: d.secret }).waitFor({ timeout: 5000 });
      await submit('button[name=then][value=back]');
      expect(new URL(page.url()).pathname === personUrl, `Saving a dose should come back to ${d.person}'s page.`);
      expect((await text('main')).includes('1 dose entry recorded today'), 'After saving, the page should say "1 dose entry recorded today".');
      await Promise.all([page.waitForNavigation(), page.click('a[data-add-entry]')]);
      await page.selectOption('#f-medication', { index: 1 });
      await Promise.all([page.waitForNavigation(), page.click('button[name=then][value=back]')]);
      expect((await text('#confirm-box')).includes(d.repeat), `A second dose straight away should ask: "${d.repeat}".`);
      expect((await text('#confirm-save')) === d.keep, `The repeat question's button should say "${d.keep}".`);
      await submit('#confirm-save');
      expect((await text('main')).includes('2 dose entries recorded today'), 'Keep this as another dose should save the second dose.');
      await Promise.all([page.waitForNavigation(), page.click('text=Dose history')]);
      expect(!(await html()).includes(d.secret), 'The dose history sent the medication detail before Show details was pressed.');
      await submit('button[data-show-details]');
      expect((await html()).includes(d.secret), 'Show details on the dose history should show the medicine.');
      const pwide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(pwide <= 320, `At 320px the dose history is ${pwide}px wide; it should not scroll sideways.`);
      // Dose calendar and private list (decision 0121): ● and a count until Show, never a link that opens it.
      await goto(personUrl);
      const cal = page.locator('section.cal-wrap[id^="cal-medicine_doses__doses-"]');
      expect(await cal.count() === 1, `${d.person}'s page should show this month's Dose calendar.`);
      expect(/\d+ doses recorded/.test(await cal.locator('.cal-summary').innerText()), 'The Dose calendar should say how many doses were recorded this month.');
      expect(await cal.locator('td[aria-current="date"] .cal-chip.cal-recorded').count() === 1, "Today's cell should show the ● mark for today's doses.");
      expect(!(await html()).includes(d.secret), `${d.person}'s Dose calendar sent the medicine before Show was pressed.`);
      expect(!(await cal.innerText()).includes(d.person), `${d.person}'s Dose calendar named them before Show was pressed (decision 0123).`);
      const cwide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(cwide <= 320, `At 320px ${d.person}'s page with the Dose calendar is ${cwide}px wide; it should not scroll sideways.`);
      const doseLine = await page.locator('section.timeline').innerText();  // decision 0126: how many a day until Show
      expect(/\d+ doses? recorded on /.test(doseLine) && !doseLine.includes(d.secret), `${d.person}'s timeline should say only how many doses a day before Show; it says "${doseLine.slice(0, 120)}".`);
      await submit('button[data-show-calendar]');
      expect((await html()).includes(d.secret), 'Show on the Dose calendar should list each day\'s medicine.');
      const shwide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(shwide <= 320, `At 320px the shown Dose calendar is ${shwide}px wide; it should not scroll sideways.`);
      await goto('/t/medicine_doses__doses?show=1');
      const listed = await text('main');
      expect(listed.includes('Private history — press Show to see it.'), 'The list of every dose should say "Private history — press Show to see it." before Show.');
      expect(!listed.includes(d.person) && !(await html()).includes(d.secret), 'The list of every dose named who or what before Show was pressed.');
      await submit('button[data-show-list]');
      expect((await text('main')).includes(d.person), 'Show on the list of every dose should list who was given each dose.');
      const lwide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(lwide <= 320, `At 320px the shown dose list is ${lwide}px wide; it should not scroll sideways.`);
      await goto('/');
      const home = await text('main');
      expect(!home.includes('Medicine doses') && !home.includes('Medicine given'), 'Home should never list medicine doses.');
      ok(`medicine doses at 320px: recorded from ${d.person}'s page, medicine only on Show, a repeat asked first, not on Home; Dose calendar and list show counts until Show (0121)`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkFuelDistance() {  // Fuel and distance (decision 0197): month by month at 320px, a month taken back and checked again
    const f = plan.fuelDistance;
    const fits = async (what) => {
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px ${what} is ${wide}px wide; it should not scroll sideways.`);
    };
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/t/vehicles__vehicles');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${f.vehicle}"]`)]);
      const card = page.locator('section[data-card="compare:vehicle_running__fuel:distance"]');
      expect(await card.count() === 1, `${f.vehicle}'s page should have one Fuel and distance card.`);
      const said = await card.innerText();
      expect(said.includes('It is not the fuel') && said.includes('not driving or servicing advice'), 'The Fuel and distance card should say fuel put in is not fuel used and that it is not advice.');
      expect(said.includes('L per 100 km'), `The Smiths' checked months should be compared in L per 100 km on ${f.vehicle}'s card.`);
      expect(!/\b(because|caused|due to|correlat)/i.test(said), 'The Fuel and distance card should never claim a cause.');
      expect(await card.locator('svg.chart-svg').count() === 3, `With months to compare, ${f.vehicle}'s card should draw three charts.`);
      await fits(`${f.vehicle}'s page with Fuel and distance`);
      await Promise.all([page.waitForNavigation(), card.locator('a:has-text("See fuel and distance by month")').click()]);
      await fits('the Fuel and distance page');
      const rows = await page.locator('table.compare-table tbody tr').count();
      expect(rows === 6, `Fuel and distance should list 6 months in its table; it lists ${rows}.`);
      const takeBack = page.locator('button[data-uncheck-month]').first();
      const row = await takeBack.evaluate((b) => b.closest('tr').id);
      await Promise.all([page.waitForNavigation(), takeBack.click()]);
      expect((await text('main')).includes('Taken back'), 'Pressing Take back should say the month is no longer checked.');
      expect((await page.locator(`tr[id="${row}"]`).innerText()).includes('Partial — not compared'), 'A month taken back should read "Partial — not compared".');
      await fits('the Fuel and distance page after taking a month back');
      await Promise.all([page.waitForNavigation(), page.click(`tr[id="${row}"] button[data-check-month]`)]);
      expect((await text('main')).includes('Checked as complete'), 'Pressing Check as complete should say so.');
      expect((await page.locator(`tr[id="${row}"]`).innerText()).includes('L per 100 km'), 'A month checked again should be compared again.');
      ok(`fuel and distance at 320px: ${f.vehicle}'s card says fuel put in is not fuel used and draws three charts, the page lists ${rows} months, and a month is taken back and checked again (0197)`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 900 });
    }
  }

  async function checkRunning() {  // Vehicle running log (decision 0111): a lower reading asks first, quotes behind Show
    const r = plan.running;
    await goto('/t/vehicles__vehicles');
    await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${r.vehicle}"]`)]);
    const carUrl = new URL(page.url()).pathname;
    expect((await text('main')).includes(`Last recorded: ${r.last}`), `${r.vehicle}'s page should say "Last recorded: ${r.last}".`);
    await Promise.all([page.waitForNavigation(), page.click(`a:has-text("Add to Odometer readings")`)]);
    expect(await page.inputValue('#f-unit') === 'km', 'A new reading should start in the household\'s usual unit, km.');
    await page.fill('#f-read_at', r.at);
    await page.fill('#f-distance', r.lower);
    await Promise.all([page.waitForNavigation(), page.click('form.record button[name=then][value=back]')]);
    const asked = await text('#confirm-box');
    expect(asked.includes('This is lower than the last reading.'), `A lower reading should ask first; the page says "${asked}".`);
    await Promise.all([page.waitForNavigation(), page.click('#confirm-save')]);
    expect(new URL(page.url()).pathname === carUrl, `Save as entered should go back to ${r.vehicle}'s page; it is at ${page.url()}.`);
    expect((await text('main')).includes(`${r.readings} readings recorded`), `After Save as entered the vehicle should have ${r.readings} readings.`);
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px ${r.vehicle}'s page is ${wide}px wide; it should not scroll sideways.`);
      await goto('/t/vehicles__services');
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${r.service}"]`)]);
      expect(!(await html()).includes(r.amount), 'The service page sent an estimated cost before Show was pressed.');
      await page.click('button:has-text("Show estimated cost and scope")');
      await page.locator('#under-vehicle_running__estimates span', { hasText: r.amount }).waitFor({ timeout: 5000 }).catch(() => {});
      expect((await text('#under-vehicle_running__estimates')).includes(r.amount), 'Show estimated cost and scope did not show the quotes.');
      const swide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(swide <= 320, `At 320px the service page is ${swide}px wide; it should not scroll sideways.`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    ok(`vehicle running log: a lower reading asked first, saved as entered; quotes shown only on Show; fits 320 pixels`);
  }

  async function checkDrills() {  // Think it through (decision 0108): a step, Continue later, own words behind Show
    const d = plan.drills;
    await goto('/drills/readiness');
    expect((await text('.drill-first')).includes(`first: ${d.number}`), `Think it through should name the emergency number ${d.number} first.`);
    await Promise.all([page.waitForNavigation(), page.click(`a[href="/drills/readiness/${d.scenario}"]`)]);
    expect((await text('main')).includes('Sources and local limits'), 'A drill should list its sources.');
    await submit('.drill-start button[type=submit]');
    await page.setViewportSize({ width: 320, height: 800 });
    const wide = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(wide <= 321, `A drill step is ${wide} pixels wide on a 320-pixel screen.`);
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.check('input[name=choice][value=plan]');
    await page.fill('#own_words', d.words);
    await submit('button[name=action][value=later]');
    expect((await text('[role=status]')).includes('it is not marked as practised yet'), 'Continue later should say it is not marked as practised.');
    await submit('.drill-start button[type=submit]');
    expect((await text('main')).includes(d.record), `Step 2 should offer the household's own record "${d.record}".`);
    expect(!(await page.isChecked('input[name=record]:not([value=""])')), 'A record must not be chosen before the person chooses it.');
    for (let step = 2; step <= d.steps; step++) {
      await page.check('input[name=choice][value=check]');
      await submit('button[name=action][value=next]');
    }
    await submit('button:text-is("Save this practice")');
    expect((await text('[role=status]')).startsWith('Practised on'), 'Saving the practice should confirm "Practised on … · Look again on …".');
    expect(!(await html()).includes(d.words), 'The practice page sent the household\'s own words before Show was pressed.');
    await page.locator('button.secret').first().click();
    await page.locator('span', { hasText: d.words }).waitFor({ timeout: 5000 }).catch(() => {});
    expect((await text('main')).includes(d.words), 'Pressing Show did not show the household\'s own words.');
    ok(`drills: "${d.scenario}" names ${d.number}, Continue later is not practised, "${d.record}" offered not chosen, saved with own words behind Show, fits 320 pixels`);
  }

  async function checkBills() {  // Bills and insurance (decision 0117): nothing moves until chosen; Move, then Transfer back
    const b = plan.bills;
    await goto('/t/bills_insurance__commitments');
    expect((await text('#moves-choice')).includes(b.title), `The Bills list should say "${b.title}" before anything moves.`);
    let attention = (await (await page.goto(base + '/attention')).text());
    expect(attention.includes(b.earlier), `Before a choice, Needs attention should still remind about "${b.earlier}" from Vehicles.`);
    await goto('/t/bills_insurance__commitments');
    await submit('#moves-review');
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px Review and move is ${wide}px wide; it should not scroll sideways.`);
      expect((await text('main')).includes('permanent ID'), 'Review and move should show each record\'s permanent ID.');
      await submit('button[data-move]');
      expect((await text('#moves-done')).includes(b.done), `After Move the page should say "${b.done}".`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    attention = await (await page.goto(base + '/attention')).text();
    expect(!attention.includes(b.earlier), `After Move, Needs attention still reminds about "${b.earlier}" from Vehicles.`);
    expect(attention.includes(b.name), `After Move, Needs attention should remind about "${b.name}" from Bills.`);
    await goto('/t/vehicles__insurance');
    await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${b.earlier}"]`)]);
    expect((await text('[data-reminder="source_moved"]')).includes('Insurance reminder is in Bills and insurance'),
      'The earlier Vehicle insurance record should say its reminder is in Bills and insurance.');
    await submit('[data-reminder="source_moved"] button[data-reminder-button]');
    attention = await (await page.goto(base + '/attention')).text();
    expect(attention.includes(b.earlier), `After Transfer back, Needs attention should remind about "${b.earlier}" from Vehicles again.`);
    ok(`bills: "${b.earlier}" stays in Vehicles until chosen, moves to Bills with one reminder, fits 320px, and Transfer back returns it`);
  }

  async function switchModule(name, on) {  // Settings: tick or untick one module, then Save settings
    await goto('/settings/home');
    await page.setChecked(`input[name=modules][value=${name}]`, on);
    await submit('button[type=submit]:has-text("Save settings")');
  }

  async function checkOptionalLink() {  // Utilities with Our home off (decision 0115): the meter link is kept, unseen
    const o = plan.optional;
    await switchModule('home_layout', false);
    await goto('/t/utilities__services');
    let words = await text('main');
    expect(words.includes(o.kept), `With Our home off, the Utilities list should say "${o.kept}".`);
    expect(!(await html()).includes(o.meter), `With Our home off, the Utilities list still names the meter "${o.meter}".`);
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${o.service}"]`)]);
      const recordUrl = new URL(page.url()).pathname;
      await editRecord();
      expect(!(await page.locator('select[name=meter]').count()), 'With Our home off, the service still offers a meter picker.');
      expect((await text('#f-meter-note')) === o.keptHelp, `The service should say "${o.keptHelp}" where the picker was.`);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the service page is ${wide}px wide; it should not scroll sideways.`);
      await page.focus('#f-name');
      let reached = false;
      for (let i = 0; i < 30 && !reached; i++) {
        await page.keyboard.press('Tab');
        const at = await page.evaluate(() => document.activeElement && (document.activeElement.id || document.activeElement.textContent));
        if (at === 'f-meter-note') reached = true;
        if (at && at.includes('Save changes')) break;
      }
      expect(reached, 'The keyboard should reach the saved-link words before Save changes.');
      await page.fill('#f-name', `${o.service} (checked)`);
      await submit('button[type=submit]:has-text("Save changes")');
      expect(new URL(page.url()).pathname === recordUrl && !(await page.locator('#record-form').count()),
             'After Save changes the service should be back on its read view.');
      await goto(recordUrl + '?mode=edit');
      expect((await text('#f-meter-note')) === o.keptHelp, 'Saving another field should keep the saved meter link.');
      await goto('/t/utilities__services/new');
      expect((await text('#f-meter-note')) === o.offHelp, `A new service should say "${o.offHelp}" before Save.`);
      const nwide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(nwide <= 320, `At 320px the new service form is ${nwide}px wide; it should not scroll sideways.`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    await switchModule('home_layout', true);
    await goto('/t/utilities__services');
    words = await text('main');
    expect(words.includes(o.meter), `With Our home on again, the service should show its same meter "${o.meter}".`);
    ok(`optional link: with Our home off "${o.service}" keeps its meter link unseen, fits 320px, keyboard reaches the words; on again it shows "${o.meter}"`);
  }

  async function checkPrivateDetail() {
    const p = plan.private;
    await goto('/t/people__important_info');
    expect(!(await html()).includes(p.secret), 'The Important details list sent a private detail to the browser before Show was pressed.');
    const row = page.locator('tr', { hasText: p.person });
    await row.locator('button.secret').click();
    await row.locator('span', { hasText: p.secret }).waitFor({ timeout: 5000 }).catch(() => {});
    expect((await row.innerText()).includes(p.secret), `Pressing Show beside ${p.person} did not show the private detail.`);
    await Promise.all([page.waitForNavigation(), row.locator('a', { hasText: 'Open' }).click()]);
    const recordUrl = new URL(page.url()).pathname;
    expect(!(await html()).includes(p.secret), 'Opening the record sent the private detail before Show was pressed.');
    expect(!(await page.locator('#record-form').count()), 'A record should open on its summary, without its form (decision 0148).');
    const summaryShow = page.locator('#sec-summary button[data-reveal]');
    expect(await summaryShow.count() === 1, 'The summary should offer Show for the private detail.');
    await keys(recordUrl);
    await summaryShow.focus();
    await page.keyboard.press('Enter');  // Show with the keyboard: the words appear where the keyboard is (0204)
    await page.locator('#sec-summary', { hasText: p.secret }).waitFor({ timeout: 5000 }).catch(() => {});
    expect((await text('#sec-summary')).includes(p.secret), 'Show in the summary did not show the private detail.');
    const shownAt = await page.evaluate(() => (document.activeElement ? document.activeElement.textContent : ''));
    expect(shownAt.includes(p.secret), `After Show with the keyboard, the keyboard should be on the private detail; it is on "${shownAt}".`);
    await goto(recordUrl);
    expect(!(await html()).includes(p.secret), 'After Show the private detail stayed in the page when it was opened again.');
    await editRecord();
    expect(!(await html()).includes(p.secret), 'Edit sent the private detail before "Show private detail" was pressed.');
    expect(await page.isVisible('text=Show private detail'), 'The record does not offer "Show private detail".');
    // A save refused for another answer must keep the private detail closed, so the next save keeps it too.
    await page.selectOption('#f-kind', '');
    refusalExpected = true;  // this one save is meant to be refused (422), so it is not a problem
    const [refused] = await Promise.all([page.waitForNavigation(), page.click('button[type=submit]:has-text("Save changes")')]);
    refusalExpected = false;
    expect(refused.status() === 422, `Saving with "Kind" left blank should answer 422 (refused), not ${refused.status()}.`);
    expect(await page.isVisible('#error-summary'), 'Saving with "Kind" left blank should be refused, but was not.');
    expect(await page.isVisible('text=Show private detail'), 'After a refused save the private detail came back open and empty.');
    await page.selectOption('#f-kind', 'other');
    await submit('button[type=submit]:has-text("Save changes")');
    await goto(recordUrl + '?mode=edit');
    expect(await page.inputValue('#f-kind') === 'other', 'Changing the kind of detail was not saved.');
    await page.click('text=Show private detail');
    await page.locator('#f-detail').waitFor({ state: 'visible' });
    const value = await page.inputValue('#f-detail');
    expect(value.includes(p.secret), `Saving another field lost the private detail: it now reads "${value}".`);
    ok('private detail: hidden in the list and the record, shown on Show, kept when another field is saved');
  }

  async function checkRecordGrid() {  // a record reads first, its cards on a grid that uses the screen (decision 0148)
    const g = plan.grid;
    const columns = () => page.evaluate(() => {
      const grid = document.querySelector('#record-cards');
      return grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length : 0;
    });
    const tops = () => page.evaluate(() => [...document.querySelectorAll('#record-cards > section')].map((s) => s.getBoundingClientRect().top));
    // Record pages fit the screen (decision 0156): the grid's columns and the columns the first row fills.
    const firstRow = () => page.evaluate(() => {
      const grid = document.querySelector('#record-cards');
      const columns = getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length;
      const cards = [...grid.children];
      const top = cards[0].getBoundingClientRect().top;
      const step = (grid.getBoundingClientRect().width + 16) / columns;
      const row = cards.filter((c) => Math.abs(c.getBoundingClientRect().top - top) < 2);
      const used = row.reduce((sum, c) => sum + Math.round((c.getBoundingClientRect().width + 16) / step), 0);
      return { columns, used, cards: row.map((c) => c.dataset.card), more: cards.length > row.length };
    });
    await goto('/t/pets__pets');
    await Promise.all([page.waitForNavigation(), page.click(`a[aria-label="Open ${g.pet}"]`)]);
    const petUrl = new URL(page.url()).pathname;
    expect(!(await page.locator('#record-form').count()), `${g.pet}'s page should open on its summary, without the form.`);
    const summary = await text('#sec-summary');
    expect(summary.includes(g.weight), `${g.pet}'s summary should say the latest weight "${g.weight}"; it says "${summary}".`);
    expect(summary.includes(g.change), `${g.pet}'s summary should say the change since the weigh-in before, "${g.change}".`);
    expect((await text('#sec-details')).includes('Microchip number'), 'The microchip number should be under Details, at the end.');
    try {
      await page.setViewportSize({ width: 1600, height: 900 });
      const wide = await columns();
      expect(wide > 1, `At 1600px ${g.pet}'s cards should sit in more than one column; they sit in ${wide}.`);
      const atTop = await tops();
      expect(atTop.length > 2 && atTop[1] === atTop[0], 'At 1600px the second card should sit beside the summary.');
      await page.setViewportSize({ width: 320, height: 800 });
      const narrow = await columns();
      expect(narrow === 1, `At 320px ${g.pet}'s cards should be in one column; they are in ${narrow}.`);
      const sideways = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(sideways <= 320, `At 320px ${g.pet}'s page is ${sideways}px wide; it should not scroll sideways.`);
      const order = await tops();
      expect(order.every((top, i) => i === 0 || top > order[i - 1]), 'At 320px the cards should read top to bottom in page order.');
      // On a phone the summary's first facts are on the first screen; Edit and More sit under the name (decision 0156).
      await page.setViewportSize({ width: 320, height: 640 });
      await goto(petUrl);
      const phone = await page.evaluate(() => {
        const box = (selector) => { const e = document.querySelector(selector); return e ? e.getBoundingClientRect() : null; };
        const fact = box('#sec-summary dl.facts > div');
        return { summary: box('#sec-summary').top, fact: fact ? fact.bottom : 9999, edit: box('#edit-record').bottom,
                 more: box('.tools-more > summary'), skip: box('#skip-to').height,
                 weight: box('#sec-summary [data-measure]'), own: box('#sec-summary [data-fact]'), page: document.documentElement.clientHeight,
                 watched: box('#sec-summary [data-watched]'), coming: box('#sec-summary .coming li'),
                 comingText: (document.querySelector('#sec-summary .coming li') || {}).textContent || '' };
      });
      // The latest weight is the summary's first line, fully on the first screen without scrolling (decision 0157).
      expect(phone.weight && phone.weight.top >= 0 && phone.weight.bottom <= phone.page,
             `At 320x640 ${g.pet}'s latest weight should be fully on the first screen; it ends at ${phone.weight ? Math.round(phone.weight.bottom) : 'nowhere'}px of ${phone.page}px.`);
      expect(!phone.own || phone.own.top >= phone.weight.bottom - 1, `${g.pet}'s latest weight should come before the list's own facts in the summary.`);
      // Something due today is read without scrolling: the first linked date ends on the first screen, after the
      // latest weight and the pet's own watched date (decision 0168).
      expect(phone.comingText.includes(g.dueToday), `${g.pet}'s first Coming up line should be "${g.dueToday}"; it is "${phone.comingText.trim()}".`);
      expect(phone.coming && phone.coming.top >= 0 && phone.coming.bottom <= phone.page,
             `At 320x640 "${g.dueToday}" should be fully on the first screen; it ends at ${phone.coming ? Math.round(phone.coming.bottom) : 'nowhere'}px of ${phone.page}px.`);
      expect(phone.watched && phone.watched.top >= phone.weight.bottom - 1 && phone.coming.top >= phone.watched.bottom - 1,
             `${g.pet}'s summary should read latest weight, then its own due date, then Coming up (decisions 0157 and 0168).`);
      expect(phone.summary < 640 && phone.fact <= 640,
             `At 320x640 ${g.pet}'s summary should start, with its first fact, on the first screen; it starts at ${Math.round(phone.summary)}px and the first fact ends at ${Math.round(phone.fact)}px.`);
      expect(phone.edit < phone.summary && phone.more && phone.more.height > 0 && phone.more.bottom < phone.summary,
             'At 320px Edit and More should sit above the summary.');
      expect(phone.skip <= 1, 'At 320px Skip to should stay out of sight until it has the keyboard.');
      await page.click('.tools-more > summary');
      expect(await page.locator('#arrange-page-more').isVisible(), 'At 320px More should open to show Arrange this page.');
      await page.focus('#skip-to a');
      expect((await page.evaluate(() => document.querySelector('#skip-to').getBoundingClientRect().height)) > 1,
             'At 320px Skip to should show when it has the keyboard.');
      ok(`record page at 320x640 (0156): ${g.pet}'s summary starts at ${Math.round(phone.summary)}px with its first fact by ${Math.round(phone.fact)}px and its latest weight by ${Math.round(phone.weight.bottom)}px (0157); Edit and More above it, Skip to shown on focus`);
      // Each vehicle's first linked date ends on the first screen too (decision 0168).
      await goto('/t/vehicles__vehicles');
      const vehicles = await page.$$eval('a[aria-label^="Open "]', (links) => links.map((a) => a.getAttribute('href')));
      expect(vehicles.length > 0, 'The example household should have a vehicle to check at 320x640.');
      const ends = [];
      for (const href of vehicles) {
        await goto(href);
        const first = await page.evaluate(() => { const e = document.querySelector('#sec-summary .coming li'); return e ? e.getBoundingClientRect().bottom : null; });
        if (first === null) continue;
        expect(first <= 640, `At 320x640 the first Coming up line on ${href} ends at ${Math.round(first)}px; it should end on the first screen.`);
        ends.push(Math.round(first));
      }
      expect(ends.length > 0, 'At least one example vehicle should have something coming up to check at 320x640.');
      ok(`record page at 320x640 (0168): "${g.dueToday}" ends at ${Math.round(phone.coming.bottom)}px, after the weight and own date; vehicles' first linked dates end by ${Math.max(...ends)}px`);
      // No blank grid cell in the first row at common screen widths.
      const rows = [];
      for (const width of [1280, 1440, 1600, 1920]) {
        await page.setViewportSize({ width, height: 900 });
        await goto(petUrl);
        const row = await firstRow();
        expect(!row.more || row.used === row.columns,
               `At ${width}px the first row of ${g.pet}'s cards (${row.cards.join(', ')}) fills ${row.used} of ${row.columns} columns; none should be blank.`);
        rows.push(`${width}px ${row.cards.join('+')} (${row.used}/${row.columns})`);
      }
      ok(`record page grid (0156): no blank cell in the first row at ${rows.join(', ')}`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    // Quick add from the chart's own card, then Edit and Save changes come back to the summary.
    await Promise.all([page.waitForNavigation(), page.click('#sec-chart-1 a.button')]);
    expect(await page.locator('#record-form').count() === 1, 'The weigh-in card\'s Add button should open the weigh-in form.');
    await goto(petUrl);
    await editRecord();
    await page.fill('#f-breed', g.breed);
    await submit('button[type=submit]:has-text("Save changes")');
    expect(new URL(page.url()).pathname === petUrl && !(await page.locator('#record-form').count()),
           'After Save changes the page should be back on the summary.');
    expect((await text('[role=status]')).includes('Saved.'), 'After Save changes the page should say "Saved.".');
    expect((await text('#sec-summary')).includes(g.breed), 'The summary should show the breed just saved.');
    ok(`record page (0148): ${g.pet} opens on a summary with "${g.weight}", cards in several columns at 1600px and one at 320px, quick add in its card, Edit and Save return to the summary`);
    await checkArrange(petUrl);
  }

  async function checkArrange(petUrl) {  // Arrange this page (decision 0149): keyboard only, saved for every pet, then put back
    const g = plan.grid;
    const order = () => page.evaluate(() => [...document.querySelectorAll('#record-cards > section')].map((s) => s.dataset.card));
    await goto(petUrl);
    const before = await order();
    await page.focus('#arrange-page');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    expect(new URL(page.url()).search === '?mode=arrange', 'Arrange this page should open the arrange view.');
    try {
      await page.setViewportSize({ width: 320, height: 800 });
      const sideways = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(sideways <= 320, `At 320px the arrange view is ${sideways}px wide; it should not scroll sideways.`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    await page.focus('button[aria-label="Move Details earlier"]');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    await page.focus('button[aria-label="Hide History"]');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    expect((await text('#arrange-hidden')).includes('History'), 'A hidden card should be listed at the bottom with Show.');
    // A width the household presses is kept at every screen width, even the card's own (decision 0156).
    await page.focus('button[aria-label="Summary 2 columns wide"]');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    await Promise.all([page.waitForNavigation(), page.click('#arrange-done')]);
    await page.setViewportSize({ width: 1600, height: 900 });  // three columns beside the menu (decision 0374)
    await page.reload();
    const kept = await page.evaluate(() => {
      const grid = document.querySelector('#record-cards');
      const columns = getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length;
      const step = (grid.getBoundingClientRect().width + 16) / columns;
      return { columns, span: Math.round((document.querySelector('#sec-summary').getBoundingClientRect().width + 16) / step) };
    });
    await page.setViewportSize({ width: 1280, height: 720 });
    expect(kept.columns === 3 && kept.span === 2, `At 1600px a Summary set to 2 columns should stay 2 of 3 columns wide; it is ${kept.span} of ${kept.columns}.`);
    const after = await order();
    expect(after.indexOf('details') === before.indexOf('details') - 1,
           `After Move earlier and a reload, Details should sit one card earlier: ${before.join(', ')} became ${after.join(', ')}.`);
    expect(!after.includes('history'), 'After Hide and a reload, History should not be on the page.');
    expect(!(await page.locator('.arrange-tools').count()), 'After Done the arrange buttons should be gone.');
    await goto(petUrl + '?mode=arrange');
    await page.focus('#arrange-reset');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    await goto(petUrl);
    const reset = await order();
    expect(reset.join() === before.join(), `Put back as it was should restore ${before.join(', ')}; the page has ${reset.join(', ')}.`);
    ok(`arrange this page (0149, 0156): ${g.pet}'s Details moved earlier, History hidden and Summary set to 2 columns with the keyboard, kept after a reload (2 of 3 columns at 1600px), then put back as it was`);
  }

  async function checkArrangeHome() {  // Arrange Home (decision 0153): one card grid, arranged with the keyboard, kept after a reload, then put back
    const order = () => page.evaluate(() => [...document.querySelectorAll('#home-cards > section')].map((s) => s.dataset.card));
    const fits = async (what) => {
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px ${what} is ${wide}px wide; it should not scroll sideways.`);
    };
    await goto('/');
    const before = await order();
    expect(before.includes('needs-attention') && before.indexOf('needs-attention') > 0, `Home should show Needs attention after another card; it shows ${before.join(', ')}.`);
    await page.focus('#arrange-home');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    expect(new URL(page.url()).search === '?mode=arrange', 'Arrange Home should open the arrange view.');
    await keys('/?mode=arrange');
    try {
      await page.setViewportSize({ width: 320, height: 800 });
      await fits('Arrange Home');
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    const first = await page.$eval('#home-cards > section form.arrange-tools', (f) => f.getAttribute('aria-label').replace(/^Arrange /, ''));
    await page.focus('button[aria-label="Move Needs attention earlier"]');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    await page.focus('button[aria-label="Needs attention 2 columns wide"]');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    await page.focus(`button[aria-label="Hide ${first}"]`);
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    expect((await text('#arrange-hidden')).includes(first), `${first} should be listed under Hidden on Home with Show.`);
    await Promise.all([page.waitForNavigation(), page.click('#arrange-done')]);
    await page.reload();
    const after = await order();
    const hiddenKey = before[0];
    const expected = before.filter((k) => k !== hiddenKey);
    const at = expected.indexOf('needs-attention');
    expected.splice(at, 1);
    expected.splice(at - 1, 0, 'needs-attention');
    expect(after.join() === expected.join(), `After Move earlier, Hide and a reload Home should read ${expected.join(', ')}; it reads ${after.join(', ')}.`);
    expect(!(await page.locator('.arrange-tools').count()), 'After Done the arrange buttons should be gone.');
    try {
      await page.setViewportSize({ width: 1600, height: 900 });
      const span = await page.$eval('#needs-attention', (s) => getComputedStyle(s).gridColumnStart);
      expect(span === 'span 2', `At 1600px Needs attention should be two columns wide; it is "${span}".`);
      await page.setViewportSize({ width: 320, height: 800 });
      await fits('Home after arranging');
      const columns = await page.evaluate(() => getComputedStyle(document.querySelector('#home-cards')).gridTemplateColumns.split(' ').filter(Boolean).length);
      expect(columns === 1, `At 320px Home's cards should be in one column; they are in ${columns}.`);
      const tops = await page.evaluate(() => [...document.querySelectorAll('#home-cards > section')].map((s) => s.getBoundingClientRect().top));
      expect(tops.every((top, i) => i === 0 || top > tops[i - 1]), 'At 320px Home\'s cards should read top to bottom in the arranged order.');
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    // The Tab key meets the cards in the arranged order: from Arrange Home, through the first few cards.
    await page.focus('#arrange-home');
    const met = [];
    for (let i = 0; i < 200 && met.length < 4; i++) {
      await page.keyboard.press('Tab');
      const card = await page.evaluate(() => { const s = document.activeElement && document.activeElement.closest('#home-cards > section'); return s ? s.dataset.card : null; });
      if (card && met[met.length - 1] !== card) met.push(card);
    }
    expect(met.join() === after.slice(0, met.length).join(), `The Tab key should meet Home's cards in the arranged order (${after.slice(0, 4).join(', ')}); it met ${met.join(', ')}.`);
    // Drag and drop (decision 0227): the last card dropped on the first card's top left corner goes first.
    await goto('/?mode=arrange');
    const shown = await order();
    const last = shown[shown.length - 1];
    // The drag events are sent to the cards themselves, as a mouse drag would send them, so the check does not
    // depend on where the pointer lands inside a card.
    const source = page.locator(`#home-cards > section[data-card="${last}"]`);
    const target = page.locator(`#home-cards > section[data-card="${shown[0]}"]`);
    const box = await target.boundingBox();
    const dataTransfer = await page.evaluateHandle(() => new DataTransfer());
    const point = { dataTransfer, clientX: box.x + 8, clientY: box.y + 8 };
    await source.dispatchEvent('dragstart', { dataTransfer });
    await target.dispatchEvent('dragover', point);
    expect(await target.evaluate((s) => s.classList.contains('drop-before')), 'While dragging, the first card should show where the dragged card will land.');
    await Promise.all([page.waitForNavigation(), target.dispatchEvent('drop', point)]);
    const dropped = await order();
    expect(dropped.join() === [last, ...shown.slice(0, -1)].join(), `Dragging ${last} onto the first card should put it first; Home reads ${dropped.join(', ')}.`);
    await page.focus('#arrange-reset');
    await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    expect((await text('#arrange-bar')).includes('Put back as it was.'), 'Put back as it was should say so.');
    await goto('/');
    const reset = await order();
    expect(reset.join() === before.join(), `Put back as it was should restore Home to ${before.join(', ')}; it has ${reset.join(', ')}.`);
    ok(`arrange Home (0153, 0227): Needs attention moved earlier and two wide, ${first} hidden, with the keyboard; kept after a reload, one column and no sideways scroll at 320px, Tab in the arranged order, dragged a card to the front, then put back as it was`);
  }

  async function checkEmergencySheet() {  // the fridge sheet prints the country pack's number (decision 0193) on one page
    const e = plan.emergencySheet;
    await goto('/sheet/people/emergency');
    const block = await text('[data-sheet-pack]');
    expect(block.includes(`Emergency number`) && block.includes(e.number), `The emergency sheet should print ${e.number} from the country pack; it says "${block}".`);
    expect(block.includes('checked'), 'The emergency sheet should say when the number\'s source was checked.');
    for (const format of e.formats) {
      await page.emulateMedia({ media: 'print' });
      const buf = await page.pdf({ format });
      await page.emulateMedia({ media: 'screen' });
      const pages = (buf.toString('latin1').match(/\/Type\s*\/Page[^s]/g) || []).length;
      expect(pages === 1, `The emergency sheet with its country pack number should print on one ${format} page; it is ${pages}.`);
    }
    ok(`emergency sheet: ${e.number} with its source and check date (country pack, else the readiness list), on one ${e.formats.join(' and one ')} page (0193)`);
  }

  async function checkPrivateSheet() {
    const p = plan.private;
    await goto('/sheet/people/emergency_medical');
    expect(!(await html()).includes(p.secret), 'The private medical sheet sent private details before being asked.');
    await goto('/sheet/people/emergency_medical?show=1');  // decision 0071: a link cannot skip the question
    expect(!(await html()).includes(p.secret), 'A "?show=1" link opened the private sheet without the Show private sheet button.');
    expect((await html()).includes('Show redacted sheet') && (await html()).includes('Show detailed sheet'), 'The private sheet should offer a redacted and a detailed sheet (decision 0360).');
    await Promise.all([page.waitForNavigation(), page.click('text=Show redacted sheet')]);
    expect(!(await html()).includes(p.secret), 'The redacted sheet showed a private detail.');
    await goto('/sheet/people/emergency_medical');
    await Promise.all([page.waitForNavigation(), page.click('text=Show detailed sheet')]);
    expect(!(await html()).includes(p.secret), 'The detailed sheet showed private details before the one more question.');
    await Promise.all([page.waitForNavigation(), page.click('text=Yes, show the detailed sheet')]);
    expect((await html()).includes(p.secret), 'After the detailed sheet was chosen and confirmed it does not show the private details.');
    ok('private medical sheet asks first (a ?show=1 link does not skip it), then shows');
  }

  async function checkReceiptIntake() {  // Bring in a receipt (decision 0170): typed at 320px, card lines left out, sent to Review
    const r = plan.receiptIntake;
    await page.setViewportSize({ width: 320, height: 800 });
    const wide = async (what) => {
      const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(sideways <= 0, `At 320px wide, ${what} scrolls sideways by ${sideways}px.`);
    };
    await goto('/t/stock__items');
    await Promise.all([page.waitForNavigation(), page.click('[data-receipt-link]')]);
    expect((await text('h1')).includes('Bring in a receipt'), 'The Stock items list should link to Bring in a receipt.');
    expect(await page.locator('[data-no-secrets]').count() === 1, 'Bring in a receipt should show the one line about what never to keep (decision 0146).');
    await wide('Bring in a receipt');
    await page.fill('#receipt-shop', r.shop);
    await page.fill('#receipt-lines', r.text);
    await submit('button:has-text("Check the lines")');
    await wide('the receipt check page');
    const body = await html();
    expect(!body.includes(r.card) && !body.includes(r.approval), 'The check page should never show a card or approval line.');
    expect((await text('[data-left-out]')).includes(`${r.leftOut} payment, card or total lines were left out`), `The check page should say ${r.leftOut} payment lines were left out.`);
    expect((await page.inputValue('#choice-1')).startsWith('item:'), `${r.existing} should be matched by its name.`);
    expect(await page.inputValue('#amount-1') === r.amount, `The count on the line should fill the amount with ${r.amount}.`);
    expect(await page.inputValue('#choice-2') === 'review', 'A line that matches no Stock item should wait for a choice on Review.');
    await Promise.all([page.waitForNavigation(), page.click('[data-send-receipt]')]);
    expect(new URL(page.url()).pathname === '/review', `Send to Review should open Review, not ${page.url()}.`);
    expect((await text('[data-typed-receipt]')).includes(r.shop), 'Review should say the household typed this receipt, with its shop.');
    expect((await text('[role=status]')).includes('Your receipt is on Review: 1 row to check and 1 line to choose an item for.'), 'Review should say what the receipt put there.');
    await wide('Review with a typed receipt');
    await page.setViewportSize({ width: 1280, height: 900 });
    ok(`Bring in a receipt at 320px: ${r.existing} matched by name, ${r.leftOut} payment lines left out unseen, sent to Review as one receipt`);
  }

  async function checkShopping() {  // the Shopping list (decision 0177): filled, ticked and brought in at 320px
    const s = plan.shopping;
    await page.setViewportSize({ width: 320, height: 800 });
    const wide = async (what) => {
      const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(sideways <= 0, `At 320px wide, ${what} scrolls sideways by ${sideways}px.`);
    };
    await goto('/t/stock__items');
    await Promise.all([page.waitForNavigation(), page.click('[data-shopping-link]')]);
    expect((await text('h1')).includes('Shopping list'), 'The Stock items list should link to the Shopping list.');
    await submit('[data-fill]');
    const lines = page.locator('[data-shopping-line]');
    expect(await lines.count() >= 1, 'Add what is running low should put the low Stock items on the list.');
    expect((await text(`[data-shopping-line]:has-text("${s.low}")`)).includes(s.unit), `${s.low} should be on the list in its own unit, ${s.unit}.`);
    await wide('the Shopping list');
    const first = lines.first();
    await Promise.all([page.waitForNavigation(), first.locator('[data-tick]').click()]);
    expect((await text('[data-shopping-count]')).startsWith('1 of'), 'Ticking a line should say 1 picked up.');
    expect(await page.locator('[data-tick][aria-pressed="true"]').count() === 1, 'A ticked line should say so to a screen reader.');
    await goto('/shopping/print');
    await wide('the printed Shopping list');
    await goto('/shopping');
    await Promise.all([page.waitForNavigation(), page.click('[data-bring-home]')]);
    expect((await text('[data-shopping-promise]')).includes('Stock has not changed yet.'), 'Bringing in should say Stock has not changed yet.');
    await wide('Bring in the shopping');
    await Promise.all([page.waitForNavigation(), page.click('[data-send-list]')]);
    expect(new URL(page.url()).pathname === '/review', `Send to Review should open Review, not ${page.url()}.`);
    expect(await page.locator('[data-from-list]').count() === 1, 'Review should say these came from the shopping list.');
    expect((await text('[role=status]')).includes('Your shopping is on Review'), 'Review should say what the shopping list put there.');
    await page.setViewportSize({ width: 1280, height: 900 });
    ok(`Shopping list at 320px: ${s.low} added from its minimum in ${s.unit}, one line ticked, printed, and brought in to Review without changing Stock`);
  }

  async function checkWidths() {  // a 320px sweep (decision 0127): the main pages, found by following links from Home, never wider than the phone
    await page.setViewportSize({ width: 320, height: 800 });
    const skip = /^\/(close|export|restore|helpers\/|static)|\.(zip|csv|json|ics)$|\/print|\/(accept|reject|delete|undo|new)$/;
    const seen = new Set();
    // Home first, then every page its links reach; This year is named because it was once too wide, and the Garden
    // calendar and Jobs done per month (decision 0129) so they are checked wherever Garden is on (a 404 is skipped),
    // and What your other computers get (decision 0140), the longest Settings page, with every list and detail
    // and Money's accounts, one account and its month (decision 0147) in the Smith household, the one with Money on
    const queue = ['/', '/recent', '/to-do/year', '/settings/sharing'];
    if (!plan.noGarden) queue.push('/calendar/garden__jobs', '/bars/garden__jobs/done');  // not in the Nguyens' modules (decision 0332)
    // Pages reached only by a click, named by browser_check.py (decision 0165), such as Stock's Change unit (0163).
    const named = plan.widthPages || [];
    queue.push(...named);
    if (plan.locale === 'en-AU' && !plan.noMoney) queue.push('/ledger/money', '/ledger/money/account/1', '/ledger/money/month', '/ledger/money/plan', '/ledger/money/plan/irregular', '/ledger/money/year');
    const wide = [];
    const repeated = [];
    const opened = new Set();
    while (queue.length && seen.size < plan.widths) {
      const path = queue.shift();
      if (seen.has(path)) continue;
      seen.add(path);
      const response = await page.goto(base + path);
      if (!response || !response.ok() || !(response.headers()['content-type'] || '').includes('html')) continue;
      opened.add(path);
      await a11y(path);
      const expected = await page.locator('.primary-expected:visible').count();  // decision 0374
      expect(expected <= 1, `${path} has ${expected} purple buttons; a screen has at most one expected action.`);
      const width = await page.evaluate(() => document.documentElement.scrollWidth);
      if (width > 320) wide.push(`${path} (${width}px)`);
      // Decision 0203: "Help with this page" sits in main's top padding, so it covers nothing on the page.
      const covers = await page.evaluate(() => {
        const help = document.querySelector('.page-help');
        if (!help) return '';
        const a = help.getBoundingClientRect();
        const hit = [...document.querySelectorAll('main > *')].find((el) => {
          if (el === help || el.id === 'main') return false;
          const b = el.getBoundingClientRect();
          return b.height > 0 && a.bottom > b.top && a.top < b.bottom && a.right > b.left && a.left < b.right;
        });
        return hit ? hit.tagName.toLowerCase() + (hit.className ? '.' + hit.className : '') : '';
      });
      if (covers) wide.push(`${path} (Help with this page covers ${covers})`);
      // Decision 0135: a generic link word (Look at this, Fill this in, Open, See this day) must not lead to two places under one name.
      const same = await page.evaluate(() => {
        const names = {};
        for (const a of document.querySelectorAll('a[href]')) {
          const n = (a.getAttribute('aria-label') || a.textContent).replace(/\s+/g, ' ').trim();
          if (/^(Look at this|Fill this in|Open|See this day|Open this .*|Add to .*)$/.test(n)) (names[n] ||= new Set()).add(a.getAttribute('href'));
        }
        return Object.entries(names).filter(([, hrefs]) => hrefs.size > 1).map(([n]) => n);
      });
      if (same.length) repeated.push(`${path}: ${same.join(', ')}`);
      const links = await page.evaluate(() => [...document.querySelectorAll('a[href^="/"]')].map((a) => a.getAttribute('href').split('#')[0]));
      for (const link of links) if (!seen.has(link) && !skip.test(link)) queue.push(link);
    }
    expect(!wide.length, `At 320px these pages are wider than the screen, or their help link covers a part: ${wide.join(', ')}.`);
    expect(!repeated.length, `The same link words lead to different places (a screen reader hears them alike): ${repeated.join('; ')}.`);
    expect(seen.has('/to-do/year'), 'The 320px sweep should have reached Things to do, This year.');
    const missed = named.filter((p) => !opened.has(p));
    expect(!missed.length, `The 320px sweep should have opened ${missed.join(', ')}.`);
    // Then every other page this run went to, opened again by its address (a page that has gone since is skipped).
    const again = [...new Set(visited)].filter((p) => !seen.has(p) && !skip.test(p.split('?')[0]) && !p.includes('key='));
    revisiting = true;
    for (const path of again) {
      const response = await page.goto(base + path);
      if (!response || !response.ok() || !(response.headers()['content-type'] || '').includes('html')) continue;
      await a11y(path);
    }
    revisiting = false;
    await page.setViewportSize({ width: 1280, height: 900 });
    ok(`${plan.locale}: ${seen.size} pages fit a 320 pixel phone screen`);
    await checkZoom([...opened]);
  }

  // Decision 0204: Home with the Tab key, then one page of each kind with forced colours, and at 100%, 200% and 400%
  // zoom of a 1280 pixel screen (1280, 640 and 320 CSS pixels) with the standard text spacing added.
  async function checkZoom(opened) {
    await goto('/');
    await keys('/');
    await page.setViewportSize({ width: 320, height: 800 });  // and at phone width, where the header wraps
    await goto('/');
    await keys('/ at 320px');
    await page.setViewportSize({ width: 1280, height: 900 });
    const kinds = [/^\/$/, /^\/t\/[^/?]+$/, /^\/t\/[^/]+\/\d+$/, /^\/t\/[^/]+\/new/, /^\/to-do/, /^\/calendar\//, /^\/bars\//,
      /^\/(chart|dots|compare)/, /^\/attention/, /^\/views/, /^\/review/, /^\/settings$/, /^\/settings\/./, /^\/ledger/,
      /^\/help/, /^\/shopping/, /sheet/, /^\/(questions|drills)/, /^\/exit/, /timeline|daily/];
    const samples = [];
    for (const kind of kinds) {
      const path = opened.find((p) => kind.test(p) && !samples.includes(p));
      if (path) samples.push(path);
    }
    for (const path of samples) {  // at 1280 pixels (100%): forced colours, then the text spacing, on one opening
      await page.goto(base + path);
      if (!forcedRead.has(path)) await forced(path);
      console.log('a11y ' + JSON.stringify(await readZoomed(page, path, '100%')));
    }
    // 200% and 400% side by side, each in its own window sized and scaled as the zoom would be.
    const state = await page.context().storageState();
    await Promise.all([['200%', 640, 512, 2], ['400%', 320, 256, 4]].map(async ([zoom, width, height, scale]) => {
      const context = await browser.newContext({ storageState: state, locale: plan.locale, timezoneId: plan.timezone,
        viewport: { width, height }, deviceScaleFactor: scale });
      const zoomed = await context.newPage();
      zoomed.on('pageerror', (error) => problems.push(`script error at ${zoom} zoom on ${zoomed.url()}: ${error.message}`));
      for (const path of samples) {
        const response = await zoomed.goto(base + path);
        if (!response || !response.ok()) continue;
        console.log('a11y ' + JSON.stringify(await readZoomed(zoomed, path, zoom)));
      }
      await context.close();
    }));
    ok(`${plan.locale}: ${samples.length} kinds of page read with forced colours and at 100%, 200% and 400% zoom with wider text spacing (0204)`);
  }

  async function checkBringIn() {  // Bring in earlier entries (decision 0137): Show first, a medicine chosen, added, undone
    const b = plan.bringIn;
    await goto('/t/medicine_doses__doses');
    await Promise.all([page.waitForNavigation(), page.click('a[data-bring-in-link]')]);
    expect(!(await html()).includes(b.secret), 'Bring in earlier entries sent a medicine before Show was pressed.');
    expect(await page.locator('input[type=file]').count() === 0, 'A private list should ask for Show before the file.');
    await submit('button[data-show-bring-in]');
    await page.setInputFiles('#bring-in-file', { name: 'old-doses.csv', mimeType: 'text/csv', buffer: Buffer.from(b.text, 'utf8') });
    await submit('button[type=submit]:has-text("Read the file")');
    await Promise.all([page.waitForNavigation(), page.click('button:has-text("Check the rows")')]);
    const pick = page.locator('select[id^="pick_"]');
    expect(await pick.count() === 1, `"${b.typed}" is not the exact words of ${b.person}'s medicine, so it should be one choice.`);
    await pick.selectOption({ index: 1 });
    await Promise.all([page.waitForNavigation(), page.click('button:has-text("Check again")')]);
    expect((await text('#preview')).includes('1 dose to bring in, 1 row needs fixing'), `After choosing the medicine the preview should say "1 dose to bring in, 1 row needs fixing" (the row with no date is never dated today, decision 0144); it says "${await text('#preview')}".`);
    expect((await text('main')).includes('is empty. Every earlier entry needs its own date and time; it is never filled in as today.'), 'A row with a blank date should be listed in plain words, not crash the check.');
    expect((await html()).includes(b.secret), 'After Show the preview should list the chosen medicine.');
    await Promise.all([page.waitForNavigation(), page.click('button:has-text("Bring in 1 dose")')]);
    expect((await text('[data-bring-in-done]')).includes('1 dose brought in'), 'The page after Bring in should say "1 dose brought in".');
    expect(!(await html()).includes(b.secret) && !page.url().includes(b.typed), 'The page after Bring in showed a medicine or put it in the address.');
    await submit('button[data-undo-bring-in]');
    expect((await text('main')).includes('Undone: 1 dose taken off again'), 'Undo should take the brought-in dose off again.');
    ok(`bring in earlier entries: Show first, "${b.typed}" matched by the person's choice, 1 dose added and undone (0137)`);
  }

  async function checkBankFile() {  // Money's Bring in from a bank file (decision 0150): Show, upload, preview, bring in, Undo
    const b = plan.bankFile;
    await goto(`/ledger/money/account/${b.account}`);
    await Promise.all([page.waitForNavigation(), page.click('a[data-bank-file-link]')]);
    expect(await page.locator('input[type=file]').count() === 0, 'Bring in from a bank file should ask for Show before the file.');
    await submit('button[data-show-bank-file]');
    await page.setInputFiles('#bank-file', { name: 'statement.csv', mimeType: 'text/csv', buffer: Buffer.from(b.text, 'utf8') });
    await submit('button[type=submit]:has-text("Read the file")');
    const preview = await text('#preview');
    expect(preview.includes(`${b.rows} transactions ticked to bring in`), `The bank file preview should say "${b.rows} transactions ticked to bring in"; it says "${preview}".`);
    expect((await text('[data-masked]')).includes('longer numbers may show only the last 4'), 'The preview should say plainly that a card number was masked.');
    const leftOut = await text('[data-left-out]');
    expect(leftOut.includes('1 column of account, card or branch numbers'), `The preview should say one column of account numbers is not brought in; it says "${leftOut}".`);
    expect(!leftOut.includes('BSB'), 'The preview should never repeat a left-out column\'s heading (0159).');
    const shown = await html();
    expect(!shown.includes(b.card) && !shown.includes(b.bsb), 'The preview showed a full card number or a BSB.');
    expect(shown.includes(b.payee), 'The preview should show each description as it will be saved.');
    await Promise.all([page.waitForNavigation(), page.click('button[data-bring-in-bank]')]);
    expect((await text('[data-bank-done]')).includes(`${b.rows} transactions brought in`), `The page after Bring in should say "${b.rows} transactions brought in".`);
    expect(!(await html()).includes(b.payee), 'The page after Bring in showed a description before Show.');
    await submit('button[data-undo-bank]');
    expect((await text('main')).includes(`Undone: ${b.rows} transactions taken off again`), 'Undo should take the brought-in transactions off again.');
    ok(`bring in from a bank file: Show first, a card number masked, a BSB column left out, ${b.rows} rows added and undone (0150)`);
  }

  async function checkMyViews() {  // My views (decision 0155): build a view of a chart and a table, open it at 320px, delete it
    const v = plan.myViews;
    await goto('/views');
    await page.fill('#view-name', v.name);
    await submit('button[data-make-view]');
    expect(/\/views\/\d+\/add/.test(page.url()), `Make this view should lead to Add a panel; it is at ${page.url()}.`);
    const viewPath = new URL(page.url()).pathname.replace(/\/add$/, '');
    await page.selectOption('#source', `chart:${v.chart}:`);
    await Promise.all([page.waitForNavigation(), page.click('button[data-choose-source]')]);
    await page.selectOption('#subject', { label: v.pet });
    await page.check('input[name=period][value=all]');
    await submit('button[data-save-panel]');
    await Promise.all([page.waitForNavigation(), page.click('#add-panel')]);
    await page.selectOption('#source', `table:${v.table}:`);
    await Promise.all([page.waitForNavigation(), page.click('button[data-choose-source]')]);
    for (const column of v.columns) await page.check(`input[name=column][value=${column}]`);
    await submit('button[data-save-panel]');
    const listed = await page.locator('[data-panel-row]').count();
    expect(listed === 2, `The view should list 2 panels after adding a chart and a table; it lists ${listed}.`);
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto(viewPath);
      const kinds = await page.evaluate(() => [...document.querySelectorAll('#view-cards > section')].map((s) => s.dataset.panel));
      expect(kinds.join() === 'chart,table', `The view should show a chart then a table; it shows ${kinds.join(', ')}.`);
      const dots = await page.locator('[data-panel=chart] svg.chart-svg a').count();
      expect(dots > 0, `${v.pet}'s weights should be drawn on the view; there are no dots.`);
      const rows = await page.locator('[data-view-table] tbody tr').count();
      expect(rows > 0, 'The table panel should list the treatments; it lists none.');
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the view is ${wide}px wide; it should not scroll sideways.`);
      ok(`my views at 320px: a view of ${v.pet}'s weights (${dots} dots) and a table of ${rows} treatments, built with plain forms`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    if (v.costs) {  // decision 0187: running costs month by month, a count until Show, then one row a month, at 320px
      await goto(viewPath + '/add');
      await page.selectOption('#source', v.costs.source);
      await Promise.all([page.waitForNavigation(), page.click('button[data-choose-source]')]);
      await page.selectOption('#subject', { label: v.costs.subject });
      await page.check('input[name=period][value=by_month]');
      await submit('button[data-save-panel]');
      await page.setViewportSize({ width: 320, height: 800 });
      try {
        await goto(viewPath);
        const closed = await text('[data-panel=costs]');
        expect(/Amounts are private|No Money out is linked/.test(closed), `Running costs should be closed before Show; it says ${closed}.`);
        await submit('button[data-show-view]');
        const months = await page.locator('[data-panel=costs] td[data-label=Month]').count();
        expect(months >= v.costs.months && months % v.costs.months === 0,
          `Running costs month by month should list ${v.costs.months} months for each currency; it lists ${months}.`);
        const wide = await page.evaluate(() => document.documentElement.scrollWidth);
        expect(wide <= 320, `At 320px the shown running costs are ${wide}px wide; they should not scroll sideways.`);
        ok(`my views at 320px: ${v.costs.subject}'s running costs month by month, closed until Show, then ${months} month rows (0187)`);
      } finally {
        await page.setViewportSize({ width: 1280, height: 720 });
      }
    }
    // Decision 0341: pin a Home card to the view with the plain pin page at 320px, see it drawn, Undo it.
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/');
      const pins = await page.locator('#home-cards .pin-tools a').count();
      expect(pins > 0, 'Home should offer Pin to a view on its cards; it offers none.');
      await Promise.all([page.waitForNavigation(), page.locator('#home-cards .pin-tools a').first().click()]);
      expect(page.url().includes('/pin?tile=card:'), `Pin to a view should open the pin page; it is at ${page.url()}.`);
      await page.check(`label:has-text("${v.name}") input[type=radio]`);
      await submit('button[data-pin]');
      expect((await text('main')).includes('Pinned to this view'), 'Pinning should say it is pinned.');
      expect(await page.locator('[data-undo]').count() === 1, 'Pinning should offer Undo.');
      expect(await page.locator('[data-panel=card]').count() === 1, 'The pinned Home card should be drawn on the view.');
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 320, `At 320px the view with a pinned card is ${wide}px wide; it should not scroll sideways.`);
      await submit('button[data-undo]');
      ok('my views at 320px: a Home card pinned with the plain pin page, drawn on the view, and taken back with Undo (0341)');
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
    await goto(viewPath + '/edit');
    await submit('button[data-delete-view]');
    expect((await text('main')).includes('View deleted. No records were changed.'), 'Deleting a view should say no records were changed.');
    const gone = await page.locator(`.view-list h2:has-text("${v.name}")`).count();
    expect(gone === 0, 'The deleted view should no longer be listed.');
    ok('my views: the view was deleted, with Undo offered, and no records were changed (0155)');
  }

  async function checkMoneyPlan() {  // Money plans (decision 0154): at 320px, amounts hidden until Show pressed by keyboard
    const m = plan.moneyPlan;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/ledger/money/plan?show=1');  // an address never opens the amounts
      const hidden = await html();
      expect(!hidden.includes(m.planned), `The Money plan page showed "${m.planned}" before Show was pressed.`);
      expect(hidden.includes(m.name), `The Money plan page should name the ${m.name} plan before Show.`);
      expect((await text('[data-coverage]')).includes('This shows only transactions recorded in Money.'), 'The Money plan page lost its note that it shows only what was recorded.');
      await page.focus('button[data-show-amounts]');
      await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
      const shown = await text('[data-plan-table]');
      expect(shown.includes(`Planned ${m.planned}`), `After Show the plan table should say "Planned ${m.planned}"; it says "${shown}".`);
      expect(/left in this plan|more recorded than planned|Nothing recorded against this plan yet/.test(shown), 'After Show each plan should say what is left, or how much more was recorded, in words.');
      expect(await page.locator('figure.chart svg').count() === 1, 'After Show the Money plan page should draw one bar chart beside its table.');
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 321, `The Money plan page is ${wide} pixels wide on a 320-pixel screen after Show.`);
      const labels = await page.evaluate(() => [...document.querySelectorAll('[data-plan-table] tbody td')]
        .map((td) => getComputedStyle(td, '::before').content).filter((c) => c !== 'none'));
      expect(labels.length > 0 && labels.every((c) => /^"[A-Z]/.test(c)), `On a phone each plan value should start with its column name, not a bare colon; they start ${labels.join(', ')}.`);
      // Paper (decisions 0159 and 0196): no button, link bar or menu, and the plan with Outside these plans on one page.
      await page.emulateMedia({ media: 'print' });
      const controls = await page.locator('button:visible, header:visible, .cal-nav:visible, .plan-tools:visible').count();
      await page.emulateMedia({ media: 'screen' });
      expect(controls === 0, `The printed Money plan should show no buttons, month links or menu; ${controls} would print.`);
      for (const format of ['A4', 'Letter']) {
        await page.emulateMedia({ media: 'print' });
        const buf = await page.pdf({ format });
        await page.emulateMedia({ media: 'screen' });
        const pages = (buf.toString('latin1').match(/\/Type\s*\/Page[^s]/g) || []).length;
        expect(pages === 1, `The shown Money plan should print on one ${format} page, Outside these plans included; it is ${pages}.`);
      }
    } finally {
      await page.setViewportSize({ width: 1280, height: 900 });
    }
    ok(`money plan at 320px: ${m.name} named, amounts hidden until Show pressed with the keyboard, then a bar chart and the same facts in a table, printed with no buttons on one A4 and one Letter page (0154, 0196)`);
  }

  async function checkInventorySheet() {  // Home inventory (decision 0175): every belonging under its full place path, at 320px
    const inv = plan.inventory;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/sheet/home_inventory/claim_list');
      await Promise.all([page.waitForNavigation(), page.click('text=Show redacted sheet')]);
      const body = await text('.sheet');
      expect(body.includes(inv.count), `The Home inventory sheet should say "${inv.count}".`);
      expect(body.includes(inv.path), `The Home inventory sheet should group by the full place path "${inv.path}".`);
      expect(body.includes(inv.item), `The Home inventory sheet should list "${inv.item}".`);
      for (const secret of inv.private) expect(!body.includes(secret), `The Home inventory sheet must not print "${secret}".`);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 321, `The Home inventory sheet is ${wide} pixels wide on a 320-pixel screen.`);
      const heading = await page.locator('.sheet tr.group-row th').first().boundingBox();
      expect(heading && heading.x >= 0 && heading.x + heading.width <= 321, 'At 320px each place heading should stay on the screen.');
    } finally {
      await page.setViewportSize({ width: 1280, height: 900 });
    }
    ok(`Home inventory sheet at 320px: ${inv.count} under full place paths such as "${inv.path}", no private details, fits the screen (0175)`);
  }

  async function checkGrabList() {  // Grab list (decision 0178): the sheet at 320px, every row, no private place or note
    const grab = plan.grab;
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/sheet/grab_list/grab_list');
      await Promise.all([page.waitForNavigation(), page.click('text=Show redacted sheet')]);
      const body = await text('.sheet');
      for (const word of [grab.heading, grab.count, grab.item]) expect(body.includes(word), `The Grab list sheet should say "${word}".`);
      for (const secret of grab.private) expect(!body.includes(secret), `The Grab list sheet must not print "${secret}".`);
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 321, `The Grab list sheet is ${wide} pixels wide on a 320-pixel screen.`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 900 });
    }
    ok(`Grab list sheet at 320px: "${grab.heading}" with ${grab.count}, no private place or note, fits the screen (0178)`);
  }

  async function checkMoneyYear() {
    // A year in Money (decision 0172) at 320px with the keyboard: only a count before Show (an address never opens
    // it), then the totals, a tax time list from the first category offered, one entry removed and the list cleared.
    const y = plan.moneyYear;
    const fits = async (where) => {
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 321, `A year in Money (${where}) is ${wide} pixels wide on a 320-pixel screen.`);
    };
    const pressed = async (selector) => { await page.focus(selector); await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]); };
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto(`/ledger/money/year?period=own&first=${y.first}&last=${y.last}&show=1`);
      const closed = await html();
      expect((await text('[data-year-count]')).includes('recorded in this period'), 'Before Show, A year in Money should say how many entries were recorded.');
      const leak = (closed.match(/.{0,60}(Money out recorded|\d\.\d\d AUD|data-tax-time).{0,20}/) || [''])[0];
      expect(!leak, `Before Show, A year in Money should give only a count: no amounts, categories or tax time list; it has "${leak}".`);
      await fits('before Show');
      await pressed('button[data-show-amounts]');
      expect((await text('[data-year-totals]')).includes('Money out recorded:'), 'After Show, A year in Money should say Money out recorded.');
      await fits('after Show');
      await page.locator('[data-tax-time] input[name=pick]').first().check();
      await pressed('button[data-review-chosen]');
      const review = await text('[data-tax-review]');
      expect(review.includes('of entries chosen to review') && review.includes('Entries outside these choices are not in this list.'),
             'Review chosen entries should give the chosen subtotal and say entries outside the choices are left out.');
      expect(!/deductible|tax owed|claim total/i.test(review), 'The tax time list must never call anything deductible or claimable.');
      await fits('tax time list');
      await pressed('[data-tax-list] button[name=remove]');
      expect((await text('[data-tax-removed]')).includes('removed from this list'), 'Removing an entry should say it was removed from this list only.');
      await fits('after removing an entry');
      await pressed('button[data-clear-tax-list]');
      expect(!(await html()).includes('data-tax-review'), 'Clear this list should empty the tax time list.');
    } finally {
      await page.setViewportSize({ width: 1280, height: 900 });
    }
    ok('a year in Money at 320px: a count until Show pressed with the keyboard, then totals, a tax time list, one entry removed and the list cleared (0172)');
  }

  async function checkMoneyBack() {
    // Linked money back (decision 0161) at 320px with the keyboard: closed before Show, Undo the Smiths' one link,
    // then link the same refund again through the picker and Review, each step with no sideways scroll.
    const m = plan.moneyBack;
    const fits = async (where) => {
      const wide = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(wide <= 321, `The money back page (${where}) is ${wide} pixels wide on a 320-pixel screen.`);
    };
    const press = async (selector) => {
      await page.focus(selector);
      await Promise.all([page.waitForNavigation(), page.keyboard.press('Enter')]);
    };
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto(`/t/money__transactions/${m.moneyIn}`);
      expect((await html()).includes('Link this money back to a purchase'), 'A Money in page should offer "Link this money back to a purchase".');
      await goto(`/ledger/money/money-back/${m.moneyIn}?show=1`);  // an address never opens the amounts
      const closed = await html();
      expect(closed.includes('Private. Show amounts to see transaction details.') && !closed.includes(m.amount) && !closed.includes('Money back linked to Money'),
             'Before Show the money back page should say only that it is private.');
      await fits('before Show');
      await press('button[data-show-amounts]');
      expect((await text('[data-money-back-linked]')).includes('Money back linked to Money out'), 'After Show the Smiths\' refund should say what it is linked to.');
      await fits('after Show');
      await press('button[data-undo-link]');
      expect((await html()).includes('Remove this link? Both Money transactions will stay as they are.'), 'Undo link should ask first, in Lane B\'s words.');
      await press('button[data-confirm-undo]');
      expect((await text('[data-money-back-notice]')).includes('Link removed. Both Money entries are still here.'), 'Undo link should say both Money entries are still here.');
      await fits('after Undo');
      await press('button[data-show-amounts]');
      expect((await text('#money-back-pick h2')).includes('Which Money out was this money back for?'), 'After Show an unlinked Money in should open the picker.');
      await page.focus(`input[name=money_out][value="${m.moneyOut}"]`);
      await page.keyboard.press('Space');
      await fits('the picker');
      await press('#money-back-pick button[type=submit]:not(.quiet)');
      expect(!(await html()).includes(m.amount), 'Review should start closed, even after the picker was shown.');
      await press('button[data-show-amounts]');
      expect((await text('#money-back-review')).includes('It will not add money to an account'), 'Review should say a link adds no money.');
      await fits('Review');
      await press('button[data-link-money-back]');
      expect((await text('[data-money-back-notice]')).includes('Linked this Money in to the earlier Money out. No transaction was added or changed.'), 'Saving should confirm the link in Lane B\'s words.');
      const focused = await page.evaluate(() => (document.activeElement && document.activeElement.id) || (document.querySelector(':target') || {}).id);
      expect(focused === 'money-back-notice', `After saving, the notice should be where the keyboard is; it is at "${focused}".`);
      await fits('after linking');
    } finally {
      await page.setViewportSize({ width: 1280, height: 900 });
    }
    ok('money back at 320px: closed before Show, Undo link asked first and removed only the link, then linked again through the picker and Review with the keyboard (0161)');
  }

  async function checkSitePlans() {  // the short first form: a name saves, the rest sits behind More details (decision 0176), at 320px
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      const sideways = () => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      await goto('/t/site_capabilities__capabilities/new');
      const fold = page.locator('details#more-details');
      expect(await fold.count() === 1 && !(await fold.evaluate((d) => d.open)), 'The Site plans form should start with "More details" closed.');
      expect((await text('details#more-details summary')).includes('More details'), 'The fold should be called More details.');
      expect(await page.locator('#f-name').isVisible() && await page.locator('#f-purpose').isVisible(), 'The name and why it matters should show at once.');
      expect(!(await page.locator('#f-importance').isVisible()) && !(await page.locator('#f-notes').isVisible()), 'The other fields should be hidden until More details is opened.');
      expect(await sideways() <= 0, 'At 320px the closed Site plans form scrolls sideways.');
      await page.click('details#more-details summary');
      expect(await page.locator('#f-importance').isVisible() && await page.locator('#f-state').isVisible(), 'Opening More details should show the other fields.');
      expect(await sideways() <= 0, 'At 320px the open Site plans form scrolls sideways.');
      await goto('/t/site_capabilities__capabilities/new');
      await page.fill('#f-name', 'Keeping warm');
      await submit('button[value=done]');
      const listed = await text('main');
      expect(listed.includes('Keeping warm'), 'A thing saved with only a name should be listed.');
      expect(!/\b(safe|ready|covered)\b/i.test(listed.replace(/Nothing[^.]*\./g, '')), 'The list should not call anything safe, ready or covered.');
      expect(await sideways() <= 0, 'At 320px the Site plans list scrolls sideways.');
    } finally {
      await page.setViewportSize({ width: 1280, height: 900 });
    }
    ok('Site plans at 320px: the first form shows a name and why it matters, More details starts closed and opens, and a name alone saves');
  }

  async function checkClose() {
    await goto('/close');
    await Promise.all([page.waitForNavigation(), page.click('main form button[type=submit]')]);
    expect((await text('h1')).includes('Saved and closed'), `Save and exit should end on "Saved and closed", but shows "${await text('h1')}".`);
    ok('save and exit');
  }

  async function checkTextSize() {  // Text size (decision 0391): Larger and Largest scale the whole page, remembered, and still fit a phone
    const sideways = () => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    const rootPx = () => page.evaluate(() => parseFloat(getComputedStyle(document.documentElement).fontSize));
    const samples = ['/', '/settings', '/to-do', '/attention', '/help', '/charts/utilities__readings', '/t/people__people',
                     '/t/people__people/1', '/t/people__people/new', '/settings/import', '/supplies/stock__items'];  // forms and long words (0396)
    try {
      await goto('/settings/text-size');
      expect(await rootPx() === 16, 'Text should start at Normal (16px).');
      await submit('button:text-is("Use Largest")');
      expect(await page.getAttribute('html', 'data-text') === 'largest' && await rootPx() === 24, 'Largest should make the page text 24px.');
      await goto('/settings');
      expect(await rootPx() === 24, 'The text size should be remembered on the next page.');
      let read = 0;
      for (const [width, label] of [[1280, 'at 1280px'], [360, 'at 360px']]) {
        await page.setViewportSize({ width, height: 800 });
        for (const path of samples) {
          const response = await page.goto(base + path);
          if (!response || !response.ok() || !(response.headers()['content-type'] || '').includes('html')) continue;
          read += 1;
          expect(await sideways() <= 0, `With Largest text ${path} scrolls sideways ${label}.`);
          console.log('a11y ' + JSON.stringify(await readA11y(page, `${path} (Largest text ${label})`)));
        }
        await goto('/');
        if (width === 360) {
          expect(!(await page.isVisible('.side')) && await page.isVisible('.menu-button'), 'With Largest text the menu should fold behind Menu at 360px.');
          await page.click('.menu-button');
          expect(await page.isVisible('.side') && await page.getAttribute('.menu-button', 'aria-expanded') === 'true', 'Menu should open at 360px with Largest text.');
          await keys('/ with the menu open at 360px and Largest text');
          await page.keyboard.press('Escape');
        } else {
          await page.setViewportSize({ width: 1000, height: 800 });  // wide enough for the menu at Normal, folded at Largest
          expect(await page.isVisible('.menu-button'), 'With Largest text at 1000px the menu should fold behind Menu so the page has room.');
          await page.setViewportSize({ width: 1280, height: 900 });
        }
      }
      expect(read >= 8, `Only ${read} pages could be read with Largest text.`);
      // With scripts off nothing can press Menu, so the menu has to be open already, at Largest too (decision 0396).
      const plain = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 360, height: 800 }, storageState: await page.context().storageState() });
      try {
        const bare = await plain.newPage();
        await bare.goto(base + '/');
        expect(await bare.isVisible('.side a[href="/settings"]') && !(await bare.isVisible('.menu-button')),
               'With scripts off at 360px and Largest text the menu should be open, with no Menu button that does nothing.');
      } finally { await plain.close(); }
      await goto('/settings/text-size');
      await submit('button:text-is("Use Larger")');
      expect(await rootPx() === 20, 'Larger should make the page text 20px.');
      await submit('button:text-is("Use Normal")');
      expect(await rootPx() === 16, 'Normal should put the text back to 16px.');
      ok(`text size: Normal, Larger (20px) and Largest (24px), remembered, ${read} pages read at 1280 and 360px with no sideways scroll, the menu folds behind Menu (0391), and it is open with scripts off (0396)`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  async function checkDetailLevels() {  // How much you see (decision 0379): the real start, Simple, Show everything, a switch, at 320px
    const sideways = () => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    const cards = () => page.locator('#home-cards > section').count();
    await page.setViewportSize({ width: 320, height: 800 });
    try {
      await goto('/settings/detail');
      expect((await text('main')).includes('Your level is Standard'), 'A household should start at Standard.');
      expect(await sideways() <= 0, 'At 320px How much you see scrolls sideways.');
      await keys('/settings/detail');
      await submit('button:text-is("Use Simple")');
      await goto('/?everything=1');
      const every = await cards();
      await goto('/');
      const few = await cards();
      expect(few < every, `Simple should show fewer cards on Home than everything does; it shows ${few} of ${every}.`);
      expect(await page.locator('nav.side a[href="/views"]').count() === 0, 'At Simple the menu should not name My views.');
      await Promise.all([page.waitForNavigation(), page.click('#detail-ending a:text-is("Show everything for this page")')]);
      expect(await cards() === every, 'Show everything for this page should bring back every card.');
      await goto('/analysis/scatter-plot');
      expect((await text('.detail-note[role=note]')).includes('Shown at Advanced. You see Simple.'), 'A page left out should open with its note.');
      expect(await sideways() <= 0, 'At 320px a page with the note scrolls sideways.');
      await goto('/settings/detail');
      await page.check('input[name=on][value=charts]');
      await submit('button:text-is("Save switches")');
      await goto('/charts/utilities__readings');
      const fold = page.locator('details.numbers-fold').first();
      expect(!(await fold.evaluate((d) => d.open)), 'Below Advanced the table under a chart should start folded.');
      await page.locator('svg.chart-svg > a').first().focus();
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => document.querySelector('details.numbers-fold').open);
      await goto('/settings/detail');
      await submit('button:text-is("Put every switch back to Simple")');
      await submit('button:text-is("Use Standard")');
      ok(`detail levels at 320px: Standard to start, Simple shows ${few} of ${every} cards on Home, Show everything, the note, one switch and a dot that opens its folded table (0379)`);
    } finally {
      await page.setViewportSize({ width: 1280, height: 720 });
    }
  }

  let code = 0;
  try {
    if (plan.phase === 'setup') {
      await checkSetup();
      await checkHomeIcons();
    } else {
      await goto(plan.launch);
      await checkMenu();
      await checkDates();
      if (plan.stock) { await checkStockIn(); await checkStocktake(); }
      if (plan.loan) await checkMarkReturned();
      if (plan.inventory) await checkInventorySheet();
      if (plan.grab) await checkGrabList();
      if (plan.job) await checkMarkDone();
      if (plan.collections) await checkCollections();
      if (plan.routine) await checkThingsToDo();
      if (plan.csv) await checkImport();
      if (plan.review) await checkReview();
      if (plan.questions) await checkQuestions();
      if (plan.charts) await checkCharts();
      if (plan.exit) await checkExitSketch();
      if (plan.feeding) await checkFeeding();
      if (plan.foodFromStock) await checkFoodFromStock();
      if (plan.calendar) await checkCalendar();
      if (plan.compare) await checkCompare();
      if (plan.weightWatch) await checkWeightWatch();
      if (plan.outcomes) await checkOutcomes();
      if (plan.myViews) await checkMyViews();
      if (plan.doses) await checkDoses();
      if (plan.visits) await checkVisits();
      if (plan.doses) await checkMedicinePlan();
      if (plan.bringIn) await checkBringIn();
      if (plan.bankFile) await checkBankFile();
      if (plan.moneyPlan) await checkMoneyPlan();
      if (plan.moneyBack) await checkMoneyBack();
      if (plan.moneyYear) await checkMoneyYear();
      if (plan.running) await checkRunning();
      if (plan.fuelDistance) await checkFuelDistance();
      if (plan.sitePlans) await checkSitePlans();
      if (plan.drills) await checkDrills();
      if (plan.bills) await checkBills();
      if (plan.optional) await checkOptionalLink();
      if (plan.private) { await checkPrivateDetail(); await checkPrivateSheet(); }
      if (plan.emergencySheet) await checkEmergencySheet();
      if (plan.grid) await checkRecordGrid();
      if (plan.arrangeHome) await checkArrangeHome();
      if (plan.receiptIntake) await checkReceiptIntake();
      if (plan.shopping) await checkShopping();
      if (plan.change) await checkChange();
      if (plan.detailLevels) await checkDetailLevels();
      if (plan.detailLevels) await checkTextSize();
      if (plan.widths) await checkWidths();
      await checkClose();
    }
    expect(!problems.length, 'The browser reported problems:\n  ' + problems.join('\n  '));
    ok(`${plan.locale}: no console errors and no refused requests`);
  } catch (error) {
    console.log('FAILED: ' + (error instanceof Failed ? error.message : `${error.message} (on ${page.url()})`));
    if (problems.length && !(error instanceof Failed && error.message.startsWith('The browser reported'))) {
      console.log('The browser also reported:\n  ' + problems.join('\n  '));
    }
    code = 1;
  } finally {
    await browser.close();
  }
  process.exit(code);
})().catch((error) => { console.log('FAILED: ' + error.message); process.exit(1); });
