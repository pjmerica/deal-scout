// Smoke test: run the generated page's JS against the fresh data in a DOM stub.
//  1. render every tab x filter/gender variant (fails on throw, empty output, "undefined"/NaN)
//  2. CLICK every wired control (tabs, chips, segmented switches, buttons) so a broken
//     onclick handler fails CI too (e.g. 2026-11-18: tab clicks threw on a removed state field)
//
// "undefined"/NaN means the PAGE CODE printed a missing value. Deal text can contain those words for real (2026-12-22:
// a Slickdeals post whose whole description was a Vineyard Vines URL ending in "-undefined" failed 13 builds in a row
// and froze the site for 25 hours), so string values in the data are scrubbed before the check.
//
// Usage:
//   node tests/smoke.js site/index.html                      # pass/fail
//   node tests/smoke.js site/index.html --find-bad out.json  # on a failure, find the deals that cause it
// --find-bad (scheduled builds, see scout.yml): when the page fails, it removes deals one at a time by bisection until
// the failure goes away, writes [{list, index, title, link, store, error}] to out.json and exits 3. tools/quarantine.py
// then drops them from the page and the smoke test runs again. If no small set of deals explains the failure (a real
// bug in the page code), it exits 1 and the build stops as before.
const fs = require('fs');
const vm = require('vm');

const args = process.argv.slice(2);
const file = args.find(a => !a.startsWith('--')) || 'site/index.html';
const fbIdx = args.indexOf('--find-bad');
const findBadOut = fbIdx >= 0 ? args[fbIdx + 1] : null;
const MAX_BAD = 10;               // more culprits than this is a code bug, not a few odd deals
const FIND_BUDGET_MS = 8 * 60e3;  // give up searching after this long

const html = fs.readFileSync(file, 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
if (!scripts.length) throw new Error('no inline script found');
const script = scripts[scripts.length - 1];
const DATA_AT = script.indexOf('const DATA = ');
if (DATA_AT < 0) throw new Error('no "const DATA = " in the page script');
const DATA_END = script.indexOf('\n', DATA_AT);
const DATA = JSON.parse(script.slice(DATA_AT + 13, DATA_END).replace(/;\s*$/, ''));

// Deal text is not page output: "undefined"/"NaN" inside a scraped string is real text, so it is spelled differently
// for the test. Keys and non-strings are untouched.
function scrub(v) {
  if (typeof v === 'string') return v.replace(/undefined/g, 'undef_ined').replace(/NaN/g, 'N_aN');
  if (Array.isArray(v)) return v.map(scrub);
  if (v && typeof v === 'object') { const o = {}; for (const k of Object.keys(v)) o[k] = scrub(v[k]); return o; }
  return v;
}

const harness = `
;globalThis.__run = () => {
  const out = {};
  const check = (label) => {
    const h = document.getElementById('main').innerHTML;
    if (!h || h.length < 50) throw new Error('empty render: ' + label);
    const clean = h.replace(/data-[a-z]+="[^"]*"/g, '');
    const bad = clean.search(/undefined|NaN/);
    if (bad >= 0) throw new Error('"undefined"/NaN in ' + label + ': ' + clean.slice(Math.max(0, bad - 120), bad + 40));
    return h;
  };
  const reset = (tab) => Object.assign(state, {tab, q:'', sort:'score', minOff:0, maxPrice:0, newOnly:false, bestClothing:false,
      promoOnly:false, limit:60, gender:'all', inclUnlabeled:false, source:'', wcats:new Set(), wsub:new Set()});
  const variants = [{}, {sort:'off'}, {sort:'saved'}, {sort:'ends'}, {minOff:50}, {newOnly:true}, {q:'jacket'}, {bestClothing:true},
                    {promoOnly:true}, {gender:"Men's"}, {gender:"Women's"}, {gender:'Kids'},
                    {gender:"Women's", inclUnlabeled:true}, {gender:"Men's", bestClothing:true}, {gender:"Women's", promoOnly:true}];
  const counts = {};
  for (const t of TABS) for (const v of variants) {
    reset(t.id); Object.assign(state, v); render();
    const h = check(t.id + ' ' + JSON.stringify(v));
    out[t.id] = h.length;
    if (Object.keys(v).length <= 1 && (v.gender || !Object.keys(v).length) && ['best','clothing','brands'].includes(t.id))
      counts[t.id + ':' + (v.gender || 'all')] = (h.match(/class="(item|brand)[ "]/g) || []).length;
  }
  // Watching: each watched thing, each of its sub-filters, the price limit, and a 👀 badge jump
  let watchChecks = 0;
  for (const w of WATCH_LABELS) {
    reset('watch'); state.wcats = new Set([w]); render(); check('watch ' + w); watchChecks++;
    for (const s of (WATCH_SUBS[w] || [])) { state.wsub = new Set([s]); render(); check('watch ' + w + ' / ' + s); watchChecks++; }
    state.wsub = new Set(['__other__']); state.wcats.delete(w); pruneSubs();
    if (state.wsub.size) throw new Error('sub-filter left behind after unpicking ' + w);
  }
  for (const p of [25, 100]) { reset('watch'); state.maxPrice = p; render(); check('watch max $' + p); reset('all'); state.maxPrice = p; render(); check('all max $' + p); }
  if (WATCH_LABELS.length) { reset('best'); openWatch(WATCH_LABELS[0]); check('openWatch'); if (state.tab !== 'watch') throw new Error('badge jump did not open Watching'); }
  // one watched thing picked: a bookmarkable link to it, and every label has a slug the link can find
  if (WATCH_LABELS.length) {
    reset('watch'); state.wcats = new Set([WATCH_LABELS[0]]); render(); const hl = check('watch link');
    if (!hl.includes('#watch/' + watchSlug(WATCH_LABELS[0]))) throw new Error('watch link missing');
    if (new Set(WATCH_LABELS.map(watchSlug)).size !== WATCH_LABELS.length) throw new Error('two watched labels share a link slug');
  }
  // "New for you": a visit long ago makes every watched deal new (badge on cards, "· N new" on the chips)
  if (WATCH_LABELS.length) {
    watchSeen = '2000-01-01T00:00'; reset('watch'); render(); const hw = check('watch new for you');
    if (!hw.includes('New for you') || !hw.includes(' new</small>')) throw new Error('"New for you" badge or chip count missing');
    watchSeen = null;
  }
  out.watchChecks = watchChecks;
  // a gender view may only be empty if the unfiltered view is empty too (e.g. --quick skips brand stores)
  for (const k of Object.keys(counts))
    if (!counts[k] && !k.endsWith('Kids') && counts[k.split(':')[0] + ':all']) throw new Error('empty gender view ' + k);

  // --- click everything ---
  let clicks = 0;
  const click = (b, label) => { if (b && typeof b.onclick === 'function') { b.onclick(); clicks++; check('after click ' + label); } };
  renderTabs();
  const tabButtons = __lastLists[__lastLists.length - 1].slice();
  for (const tb of tabButtons) {
    click(tb, 'tab ' + tb.dataset.tab);
    const before = __lastLists.length;
    render();  // re-render so this tab's controls are wired, then click each control list once
    const lists = __lastLists.slice(before).map(l => l.slice());
    for (const l of lists) for (const b of l) { click(b, tb.dataset.tab + ' ' + JSON.stringify(b.dataset)); reset(tb.dataset.tab); render(); }
    for (const id of ['newBtn', 'promoBtn', 'more', 'unlab', 'sort', 'minOff', 'maxPrice', 'source']) {
      const e = __el(id);
      if (typeof e.onclick === 'function') click(e, tb.dataset.tab + ' #' + id);
      if (typeof e.onchange === 'function') { e.value = id === 'sort' ? 'off' : id === 'minOff' || id === 'maxPrice' ? '50' : ''; e.onchange({target: e}); clicks++; check(tb.dataset.tab + ' change #' + id); }
      if (typeof e.oninput === 'function') { e.oninput({target: {value: 'a', selectionStart: 1}}); clicks++; check(tb.dataset.tab + ' input #' + id); }
      e.onclick = e.onchange = null;
    }
    const q = __el('q'); if (typeof q.oninput === 'function') { q.oninput({target: {value: 'shoe', selectionStart: 4}}); clicks++; check(tb.dataset.tab + ' search'); q.oninput = null; }
    reset(tb.dataset.tab);
  }
  out.genderCounts = counts;
  out.clicks = clicks;
  return out;
};`;

// One full smoke run in a fresh DOM stub and context. Throws on any failure.
function runSmoke(data) {
  const els = {};
  const lastLists = [];
  function el(id) {
    if (!els[id]) els[id] = { id, innerHTML: '', textContent: '', value: '', href: '', offsetTop: 0, style: {}, dataset: {},
      setAttribute() {}, getAttribute() { return null; }, focus() {}, setSelectionRange() {}, querySelectorAll: qsa };
    return els[id];
  }
  // Minimal querySelectorAll: builds stub elements (with dataset) from the rendered HTML,
  // so handlers the page assigns can be clicked afterwards.
  function qsa(sel) {
    let src, attrRe;
    if (sel === '#tabs button') { src = el('tabs').innerHTML; attrRe = /data-tab="([^"]*)"/g; }
    else if (sel.includes('[data-g]')) { src = el('main').innerHTML; attrRe = /data-g="([^"]*)"/g; }
    else if (sel.includes('[data-v]')) { src = el('main').innerHTML; attrRe = /<button[^>]*data-v="([^"]*)"/g; }
    else if (sel === '.chip') { src = el('main').innerHTML; attrRe = /class="chip[^"]*" data-k="([^"]*)" data-v="([^"]*)"/g; }
    else return [];
    const out = [...src.matchAll(attrRe)].map(m => {
      const unesc = s => s.replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/&quot;/g, '"');
      const ds = sel === '#tabs button' ? { tab: m[1] } : sel.includes('[data-g]') ? { g: unesc(m[1]) }
               : sel === '.chip' ? { k: m[1], v: unesc(m[2]) } : { v: unesc(m[1]) };
      return { dataset: ds, onclick: null };
    });
    lastLists.push(out);
    return out;
  }
  const document = { getElementById: el, querySelectorAll: qsa, addEventListener() {}, body: { appendChild() {} },
    documentElement: { setAttribute() {}, getAttribute() { return null; } } };
  const ctx = { document, console, Date, Math, JSON, Set, Map, Object, Array, String, Number, RegExp, Error,
    localStorage: { getItem: () => null, setItem() {} }, matchMedia: () => ({ matches: false }),
    window: { scrollTo() {}, scrollY: 0 } };
  ctx.__lastLists = lastLists;
  ctx.__el = el;
  vm.createContext(ctx);
  const src = script.slice(0, DATA_AT) + 'const DATA = ' + JSON.stringify(scrub(data)) + ';' + script.slice(DATA_END);
  vm.runInContext(src + harness, ctx, { filename: 'page.js' });
  const res = ctx.__run();
  if (!el('stats').innerHTML.includes('stat')) throw new Error('header stats did not render');
  if (res.clicks < 30) throw new Error('too few controls exercised: ' + res.clicks);
  return res;
}

// The kind of failure, without the tab/variant label or the page snippet: '"undefined"/NaN', 'empty render',
// "Cannot read properties of null (reading 'toFixed')", ...
const kind = e => String((e && e.message) || e).split(/ in |: /)[0].slice(0, 100);
const LISTS = ['items', 'brand_sales'];

function without(removed) {
  const gone = new Set(removed.map(([l, i]) => l + ':' + i));
  const d = Object.assign({}, DATA);
  for (const l of LISTS) d[l] = (DATA[l] || []).filter((_, i) => !gone.has(l + ':' + i));
  return d;
}

// Bisection: with `bad` removed the page still fails with `target`; find the first deal (in page order) whose removal,
// together with everything before it, makes that failure go away. Repeat until the page passes or MAX_BAD is reached.
function findBad(firstErr) {
  const t0 = Date.now();
  const errOf = removed => { try { runSmoke(without(removed)); return null; } catch (e) { return e; } };
  const cands = [];
  for (const l of LISTS) (DATA[l] || []).forEach((_, i) => cands.push([l, i]));
  const bad = [];
  const errors = [];
  let err = firstErr;
  while (err) {
    if (bad.length >= MAX_BAD || Date.now() - t0 > FIND_BUDGET_MS) return null;
    const target = kind(err);
    const taken = new Set(bad.map(([l, i]) => l + ':' + i));
    const rest = cands.filter(([l, i]) => !taken.has(l + ':' + i));
    const fails = k => { const e = errOf(bad.concat(rest.slice(0, k))); return !!e && kind(e) === target; };
    if (fails(rest.length)) return null;  // not caused by any deal: a bug in the page code
    let lo = 0, hi = rest.length;         // fails(lo) is true, fails(hi) is false
    while (hi - lo > 1) {
      if (Date.now() - t0 > FIND_BUDGET_MS) return null;
      const mid = (lo + hi) >> 1;
      if (fails(mid)) lo = mid; else hi = mid;
    }
    bad.push(rest[hi - 1]);
    errors.push(String(err.message || err).slice(0, 300));
    err = errOf(bad);
  }
  return bad.map(([l, i], n) => {
    const x = DATA[l][i] || {};
    return { list: l, index: i, title: x.title || x.store || '', link: x.link || x.url || '', store: x.store || '',
             error: errors[n] };
  });
}

let res;
try {
  res = runSmoke(DATA);
} catch (e) {
  if (!findBadOut) throw e;
  console.error('smoke FAILED:', e.message);
  const bad = findBad(e);
  if (!bad) {
    console.error(`no set of up to ${MAX_BAD} deals explains the failure: a bug in the page code. Build stops.`);
    process.exit(1);
  }
  fs.writeFileSync(findBadOut, JSON.stringify(bad, null, 1));
  console.error(`the page passes without ${bad.length} deal(s), listed in ${findBadOut}:`);
  for (const b of bad) console.error(`  ${b.list}[${b.index}] ${b.title.slice(0, 90)} | ${b.link.slice(0, 90)}`);
  process.exit(3);
}
console.log('smoke OK:', JSON.stringify(res));
