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

module.exports = { readA11y };
