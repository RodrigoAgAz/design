'use strict';
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = n => n == null ? '–' : Number(n).toLocaleString('es-ES');
const fg = n => n == null || isNaN(n) ? '–' : Number(n).toFixed(n < 0.1 ? 2 : 1);
const f1 = n => n == null || isNaN(n) ? '–' : Number(n).toFixed(1);
const sgn = (n, d = 1) => n == null || isNaN(n) ? '–' : (n > 0 ? '+' : n < 0 ? '−' : '±') + Math.abs(n).toFixed(d);
const cls = n => n > 0 ? 'up' : n < 0 ? 'down' : 'mut';
const hhmm = iso => iso && !/^2026-11-28T23:00/.test(iso) ? new Date(iso).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit', second: '2-digit', timeZone: 'Europe/Madrid' }) : '–';
const SRC = 'Ministerio del Interior (provisional)';

let META = null, S = null, MAP = null, MEDIA = null, HEAD = null;
let mode = 'lead', selected = null, view = null;
const G = {};

const PAGES = /github\.io$/.test(location.hostname);
const RAW = 'https://raw.githubusercontent.com/RodrigoAgAz/design/live-data/';
const API = 'https://api.github.com/repos/RodrigoAgAz/design/contents/';
async function getLive() {
  if (!PAGES) return j('live.json');
  // raw.githubusercontent (no rate limit); if it looks stale, try the contents API (fresh, 60 req/h)
  let b = null;
  try { b = await j(RAW + 'live.json?t=' + Date.now()); } catch (e) {}
  if (!b || Date.now() - new Date(b.fetchedAt) > 90000) {
    try { const r = await fetch(API + 'live.json?ref=live-data', { headers: { accept: 'application/vnd.github.raw+json' } }); if (r.ok) { const c = await r.json(); if (!b || c.fetchedAt > b.fetchedAt) b = c; } } catch (e) {}
  }
  if (!b) throw new Error('no data');
  return b;
}
async function j(u) { const r = await fetch(u, { cache: 'no-store' }); if (!r.ok) throw new Error(r.status); return r.json(); }

async function boot() {
  [META, MAP] = await Promise.all([j('meta.json'), j('map.json')]);
  for (const [k, label, color, bloc] of META.groups) G[k] = { key: k, label, color, bloc };
  drawMapBase();
  await refresh();
  // cheap 10 s check of a tiny stamp file; full data only when the server has published new data
  let lastFull = Date.now();
  setInterval(async () => {
    if (window.__replay || document.hidden) return;
    try {
      const st = await j(PAGES ? RAW + 'stamp.json?t=' + Date.now() : 'stamp.json');
      if (!S || st.fetchedAt !== S.fetchedAt || Date.now() - lastFull > 60000) { lastFull = Date.now(); await refresh(); }
    } catch (e) { if (Date.now() - lastFull > 30000) { lastFull = Date.now(); refresh(); } }
  }, 10000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
  setInterval(tick, 1000);
}

async function refresh() {
  if (window.__replay) return;
  $('#refresh').style.opacity = .4;
  try { S = await getLive(); MEDIA = S.media; HEAD = S.headlines; render(); } catch (e) { $('#ago').textContent = 'offline – retrying'; }
  $('#refresh').style.opacity = 1;
}
function tick() {
  if (!S || !S.fetchedAt) return;
  const s = Math.round((Date.now() - new Date(S.fetchedAt)) / 1000);
  const el = $('#ago');
  el.textContent = s > 120 ? `⚠ STALE: last data ${hhmm(S.fetchedAt)} (${Math.round(s / 60)} min ago)` : `updated ${hhmm(S.fetchedAt)} (${s}s ago)`;
  el.style.color = s > 120 ? 'var(--red)' : '';
  el.style.fontWeight = s > 120 ? '700' : '';
}

const provs = () => (S?.provinces || []).slice().sort((a, b) => a.name.localeCompare(b.name, 'es'));
const leader = p => (p.parties || []).find(x => x.votes > 0);
function seatsByGroup(list) { const o = {}; for (const x of list || []) o[x.group] = (o[x.group] || 0) + (x.seats || 0); return o; }
function seatDelta(p) {
  const a = seatsByGroup(p.parties23), b = seatsByGroup(p.parties);
  const d = {}; for (const g of new Set([...Object.keys(a), ...Object.keys(b)])) d[g] = (b[g] || 0) - (a[g] || 0);
  return d;
}
const allocated = p => (p.parties || []).reduce((s, x) => s + x.seats, 0);

function render() {
  renderBanner(); renderSummary(); colorMap(); renderList(); renderParties(); renderTight(); renderSources(); tick();
  if (selected) openSheet(selected, true);
}

function renderBanner() {
  const c = S.lastChange, b = $('#banner');
  if (!c) { b.classList.add('hidden'); return; }
  b.classList.remove('hidden');
  b.innerHTML = `🔁 <b>${esc(c.prov)}</b>: seat ${c.from ? esc(G[c.from]?.label) : '–'} → <b>${c.to ? esc(G[c.to]?.label) : '–'}</b> · ${hhmm(c.t)} · ${f1(c.counted)}% counted`;
}

function renderSummary() {
  const n = S.national; if (!n) return;
  const gs = n.groups.slice().sort((a, b) => b.seats - a.seats || b.votes - a.votes || b.forecast - a.forecast);
  const tot = gs.reduce((s, g) => s + g.seats, 0);
  const bloc = k => gs.filter(g => G[g.key]?.bloc === k).reduce((s, g) => s + g.seats, 0);
  const blocF = k => gs.filter(g => G[g.key]?.bloc === k).reduce((s, g) => s + g.forecast, 0);
  const order = ['R', 'O', 'L'];
  const barGs = gs.slice().sort((a, b) => order.indexOf(G[a.key].bloc) - order.indexOf(G[b.key].bloc) || (G[a.key].bloc === 'L' ? a.seats - b.seats : b.seats - a.seats));
  const tdiff = n.turnout23 != null && n.turnout ? n.turnout - n.turnout23 : null;
  $('#summary').innerHTML = `<div class="card">
    <div class="kpis">
      <div><b>${f1(n.counted)}%</b><small>counted</small></div>
      <div><b>${n.turnout ? f1(n.turnout) + '%' : '–'}</b><small>turnout <span class="${cls(tdiff)}">${tdiff == null ? '' : sgn(tdiff) + ' vs 23'}</span></small></div>
      <div><b>${tot}</b><small>of 350 allocated</small></div>
    </div>
    <div class="bar">${barGs.filter(g => g.seats).map(g => `<div style="width:${g.seats / 350 * 100}%;background:${G[g.key].color}" title="${esc(G[g.key].label)}"></div>`).join('')}<span class="maj"></span></div>
    <div class="blocs"><div><b>${bloc('R')}</b> PP+Vox+UPN-PP+CC <span class="mut">fcst ${blocF('R')}</span></div><div style="text-align:right"><b>${bloc('L')}</b> Left+nat. <span class="mut">fcst ${blocF('L')}</span></div></div><div class="note" style="text-align:center">majority 176 · others ${bloc('O')}</div>
    <div class="chips">${gs.filter(g => g.seats || g.forecast || g.pct > 0.5).map(g => `<div class="chip" style="border-color:${G[g.key].color}">
      <div>${esc(G[g.key].label)}</div><b>${g.seats}</b> ${tot ? `<span class="${cls(g.seats - g.seats23)}">${sgn(g.seats - g.seats23, 0)}</span>` : `<span class="mut">23: ${g.seats23}</span>`}
      <div class="mut">${f1(g.pct)}% <span class="${cls(g.pct - g.pct23)}">${n.valid ? sgn(g.pct - g.pct23) : ''}</span></div>
      <div class="mut">fcst ${g.forecast}</div></div>`).join('')}</div>
    <div class="src">${SRC} · feed ${hhmm(n.updated)} · fetched ${hhmm(S.fetchedAt)} · seats = sum of official provincial seats · Δ vs 2023 official results</div>
  </div>`;
}

// ---------------- map ----------------
const NS = 'http://www.w3.org/2000/svg';
function drawMapBase() {
  const svg = $('#map');
  svg.setAttribute('viewBox', `0 0 ${MAP.w} ${MAP.h}`);
  view = { x: 0, y: 0, w: MAP.w, h: MAP.h };
  let html = '';
  const labels = { can: 'Canarias', ceu: 'Ceuta', mel: 'Melilla' };
  const codes = { ceu: '51', mel: '52' };
  for (const [k, [x, y, w, h]] of Object.entries(MAP.boxes)) {
    // whole inset box is a tap target for Ceuta/Melilla
    html += `<rect class="box${codes[k] ? ' boxhit' : ''}" ${codes[k] ? `data-code="${codes[k]}"` : ''} x="${x}" y="${y}" width="${w}" height="${h}" rx="12"/><rect class="box" x="${x}" y="${y}" width="${w}" height="${h}" rx="12"/><text x="${x + 10}" y="${y + 24}">${labels[k]}</text>`;
  }
  for (const [code, d] of Object.entries(MAP.paths)) html += `<path data-code="${code}" d="${d}"/>`;
  svg.innerHTML = html;
  setupPanZoom(svg);
}
function setView() { $('#map').setAttribute('viewBox', `${view.x} ${view.y} ${view.w} ${view.h}`); }
function zoom(f, cx, cy) {
  const nw = Math.min(MAP.w, Math.max(MAP.w / 8, view.w / f)); const k = nw / view.w;
  cx = cx ?? view.x + view.w / 2; cy = cy ?? view.y + view.h / 2;
  view.x = cx - (cx - view.x) * k; view.y = cy - (cy - view.y) * k; view.w = nw; view.h = view.h * k;
  clampView(); setView();
}
function clampView() {
  view.x = Math.max(-view.w * .2, Math.min(MAP.w - view.w * .8, view.x));
  view.y = Math.max(-view.h * .2, Math.min(MAP.h - view.h * .8, view.y));
}
function setupPanZoom(svg) {
  const pts = new Map(); let start = null, moved = false;
  const toSvg = (cx, cy) => { const r = svg.getBoundingClientRect(); return [view.x + (cx - r.left) / r.width * view.w, view.y + (cy - r.top) / r.height * view.h]; };
  svg.addEventListener('pointerdown', e => {
    svg.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]);
    moved = false; start = { view: { ...view }, pts: new Map(pts), target: e.target };
  });
  svg.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    const r = svg.getBoundingClientRect(); const scale = start.view.w / r.width;
    const arr = [...pts.values()], arr0 = [...start.pts.values()];
    if (arr.length === 1 && arr0.length === 1) {
      const dx = arr[0][0] - arr0[0][0], dy = arr[0][1] - arr0[0][1];
      if (Math.hypot(dx, dy) > 8) moved = true;
      if (moved && start.view.w < MAP.w) { view.x = start.view.x - dx * scale; view.y = start.view.y - dy * scale; clampView(); setView(); }
    } else if (arr.length >= 2 && arr0.length >= 2) {
      moved = true;
      const d0 = Math.hypot(arr0[0][0] - arr0[1][0], arr0[0][1] - arr0[1][1]);
      const d1 = Math.hypot(arr[0][0] - arr[1][0], arr[0][1] - arr[1][1]);
      const k = d0 / d1; const nw = Math.min(MAP.w, Math.max(MAP.w / 8, start.view.w * k)); const kk = nw / start.view.w;
      const mx0 = (arr0[0][0] + arr0[1][0]) / 2, my0 = (arr0[0][1] + arr0[1][1]) / 2;
      const mx1 = (arr[0][0] + arr[1][0]) / 2, my1 = (arr[0][1] + arr[1][1]) / 2;
      const sx = start.view.x + (mx0 - r.left) * scale, sy = start.view.y + (my0 - r.top) * scale;
      view.w = nw; view.h = start.view.h * kk;
      view.x = sx - (mx1 - r.left) * scale * kk; view.y = sy - (my1 - r.top) * scale * kk;
      clampView(); setView();
    }
  });
  const end = e => {
    const wasSingle = start && start.pts.size === 1 && pts.size === 1;
    pts.delete(e.pointerId);
    if (wasSingle && !moved && e.type === 'pointerup') {
      const el = document.elementFromPoint(e.clientX, e.clientY);
      const code = el && el.getAttribute && el.getAttribute('data-code');
      if (code) openSheet(code);
    }
    if (pts.size) start = { view: { ...view }, pts: new Map(pts) };
  };
  svg.addEventListener('pointerup', end); svg.addEventListener('pointercancel', end);
  svg.addEventListener('wheel', e => { e.preventDefault(); const [x, y] = toSvg(e.clientX, e.clientY); zoom(e.deltaY < 0 ? 1.25 : 0.8, x, y); }, { passive: false });
  $('#zin').onclick = () => zoom(1.5); $('#zout').onclick = () => zoom(1 / 1.5);
  $('#zreset').onclick = () => { view = { x: 0, y: 0, w: MAP.w, h: MAP.h }; setView(); };
}

function provColor(p) {
  if (!p || p.error) return ['#555', 1];
  if (mode === 'lead') {
    const l = leader(p); if (!l) return ['#6b7480', .25];
    return [G[l.group]?.color || '#999', .22 + .78 * Math.min(1, p.counted / 100)];
  }
  if (mode === 'turnout') {
    if (!p.turnout || p.turnout23 == null) return ['#6b7480', .25];
    const d = p.turnout - p.turnout23; const k = Math.min(1, Math.abs(d) / 10);
    return [d >= 0 ? '#ff8c1a' : '#3d7bff', .15 + .85 * k];
  }
  if (mode === 'seats') {
    if (!allocated(p)) return ['#6b7480', .25];
    const d = seatDelta(p); const gain = Object.entries(d).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
    if (!gain.length) return ['#6b7480', .35];
    const moved = gain.reduce((s, [, v]) => s + v, 0);
    return [G[gain[0][0]]?.color || '#999', moved >= 2 ? .95 : .55];
  }
  if (mode === 'tight') {
    if (!p.dh || p.gapPts == null && p.dh.gapPts == null) return ['#6b7480', .25];
    const g = p.dh.gapPts;
    return g < .25 ? ['#d7191c', 1] : g < .5 ? ['#f03b20', .85] : g < 1 ? ['#fd8d3c', .8] : ['#6b7480', .35];
  }
}
function colorMap() {
  const byCode = Object.fromEntries((S.provinces || []).map(p => [p.code, p]));
  document.querySelectorAll('#map path').forEach(el => {
    const [c, o] = provColor(byCode[el.dataset.code]);
    el.setAttribute('fill', c); el.setAttribute('fill-opacity', o);
    el.classList.toggle('sel', el.dataset.code === selected);
  });
  const L = {
    lead: () => { const seen = [...new Set((S.provinces || []).map(p => leader(p)?.group).filter(Boolean))]; return (seen.length ? seen.map(g => `<span><i style="background:${G[g].color}"></i>${esc(G[g].label)}</span>`).join('') : '<span>No votes counted yet</span>') + '<span>· paler = less counted</span>'; },
    turnout: () => `<span><i style="background:#3d7bff"></i>lower than 2023</span><span><i style="background:#ff8c1a"></i>higher than 2023</span><span>· full colour = 10+ pts</span>`,
    seats: () => `<span>Colour = party gaining seats vs 2023 (official 2023 seats in each province)</span><span><i style="background:#6b7480"></i>no change</span>`,
    tight: () => `<span><i style="background:#d7191c"></i>&lt;0.25 pt</span><span><i style="background:#f03b20"></i>&lt;0.5</span><span><i style="background:#fd8d3c"></i>&lt;1 pt</span><span><i style="background:#6b7480"></i>safer</span><span>· D'Hondt on live votes</span>`,
  };
  $('#legend').innerHTML = L[mode]();
}
document.querySelectorAll('.modes button').forEach(b => b.onclick = () => {
  mode = b.dataset.mode; document.querySelectorAll('.modes button').forEach(x => x.classList.toggle('on', x === b)); colorMap();
});

function provRow(p) {
  const l = leader(p); const [c, o] = provColor(p);
  const extra = mode === 'tight' && p.dh?.gapPts != null ? `gap ${fg(p.dh.gapPts)} pt` : mode === 'turnout' && p.turnout ? `${sgn(p.turnout - p.turnout23)} pt` : l ? `${esc(G[l.group]?.label)} ${f1(l.pct)}%` : '';
  return `<div class="pitem" data-code="${p.code}"><span class="sw" style="background:${c};opacity:${Math.max(o, .35)}"></span>
    <div class="nm">${esc(p.name)}<small>${p.seats ?? '?'} seats · ${f1(p.counted)}% counted${p.tight ? ' · <b style="color:var(--red)">tight</b>' : ''}</small></div>
    <div class="rt">${extra}</div></div>`;
}
function renderList() {
  const q = $('#search').value.trim().toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const list = provs().filter(p => !q || p.name.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').includes(q));
  $('#plist').innerHTML = list.map(provRow).join('') || '<p class="note">No match</p>';
}
$('#search').addEventListener('input', renderList);
document.addEventListener('click', e => { const it = e.target.closest('.pitem'); if (it) openSheet(it.dataset.code); });

// ---------------- province sheet ----------------
function openSheet(code, rerender) {
  selected = code;
  const p = (S.provinces || []).find(x => x.code === code); if (!p) return;
  $('#sheet').classList.remove('hidden'); document.body.style.overflow = 'hidden';
  $('#sheet-title').textContent = p.name;
  const sd = seatDelta(p);
  const v23 = {}; for (const x of p.parties23 || []) { v23[x.group] = (v23[x.group] || 0) + x.pct; }
  const name = c => { const x = p.parties.find(y => y.code === c); return x ? x.siglas : c; };
  const dh = p.dh;
  const tdiff = p.turnout && p.turnout23 != null ? p.turnout - p.turnout23 : null;
  const rows = p.parties.filter(x => x.votes > 0 || x.seats).map(x => {
    const g = G[x.group] || G.OTH;
    const dseat = x.group !== 'OTH' ? sd[x.group] : null;
    return `<tr><td><span class="dot" style="background:${g.color}"></span>${esc(x.siglas)}${x.group !== 'OTH' && x.siglas.toUpperCase() !== g.label.toUpperCase() ? ` <span class="mut">(${esc(g.label)})</span>` : ''}</td>
      <td>${fmt(x.votes)}</td><td>${f1(x.pct)}</td><td class="${cls(x.pct - (v23[x.group] || 0))}">${x.group !== 'OTH' ? sgn(x.pct - (v23[x.group] || 0)) : ''}</td>
      <td><b>${x.seats}</b></td><td class="${cls(dseat)}">${dseat == null ? '' : sgn(dseat, 0)}</td></tr>`;
  }).join('');
  const s23 = (p.parties23 || []).filter(x => x.seats).map(x => `${esc(x.siglas)} ${x.seats}`).join(', ');
  $('#sheet-body').innerHTML = `
    <div class="card"><div class="kpis">
      <div><b>${p.seats ?? '?'}</b><small>seats at stake</small></div>
      <div><b>${f1(p.counted)}%</b><small>counted</small></div>
      <div><b>${p.turnout ? f1(p.turnout) + '%' : '–'}</b><small>turnout <span class="${cls(tdiff)}">${tdiff == null ? '' : sgn(tdiff) + ' vs 23'}</span></small></div></div>
      <div class="src">${SRC} · feed ${hhmm(p.updated)} · ${p.ccaa}</div></div>
    <div class="card ${p.tight ? 'tight' : ''}"><h3 style="margin-top:0">Last-seat fight ${p.tight ? '<span class="badge">TIGHT</span>' : ''}</h3>
      ${dh && dh.last ? `<div>Final seat: <b>${esc(name(dh.last.party))}</b> <span class="mut">(quotient ${fmt(dh.last.quotient)}, divisor ${dh.last.divisor})</span></div>
      <div>Next in line: <b>${dh.next ? esc(name(dh.next.party)) : '–'}</b> ${dh.next ? `<span class="mut">(quotient ${fmt(dh.next.quotient)})</span>` : ''}</div>
      <div>Gap: <b>${fmt(dh.gapVotes)} votes</b> = <b>${fg(dh.gapPts)} pts</b> of valid votes</div>
      ${p.dhMismatch ? '<div class="badge warn">my D\'Hondt differs from official seat allocation</div>' : ''}`
      : '<div class="note">No votes counted yet.</div>'}
      <div class="src">D'Hondt computed here from live official votes, 3% provincial threshold (valid votes incl. blank). Gap = extra votes the runner-up needs, others unchanged.</div></div>
    <div class="card scroll"><table><thead><tr><th>Party</th><th>Votes</th><th>%</th><th>Δ%23</th><th>Seats</th><th>Δ23</th></tr></thead><tbody>${rows || '<tr><td colspan="6" class="note">No votes counted yet</td></tr>'}</tbody></table>
      <div class="src">${p.partial ? '<b>Only the top 3 parties are available yet; full detail loads within a few minutes.</b><br>' : ''}${p.detailBehind ? '<b>Party detail as of ' + hhmm(p.detailAt) + '; % counted above is newer.</b><br>' : ''}${SRC} · detail ${hhmm(p.detailAt || p.updated)} · valid ${fmt(p.valid)} · blank ${fmt(p.blank)} · null ${fmt(p.nulls)}<br>2023 seats here: ${s23 || '–'} (official 2023 results via same feed). Δ by party group, see mapping in Sources.</div></div>
    <div class="card"><h3 style="margin-top:0">Municipalities</h3><div id="muni" class="note">Loading…</div></div>
    <p class="note">Swipe left/right or use ‹ › for the next province.</p>`;
  colorMap();
  loadMuni(p.code);
}
function closeSheet() { selected = null; $('#sheet').classList.add('hidden'); document.body.style.overflow = ''; colorMap(); }
function step(d) { const l = provs(); const i = l.findIndex(p => p.code === selected); const n = l[(i + d + l.length) % l.length]; $('#sheet-body').scrollTop = 0; openSheet(n.code); }
$('#close').onclick = closeSheet; $('#prev').onclick = () => step(-1); $('#next').onclick = () => step(1);
(() => { let x0 = null, y0 = null; const b = $('#sheet-body');
  b.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
  b.addEventListener('touchend', e => { if (x0 == null) return; const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0; if (Math.abs(dx) > 70 && Math.abs(dx) > 2 * Math.abs(dy) && !e.target.closest('.scroll')) step(dx < 0 ? 1 : -1); x0 = null; });
})();
async function loadMuni(code) {
  const el = $('#muni'); if (!el) return;
  try {
    const m = PAGES ? await j(RAW + 'muni/' + code + '.json?t=' + Math.floor(Date.now() / 60000)) : await j('api/muni?code=' + code);
    if (selected !== code) return;
    if (!m.available) { el.innerHTML = esc(m.note || 'Not available from the feed.'); return; }
    el.outerHTML = `<div class="scroll" style="max-height:420px;overflow:auto"><table><thead><tr><th>Municipality</th><th>Counted</th><th>1st</th><th>%</th><th>2nd</th><th>%</th></tr></thead><tbody>${m.rows.map(r => `<tr><td>${esc(r.name)}</td><td>${f1(r.counted)}%</td><td>${esc(r.first || '–')}</td><td>${f1(r.firstPct)}</td><td>${esc(r.second || '')}</td><td>${r.second ? f1(r.secondPct) : ''}</td></tr>`).join('')}</tbody></table></div><div class="src">${SRC} · fetched ${hhmm(m.fetchedAt)}</div>`;
  } catch (e) { el.textContent = 'Municipality data unavailable (' + e.message + ')'; }
}

// ---------------- parties tab ----------------
function renderParties() {
  const n = S.national; if (!n) return;
  const gs = n.groups.slice().sort((a, b) => b.seats - a.seats || b.votes - a.votes || b.forecast - a.forecast);
  $('#tab-parties').innerHTML = `<div class="card scroll"><h3 style="margin-top:0">National · ${f1(n.counted)}% counted</h3>
    <table><thead><tr><th>Party</th><th>Seats</th><th>Δ23</th><th>Fcst</th><th>±Fcst</th><th>Vote %</th><th>Δ23</th></tr></thead><tbody>
    ${gs.map(g => `<tr><td><span class="dot" style="background:${G[g.key].color}"></span>${esc(G[g.key].label)}</td><td><b>${g.seats}</b></td><td class="${cls(g.seats - g.seats23)}">${sgn(g.seats - g.seats23, 0)}</td><td>${g.forecast || '–'}</td><td class="${cls(g.seats - g.forecast)}">${sgn(g.seats - g.forecast, 0)}</td><td>${f1(g.pct)}</td><td class="${cls(g.pct - g.pct23)}">${n.valid ? sgn(g.pct - g.pct23) : '–'}</td></tr>`).join('')}
    </tbody></table>
    <div class="src">${SRC} · feed ${hhmm(n.updated)} · seats = sum of official provincial allocations; vote % from national scope; 2023 = official 2023 results (Sumar compared with Frente Amplio). Forecast = your figures.</div></div>
    <div class="card"><div class="row"><span>Votes counted</span><b>${fmt(n.total)}</b></div><div class="row"><span>Valid</span><b>${fmt(n.valid)}</b></div><div class="row"><span>Blank / null</span><b>${fmt(n.blank)} / ${fmt(n.nulls)}</b></div><div class="row"><span>Turnout (2023 same scope)</span><b>${n.turnout ? f1(n.turnout) : '–'}% (${f1(n.turnout23)}%)</b></div><div class="src">${SRC} · ${hhmm(n.updated)}</div></div>
    <div class="card"><h3 style="margin-top:0">Replay</h3><div id="replay" class="note">Snapshots are saved on every feed change. <button id="loadsnaps">Load snapshot list</button></div></div>`;
  $('#loadsnaps').onclick = loadSnaps;
}
async function getSnap(f) {
  if (!PAGES) return j('api/snapshot?f=' + encodeURIComponent(f));
  const r = await fetch(RAW + 'snapshots/' + encodeURIComponent(f));
  const ds = new Response(r.body.pipeThrough(new DecompressionStream('gzip')));
  return ds.json();
}
async function loadSnaps() {
  const l = (S && S.snapshots) || [];
  $('#replay').innerHTML = `${l.length} snapshots. <input id="snapr" type="range" min="0" max="${l.length - 1}" value="${l.length - 1}" style="width:100%"><div id="snapinfo"></div><button id="snapgo">Show this moment</button> <button id="snaplive">Back to live</button>`;
  const info = () => { $('#snapinfo').textContent = l[$('#snapr').value]?.replace('.json.gz', ''); };
  $('#snapr').oninput = info; info();
  $('#snapgo').onclick = async () => { window.__replay = true; S = await getSnap(l[$('#snapr').value]); S.lastChange = null; render(); $('#ago').textContent = 'REPLAY ' + hhmm(S.fetchedAt); };
  $('#snaplive').onclick = () => { window.__replay = false; refresh(); };
}

// ---------------- tight tab ----------------
function renderTight() {
  const l = (S.provinces || []).filter(p => p.dh && p.dh.gapPts != null).sort((a, b) => a.dh.gapPts - b.dh.gapPts);
  const tight = l.filter(p => p.dh.gapPts < 1);
  const nm = (p, c) => (p.parties.find(x => x.code === c) || {}).siglas || c;
  const row = p => `<div class="pitem ${p.dh.gapPts < 1 ? 'tight' : ''}" data-code="${p.code}"><div class="nm">${esc(p.name)} <small>${p.seats} seats · ${f1(p.counted)}% counted</small></div>
    <div class="rt"><b>${esc(nm(p, p.dh.last.party))}</b> holds · <b>${esc(nm(p, p.dh.next?.party))}</b> next<br><span class="mut">${fmt(p.dh.gapVotes)} votes · ${fg(p.dh.gapPts)} pt</span></div></div>`;
  const ch = (S.changes || []).slice().reverse();
  $('#tab-tight').innerHTML = `<h3>Last seat within 1 point (${tight.length})</h3>${tight.map(row).join('') || '<p class="note">None yet.</p>'}
    <details><summary class="note" style="min-height:44px;display:flex;align-items:center">All other provinces by closeness</summary>${l.filter(p => p.dh.gapPts >= 1).map(row).join('')}</details>
    <div class="src">D'Hondt on live official votes, 3% threshold · ${hhmm(S.fetchedAt)}</div>
    <h3>Seat change log</h3>${ch.length ? `<table><thead><tr><th>Province</th><th>From → To</th><th>Time</th></tr></thead><tbody>${ch.map(c => `<tr><td>${esc(c.prov)} <span class="mut">${f1(c.counted)}%</span></td><td>${esc(G[c.from]?.label || '–')} → <b>${esc(G[c.to]?.label || '–')}</b></td><td>${hhmm(c.t)}</td></tr>`).join('')}</tbody></table>` : '<p class="note">No seat has changed hands between refreshes yet.</p>'}
    <div class="src">Official seat allocations compared between consecutive 30 s polls.</div>`;
}

// ---------------- sources tab ----------------
function renderSources() {
  const n = S?.national; if (!n || !META) return;
  const key = ['PP', 'PSOE', 'VOX', 'FA', 'ERC', 'JUNTS', 'BILDU', 'PNV', 'UPNPP'];
  const off = Object.fromEntries(n.groups.map(g => [g.key, g.seats]));
  const srcs = [{ name: 'Interior (official)', status: 'ok', seats: off, counted: n.counted, updated: n.updated, official: true, url: 'https://resultados.29neleccionesgenerales.es' }, ...((MEDIA && MEDIA.sources) || [])];
  const cell = (s, k) => {
    if (s.status !== 'ok' || !s.seats) return '<td class="mut">–</td>';
    const v = s.seats[k]; if (v == null) return `<td class="mut">${k === 'UPNPP' && !s.official ? 'in PP' : 'n/a'}</td>`;
    // a source that does not report UPN-PP separately counts it inside PP: compare like with like
    const merged = !s.official && k === 'PP' && s.seats.UPNPP == null;
    const ref = merged ? (off.PP || 0) + (off.UPNPP || 0) : (off[k] || 0);
    const bad = !s.official && v !== ref;
    return `<td>${v}${merged ? '<sup class="mut">+UPN</sup>' : ''}${bad ? '<span class="badge">≠</span>' : ''}</td>`;
  };
  const status = s => s.status === 'ok' ? `<span class="badge ok">ok</span>` : s.status === 'pending' ? `<span class="badge gray">pending</span>` : `<span class="badge">unavailable</span>`;
  const countedBad = s => s.status === 'ok' && !s.official && s.counted != null && Math.abs(s.counted - n.counted) > 0.5;
  const hl = (HEAD && HEAD.items) || [];
  $('#tab-sources').innerHTML = `<h3>Seats by source</h3>
    <div class="card scroll"><table><thead><tr><th>Source</th>${key.map(k => `<th>${esc(G[k].label.replace('Frente Amplio', 'FA').replace('EH Bildu', 'Bildu'))}</th>`).join('')}<th>Counted</th><th>Updated</th></tr></thead><tbody>
    ${srcs.map(s => `<tr><td>${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a>` : esc(s.name)} ${status(s)}</td>${key.map(k => cell(s, k)).join('')}<td>${s.status === 'ok' && s.counted != null ? f1(s.counted) + '%' + (countedBad(s) ? '<span class="badge">≠</span>' : '') : '–'}</td><td>${s.status === 'ok' ? hhmm(s.updated || s.fetchedAt) : '–'}</td></tr>`).join('')}
    </tbody></table><div class="src">Red ≠ = differs from the official feed. Media polled every 60 s via the server proxy.</div></div>
    <div class="card"><h3 style="margin-top:0">What was tried per source</h3>${srcs.filter(s => !s.official).map(s => `<div class="hl"><b>${esc(s.name)}</b> ${status(s)}<small>${esc(s.note || '')}${s.tried ? '<br>' + s.tried.map(esc).join('<br>') : ''}</small></div>`).join('') || '<p class="note">Media pollers starting…</p>'}</div>
    <h3>Live headlines</h3><div class="card">${hl.length ? hl.slice(0, 40).map(h => `<div class="hl"><a href="${esc(h.link)}" target="_blank" rel="noopener">${esc(h.title)}</a><small>${esc(h.outlet)} · ${hhmm(h.time)}</small></div>`).join('') : '<p class="note">Loading headlines…</p>'}
    <div class="src">${HEAD?.feeds ? HEAD.feeds.map(f => `${esc(f.outlet)}: ${f.ok ? 'ok' : 'unavailable'}`).join(' · ') : ''}</div></div>
    <h3>Party mapping (tell me corrections)</h3><div class="card scroll"><table><thead><tr><th>Official list (2026)</th><th>Counted as</th><th>Bloc</th></tr></thead><tbody>
    ${(META.catalog26 || []).filter(c => c.group !== 'OTH').sort((a, b) => a.group.localeCompare(b.group)).map(c => `<tr><td>${esc(c.siglas)} <span class="mut">${esc(c.name)}</span></td><td>${esc(G[c.group].label)}</td><td>${{ R: 'PP+Vox+CC', L: 'Left+nat.', O: 'Other' }[G[c.group].bloc]}</td></tr>`).join('')}
    </tbody></table><div class="src">From the official candidacy catalogue (agrupación codes). Everything else = Others. 2023 comparison: Sumar→Frente Amplio, UPN→UPN-PP.</div></div>
    <div class="card"><h3 style="margin-top:0">Baseline</h3><div class="note">2023 results by province and 2026 seat allocation: gastiaso/porra-electoral datos/base_23J.csv (data only). D'Hondt check on it reproduces 2023: PP 137, PSOE 121, Vox 33, Sumar 31 ✔. 2026 allocation changes: Madrid 37→38, Cádiz 9→8.
    ${(() => { const bad = (S.provinces || []).filter(p => { const b = META.base.find(x => norm(x.district) === norm(p.name)); return b && p.seats && b.seats26 !== p.seats; }); return bad.length ? `<br><span class="badge">≠</span> Feed seats differ from baseline in: ${bad.map(p => esc(p.name)).join(', ')}` : '<br>Feed seat counts per province match the baseline ✔'; })()}</div></div>`;
}
const norm = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').split('/').sort()[0].replace(/[^a-z]/g, '');

// ---------------- tabs ----------------
document.querySelectorAll('#tabs button').forEach(b => b.onclick = () => {
  document.querySelectorAll('#tabs button').forEach(x => x.classList.toggle('on', x === b));
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.id === 'tab-' + b.dataset.tab));
  window.scrollTo(0, 0);
});
$('#refresh').onclick = () => { window.__replay = false; refresh(); };
boot();
