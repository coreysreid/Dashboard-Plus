// Accessibility facts for browser_check.js (decision 0201): read from the page as it is, with no extra library.
// The browser side names what it can see (a control, picture or link with no name, a focus with no visible change);
// colours, headings and target sizes are sent to tools/a11y.py, which does the arithmetic and says what fails.
// Usage: const { readA11y } = require('./browser_a11y'); const facts = await readA11y(page, '/path');

// Runs inside the page. `full` false reads only the colours (the second, dark colour scheme pass).
function pageFacts(full) {
  const short = (s) => s.replace(/\s+/g, ' ').trim().slice(0, 50);
  const describe = (el) => {
    let d = el.tagName.toLowerCase();
    if (el.id) d += '#' + el.id;
    else if ((el.getAttribute('class') || '').trim()) d += '.' + el.getAttribute('class').trim().split(/\s+/).join('.');
    const name = el.getAttribute('name');
    if (name) d += `[name=${name}]`;
    const words = short(el.textContent || '');
    return words ? `${d} "${words}"` : d;
  };
  // In the accessibility tree: not hidden, not aria-hidden, not display:none (closed <details> still counts).
  const exposed = (el) => {
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      if (n.hidden || n.getAttribute('aria-hidden') === 'true' || n.inert) return false;
      if (getComputedStyle(n).display === 'none') return false;
    }
    return true;
  };
  // On screen for a sighted person: rendered, not transparent, larger than the 1px "for screen readers only" box.
  const seen = (el) => {
    if (!el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1 && r.right > 0 && r.bottom > 0;
  };
  const disabled = (el) => !!el.closest(':disabled, [aria-disabled="true"]');
  const svgName = (svg) => {
    const title = svg.querySelector(':scope > title');
    return (svg.getAttribute('aria-label') || (title && title.textContent) || '').trim();
  };
  const textOf = (el) => {  // the words a screen reader takes from the content
    let s = '';
    for (const n of el.childNodes) {
      if (n.nodeType === 3) s += n.textContent;
      else if (n.nodeType === 1) {
        if (n.hidden || n.getAttribute('aria-hidden') === 'true') continue;
        const tag = n.tagName.toLowerCase();
        if (/^(input|select|textarea|script|style|template)$/.test(tag)) continue;
        if (tag === 'img') s += ' ' + (n.getAttribute('alt') || '') + ' ';
        else if (tag === 'svg') s += ' ' + svgName(n) + ' ';
        else if (n.getAttribute('aria-label')) s += ' ' + n.getAttribute('aria-label') + ' ';
        else s += ' ' + textOf(n) + ' ';
      }
    }
    return s;
  };
  const nameOf = (el) => {  // a simplified accessible name: labelledby, label, the control's own words, title
    const by = el.getAttribute('aria-labelledby');
    if (by) {
      const t = by.split(/\s+/).map((id) => document.getElementById(id)).filter(Boolean).map(textOf).join(' ').trim();
      if (t) return t;
    }
    const label = (el.getAttribute('aria-label') || '').trim();
    if (label) return label;
    const tag = el.tagName.toLowerCase();
    if (/^(input|select|textarea)$/.test(tag)) {
      const type = (el.getAttribute('type') || '').toLowerCase();
      if (/^(submit|reset|button)$/.test(type)) return (el.value || (type === 'button' ? '' : type)).trim();
      if (type === 'image') return (el.getAttribute('alt') || '').trim();
      const labels = [...(el.labels || [])].map(textOf).join(' ').trim();
      if (labels) return labels;
    } else {
      const t = textOf(el).trim();
      if (t) return t;
    }
    return (el.getAttribute('title') || '').trim();
  };
  const facts = { text: [] };

  // Colours: every element with its own words, its colour and the backgrounds under it up to the first opaque one.
  const textual = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (n.textContent.trim() && n.parentElement) textual.add(n.parentElement);
  }
  for (const el of document.querySelectorAll('select')) textual.add(el);
  for (const el of document.querySelectorAll('input, textarea')) {
    const type = (el.getAttribute('type') || 'text').toLowerCase();
    if (/^(hidden|checkbox|radio|range|color|file|image)$/.test(type)) continue;
    if (el.value || el.placeholder || /^(submit|reset|button)$/.test(type)) textual.add(el);
  }
  const keys = new Set();
  for (const el of textual) {
    if (/^(script|style|option|optgroup|title|noscript)$/i.test(el.tagName)) continue;
    if (!seen(el) || disabled(el)) continue;
    const style = getComputedStyle(el);
    const placeholder = (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') && !el.value && !!el.placeholder;
    let colour = el instanceof SVGElement ? style.fill : style.color;
    if (placeholder) colour = getComputedStyle(el, '::placeholder').color;
    const under = [];
    let gradient = null;
    for (let a = el; a; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (s.backgroundImage && s.backgroundImage !== 'none') {
        if (/url\(/.test(s.backgroundImage)) { gradient = 'picture'; break; }
        gradient = s.backgroundImage.match(/(rgba?|color)\([^)]*\)/g) || [];
        break;
      }
      under.push(s.backgroundColor);
      const alpha = s.backgroundColor.match(/rgba\([^)]*,\s*([\d.]+)\)/);
      if (!alpha && s.backgroundColor.startsWith('rgb(')) break;
    }
    if (gradient === 'picture') continue;  // words over a picture cannot be measured from styles
    const size = parseFloat(style.fontSize);
    const weight = parseInt(style.fontWeight, 10) || 400;
    const key = [colour, under.join('/'), String(gradient), size, weight].join('|');
    if (keys.has(key)) continue;
    keys.add(key);
    facts.text.push([describe(el), colour, under, gradient, size, weight]);
  }
  if (!full) return facts;

  // Names of form controls and buttons, pictures and links.
  facts.unnamed = [];
  for (const el of document.querySelectorAll('input, select, textarea, button, [role=button]')) {
    if ((el.getAttribute('type') || '').toLowerCase() === 'hidden' || !exposed(el)) continue;
    if (!nameOf(el)) facts.unnamed.push(describe(el));
  }
  facts.pictures = [];
  for (const el of document.querySelectorAll('img, svg')) {
    if (!exposed(el) || /^(presentation|none)$/.test(el.getAttribute('role') || '')) continue;
    if (el.tagName.toLowerCase() === 'img' ? el.hasAttribute('alt') || nameOf(el) : svgName(el) || el.getAttribute('aria-labelledby')) continue;
    facts.pictures.push(describe(el));
  }
  facts.links = [];
  for (const el of document.querySelectorAll('a[href]')) {
    if (exposed(el) && !nameOf(el)) facts.links.push(describe(el));
  }

  // Headings in reading order, as a screen reader lists them.
  facts.headings = [];
  for (const el of document.querySelectorAll('h1, h2, h3, h4, h5, h6, [role=heading]')) {
    if (!exposed(el)) continue;
    const level = el.getAttribute('role') === 'heading' ? parseInt(el.getAttribute('aria-level') || '2', 10)
      : parseInt(el.tagName.slice(1), 10);
    facts.headings.push([level, short(el.textContent || '')]);
  }

  // Targets: every control on screen with its box, and why a small one may be allowed (WCAG 2.2, 2.5.8).
  facts.targets = [];
  const selector = 'a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [tabindex]:not([tabindex="-1"])';
  for (const el of document.querySelectorAll(selector)) {
    if (!seen(el) || disabled(el)) continue;
    const r = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    let allowed = '';
    const type = (el.getAttribute('type') || '').toLowerCase();
    if (el.tagName === 'INPUT' && /^(checkbox|radio)$/.test(type) && style.appearance !== 'none') allowed = 'browser';
    else if (style.display === 'inline' || el instanceof SVGElement) {
      // inline in a sentence: the block it sits in has words of its own besides this target's
      let block = el.parentElement;
      while (block && /^(inline|contents)/.test(getComputedStyle(block).display)) block = block.parentElement;
      if (el instanceof SVGElement) allowed = 'drawing';
      else if (block && short(block.textContent || '').length > short(el.textContent || '').length) allowed = 'inline';
    }
    facts.targets.push([describe(el), r.x, r.y, r.width, r.height, allowed]);
  }

  // Focus: links and buttons must look different with the keyboard on them (one of each kind of styling per page).
  facts.focus = [];
  const kinds = new Set();
  const look = (el) => { const s = getComputedStyle(el); return [s.outlineStyle, s.outlineWidth, s.outlineColor, s.boxShadow]; };
  const before = document.activeElement;
  for (const el of document.querySelectorAll('a[href], button')) {
    if (!(el instanceof HTMLElement) || !seen(el) || disabled(el)) continue;
    const parent = el.parentElement;
    const kind = `${el.tagName}.${el.className}|${parent ? parent.tagName + '.' + parent.getAttribute('class') : ''}`;
    if (kinds.has(kind) || kinds.size >= 40) continue;
    kinds.add(kind);
    const [style0, width0, colour0, shadow0] = look(el);
    el.focus({ preventScroll: true, focusVisible: true });
    if (document.activeElement !== el) continue;
    const [style1, width1, colour1, shadow1] = look(el);
    el.blur();
    const outline = style1 !== 'none' && parseFloat(width1) > 0 && (style1 !== style0 || width1 !== width0 || colour1 !== colour0);
    const shadow = shadow1 !== 'none' && shadow1 !== shadow0;
    if (!outline && !shadow) facts.focus.push(describe(el));
  }
  if (before && before.focus) before.focus({ preventScroll: true });

  // Skip to content (decision 0204): the first place Tab reaches is a link to an element that is on the page.
  const first = [...document.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea, summary, [tabindex]')]
    .find((el) => el.tabIndex >= 0 && !disabled(el) && el.checkVisibility());
  const target = first && /^#./.test(first.getAttribute('href') || '') ? document.getElementById(first.getAttribute('href').slice(1)) : null;
  facts.skip = target ? '' : (first ? describe(first) : 'nothing');
  return facts;
}

// Read the facts in the light colour scheme, then the colours again in the dark one, and put the light one back.
async function readA11y(page, path) {
  await page.emulateMedia({ colorScheme: 'light' });
  const light = await page.evaluate(pageFacts, true);
  await page.emulateMedia({ colorScheme: 'dark' });
  const dark = await page.evaluate(pageFacts, false);
  await page.emulateMedia({ colorScheme: 'light' });
  return { path, light, dark: dark.text };
}

// Round 2 (decision 0204): keyboard order, zoom, text spacing, forced colours and messages after a form is sent.
// Each reader below runs inside the page with the small shared helpers from `lib`.
function lib() {
  const short = (s) => s.replace(/\s+/g, ' ').trim().slice(0, 50);
  const describe = (el) => {
    let d = el.tagName.toLowerCase();
    if (el.id) d += '#' + el.id;
    else if ((el.getAttribute('class') || '').trim()) d += '.' + el.getAttribute('class').trim().split(/\s+/).join('.');
    const name = el.getAttribute('name');
    if (name) d += `[name=${name}]`;
    const words = short(el.innerText || el.textContent || el.getAttribute('aria-label') || '');
    return words ? `${d} "${words}"` : d;
  };
  const seen = (el) => {
    if (!el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;
  };
  const disabled = (el) => !!el.closest(':disabled, [aria-disabled="true"], [inert]');
  // The words a sighted person reads on a control, without the "for screen readers only" part.
  const visibleWords = (el) => {
    const copy = el.cloneNode(true);
    copy.querySelectorAll('.vh').forEach((n) => n.remove());
    return short(copy.textContent || el.value || '');
  };
  return { short, describe, seen, disabled, visibleWords };
}

const run = (page, fn, arg) => page.evaluate(`(() => { const L = (${lib})(); return (${fn})(L, ${JSON.stringify(arg ?? null)}); })()`);

// Keyboard: every control Tab should reach, in page order, with its box on the page; each is marked so the walk
// can name where focus is. Radio buttons of one group are one stop.
function tabTargets(L) {
  const out = [];
  const selector = 'a[href], area[href], button, input:not([type=hidden]), select, textarea, summary, iframe, [tabindex], [contenteditable]';
  for (const el of document.querySelectorAll(selector)) {
    el.removeAttribute('data-a11y-tab');
    if (el.tabIndex < 0 || L.disabled(el) || !el.checkVisibility({ visibilityProperty: true })) continue;
    if (el.tagName === 'SUMMARY' && el.parentElement.querySelector(':scope > summary') !== el) continue;
    const r = el.getBoundingClientRect();
    if (!r.width && !r.height) continue;
    const group = el.type === 'radio' && el.name ? 'radio ' + el.name : '';
    el.setAttribute('data-a11y-tab', String(out.length));
    out.push([L.describe(el), r.x + scrollX, r.y + scrollY, r.width, r.height, group]);
  }
  return out;
}

function focusedNow(L) {
  const el = document.activeElement;
  if (!el || el === document.body || el === document.documentElement) return { at: null };
  const r = el.getBoundingClientRect();
  const shown = r.width > 1 && r.height > 1 && r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth
    && el.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  const at = el.getAttribute('data-a11y-tab');
  return { at: at === null ? L.describe(el) : Number(at), shown };
}

// Press Tab from the first control to past the last, noting where focus is after each press.
async function readKeyboard(page, path) {
  const expected = await run(page, tabTargets);
  const stops = [];
  if (expected.length) {
    await page.evaluate(() => document.querySelector('[data-a11y-tab="0"]').focus());
    stops.push(await run(page, focusedNow));
    let nowhere = 0;  // past the last control focus may leave the page, then come round to the first again
    for (let i = 0; i < expected.length * 2 + 10 && nowhere < 3; i++) {
      await page.keyboard.press('Tab');
      const now = await run(page, focusedNow);
      stops.push(now);
      if (now.at === 0) break;
      nowhere = now.at === null ? nowhere + 1 : 0;
    }
  }
  await page.evaluate(() => document.activeElement && document.activeElement.blur && document.activeElement.blur());
  return { path, keyboard: { expected, stops } };
}

// Reflow (WCAG 1.4.10): how wide the page is, and every box that scrolls sideways without holding a table, chart or
// block of code (the content the standard lets scroll in two directions).
function reflowFacts(L) {
  const scrollers = [];
  for (const el of document.querySelectorAll('body *')) {
    if (el instanceof SVGElement || /^(TABLE|PRE|TEXTAREA|SELECT|INPUT)$/.test(el.tagName)) continue;
    const s = getComputedStyle(el);
    if (!/auto|scroll/.test(s.overflowX) || el.scrollWidth <= el.clientWidth + 1 || !L.seen(el)) continue;
    if (el.querySelector('table, svg, pre, textarea')) continue;
    scrollers.push(L.describe(el));
  }
  return { width: document.documentElement.clientWidth, page: document.documentElement.scrollWidth, scrollers };
}

// Text spacing (WCAG 1.4.12): boxes whose words are cut off (overflow hidden or clipped, or an ellipsis) or spill out
// of a box that keeps its height. Read before and after the spacing is added, so only what the spacing breaks counts.
function clippedFacts(L) {
  const cut = [];
  for (const el of document.querySelectorAll('body *')) {
    if (el instanceof SVGElement || /^(SCRIPT|STYLE|INPUT|SELECT|TEXTAREA|OPTION|IMG|BR|TABLE|TBODY|THEAD|TR)$/.test(el.tagName)) continue;
    if (!L.seen(el) || !(el.innerText || '').trim()) continue;
    const s = getComputedStyle(el);
    const hidesX = /hidden|clip/.test(s.overflowX) || s.textOverflow === 'ellipsis';
    const hidesY = /hidden|clip/.test(s.overflowY);
    const overX = el.scrollWidth > el.clientWidth + 1;
    const overY = el.scrollHeight > el.clientHeight + 1;
    if ((hidesX && overX) || (hidesY && overY)) cut.push(L.describe(el) + ': words cut off');
    else if (s.overflowY === 'visible' && overY && el.children.length === 0) cut.push(L.describe(el) + ': words spill out of their box');
  }
  return { cut, width: document.documentElement.clientWidth, page: document.documentElement.scrollWidth };
}

const SPACING = '* { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; }'
  + ' p { margin-bottom: 2em !important; }';

async function readSpacing(page) {
  const before = await run(page, clippedFacts);
  const style = await page.addStyleTag({ content: SPACING });
  const after = await run(page, clippedFacts);
  await style.evaluate((node) => node.remove());
  const was = new Set(before.cut);
  return { cut: after.cut.filter((c) => !was.has(c)), width: after.width, page: after.page };
}

// A page seen at a zoom: 1280px at 200% is 640 CSS pixels wide, at 400% 320 (decision 0204), each with the spacing.
async function readZoomed(page, path, zoom) {
  return { path, zoom: [{ zoom, ...(await run(page, reflowFacts)), spacing: await readSpacing(page) }] };
}

// Forced colours (Windows High Contrast): controls keep an edge, focus an outline (shadows are removed), chart marks
// and calendar chips stay drawn, and a pressed toggle differs from an unpressed one with the same words by more than
// colour.
function forcedFacts(L) {
  const canvas = getComputedStyle(document.body).backgroundColor;
  const facts = { controls: [], focus: [], marks: [], chips: [], pressed: [] };
  const edge = (s) => ['Top', 'Right', 'Bottom', 'Left'].every((side) => parseFloat(s[`border${side}Width`]) > 0
    && s[`border${side}Style`] !== 'none' && s[`border${side}Color`] !== canvas);
  const ring = (s) => s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0;
  const kindOf = (el) => `${el.tagName}.${el.getAttribute('class') || ''}|${el.parentElement ? el.parentElement.getAttribute('class') : ''}`;
  const kinds = new Set();
  const controls = 'button, .button, [role=button], select, textarea, input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]):not([type=file])';
  for (const el of document.querySelectorAll(controls)) {
    if (!L.seen(el) || kinds.has(kindOf(el))) continue;
    kinds.add(kindOf(el));
    const s = getComputedStyle(el);
    if (!edge(s) && !ring(s)) facts.controls.push(L.describe(el));
  }
  const focusKinds = new Set();
  const before = document.activeElement;
  if (before && before.blur) before.blur();  // each control is measured unfocused, then focused
  for (const el of document.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea, summary')) {
    if (!(el instanceof HTMLElement) || !L.seen(el) || L.disabled(el)) continue;
    if (focusKinds.has(kindOf(el)) || focusKinds.size >= 40) continue;
    focusKinds.add(kindOf(el));
    const s0 = getComputedStyle(el);
    const look0 = [s0.outlineStyle, s0.outlineWidth, s0.outlineColor].join();
    el.focus({ preventScroll: true, focusVisible: true });
    if (document.activeElement !== el) continue;
    const s1 = getComputedStyle(el);  // a live object: read it before the blur
    const look1 = [s1.outlineStyle, s1.outlineWidth, s1.outlineColor].join();
    const shows = ring(s1);
    el.blur();
    if (!shows || look1 === look0) facts.focus.push(L.describe(el));
  }
  if (before && before.focus) before.focus({ preventScroll: true });
  const markKinds = new Set();
  for (const el of document.querySelectorAll('svg [class*="chart-"], svg [class*="exit-"]')) {
    if (!/^(rect|circle|ellipse|path|line|polyline|polygon)$/.test(el.tagName) || /-bg\b|chart-grid/.test(el.getAttribute('class'))) continue;
    const cls = el.getAttribute('class');
    if (markKinds.has(cls)) continue;
    const r = el.getBoundingClientRect();
    if (!r.width && !r.height) continue;
    markKinds.add(cls);
    const s = getComputedStyle(el);
    const filled = s.fill !== 'none' && s.fill !== canvas && parseFloat(s.fillOpacity) > 0;
    const stroked = s.stroke !== 'none' && s.stroke !== canvas && parseFloat(s.strokeWidth) > 0 && parseFloat(s.strokeOpacity) > 0;
    if (!filled && !stroked) facts.marks.push(`${el.tagName}.${cls}`);
  }
  const chipKinds = new Set();
  for (const el of document.querySelectorAll('.cal-chip, .tl-mark')) {
    if (!L.seen(el) || chipKinds.has(el.className)) continue;
    chipKinds.add(el.className);
    if (!edge(getComputedStyle(el))) facts.chips.push(L.describe(el));
  }
  const look = (el) => {
    const s = getComputedStyle(el);
    return [s.borderTopWidth, s.borderTopStyle, s.outlineStyle, s.outlineWidth, s.fontWeight, s.fontStyle, s.textDecorationLine,
      getComputedStyle(el, '::before').content, getComputedStyle(el, '::after').content].join('|');
  };
  const toggles = [...document.querySelectorAll('[aria-pressed]')].filter((el) => L.seen(el));
  const done = new Set();
  for (const on of toggles.filter((el) => el.getAttribute('aria-pressed') === 'true')) {
    const off = toggles.find((el) => el.getAttribute('aria-pressed') !== 'true' && L.visibleWords(el) === L.visibleWords(on));
    if (off && look(off) === look(on) && !done.has(L.visibleWords(on))) {
      done.add(L.visibleWords(on));
      facts.pressed.push(L.describe(on));
    }
  }
  return facts;
}

async function readForced(page, path) {
  await page.emulateMedia({ forcedColors: 'active', colorScheme: 'dark' });
  const forced = await run(page, forcedFacts);
  await page.emulateMedia({ forcedColors: 'none', colorScheme: 'light' });
  return { path, forced };
}

// Whether a page has the parts forced colours most often loses, so it is read with them on (decision 0204).
const hasForcedParts = (page) => page.evaluate(() => !!document.querySelector(
  'svg.chart-svg, .cal-chip, .tl-mark, [aria-pressed], [data-reveal], [data-reveal-field]'));

// Messages after a form is sent (WCAG 4.1.3): read as each page finishes loading, inside the page, before anything
// else can move the keyboard. browser_check.js keeps the reading only when the page came from a form being sent.
function sentScript() {
  window.addEventListener('load', () => {
    const seen = (el) => el.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && el.getBoundingClientRect().height > 1;
    const describe = (el) => {
      let d = el.tagName.toLowerCase();
      if (el.id) d += '#' + el.id;
      else if ((el.getAttribute('class') || '').trim()) d += '.' + el.getAttribute('class').trim().split(/\s+/).join('.');
      const words = (el.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 50);
      return words ? `${d} "${words}"` : d;
    };
    const main = document.querySelector('main') || document.body;
    const live = '[role=status], [role=alert], [aria-live]:not([aria-live=off])';
    const messages = [...main.querySelectorAll('.notice, .problem, [role=alert], #error-summary, [data-focus-here], [role=status]')]
      .filter((el) => seen(el) && (el.innerText || '').trim() && !el.closest('td, th, [role=note]'))
      .filter((el, i, all) => !all.some((other, j) => j !== i && other !== el && other.contains(el)));
    const active = document.activeElement;
    const typing = document.querySelector('[autofocus]');
    const place = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    const onMessage = messages.some((m) => m === active || m.contains(active)) || (place && place === active);
    const atField = active && active !== document.body && (active.hasAttribute('autofocus') || active.closest('#error-summary'));
    const waiting = (!active || active === document.body) && typing && seen(typing);
    if (window.reportSent) window.reportSent(JSON.stringify({
      messages: messages.map(describe),
      unannounced: messages.filter((m) => !m.closest(live)).map(describe),
      focus: !active || active === document.body ? 'the top of the page' : describe(active),
      focusOk: !messages.length || onMessage || !!atField || !!waiting,
    }));
  });
}

module.exports = { readA11y, readKeyboard, readZoomed, readForced, hasForcedParts, sentScript };
