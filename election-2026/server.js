'use strict';
// Live results server: polls the Interior Ministry feed every 30 s, computes D'Hondt,
// keeps a change log and snapshots, proxies/caches raw feeds, serves the phone UI.
const http = require('http');
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
const { dhondt } = require('./lib/dhondt');
const P = require('./lib/parties');

const PORT = +process.env.PORT || 8787;
const OFFICIAL = 'https://resultados.29neleccionesgenerales.es';
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1';
const POLL_MS = 30000;
const DATA = path.join(__dirname, 'data');
const SNAP = path.join(DATA, 'snapshots');
fs.mkdirSync(SNAP, { recursive: true });

const log = (...a) => console.log(new Date().toISOString(), ...a);
const sleep = ms => new Promise(r => setTimeout(r, ms));

const WAF = require('./lib/waftoken');
async function getJSON(url, opts = {}) {
  if (url.startsWith(OFFICIAL)) {
    if (!WAF.get()) await WAF.refresh(OFFICIAL + '/').catch(e => log('waf token error', e.message));
    try { return await rawGet(url, { ...opts, official: true }); }
    catch (e) {
      if (!/HTTP 202|empty/.test(e.message)) throw e;
      log('official challenge hit, refreshing token');
      await WAF.refresh(OFFICIAL + '/', true).catch(x => log('waf token error', x.message));
      return rawGet(url, { ...opts, official: true });
    }
  }
  return rawGet(url, opts);
}
async function rawGet(url, opts = {}) {
  if (opts.official) { try { const v = await rawGet0(url, opts); first403 = 0; return v; } catch (e) { if (/HTTP 403/.test(e.message)) { first403 = first403 || Date.now(); if (Date.now() - first403 > 180000) { log('blocked: HTTP 403 for 3 min, exiting with code 3'); process.exit(3); } } throw e; } }
  return rawGet0(url, opts);
}
async function rawGet0(url, opts = {}) {
  const ctl = new AbortController();
  const to = setTimeout(() => ctl.abort(), opts.timeout || 20000);
  try {
    const h = { 'user-agent': opts.official ? WAF.ua() : UA, accept: 'application/json, text/plain, */*', 'accept-language': 'es-ES,es;q=0.9', referer: OFFICIAL + '/', ...(opts.headers || {}) };
    if (opts.official && WAF.get()) h.cookie = 'aws-waf-token=' + WAF.get();
    const r = await fetch(url, { headers: h, signal: ctl.signal });
    if (!r.ok || r.status === 202) throw new Error('HTTP ' + r.status);
    const t = await r.text();
    if (!t) throw new Error('empty body');
    return opts.text ? t : JSON.parse(t);
  } finally { clearTimeout(to); }
}

// ---------- 30 s cache used by the raw proxy ----------
const cache = new Map();
async function cached(key, ttl, fn) {
  const c = cache.get(key);
  if (c && Date.now() - c.t < ttl) return c.v;
  if (c && c.p) return c.p;
  const p = fn().then(v => { cache.set(key, { t: Date.now(), v }); return v; }).catch(e => { cache.delete(key); throw e; });
  cache.set(key, { ...(c || {}), p, t: c ? c.t : 0 });
  return p;
}

// ---------- static reference data ----------
const BASE = (() => {
  const [h, ...rows] = fs.readFileSync(path.join(__dirname, 'base/base_23J.csv'), 'utf8').trim().split('\n').map(l => l.split(','));
  return rows.map(r => Object.fromEntries(h.map((k, i) => [k, r[i]])));
})();
let CAT = null; // party catalogue
let SCOPES = null; // [{code,name,ccaa,scopeId}]

async function loadReference() {
  const refFile = path.join(DATA, 'reference.json');
  let partidos, nat;
  try {
    [partidos, nat] = await Promise.all([
      getJSON(OFFICIAL + '/backend-difu/nomenclator/getPartidosColorAgrup'),
      getJSON(OFFICIAL + '/backend-difu/scope/data/getScopeData/00000000000000000000000b/1/2/0/1/30'),
    ]);
    fs.writeFileSync(refFile, JSON.stringify({ partidos, nat }));
  } catch (e) {
    if (!fs.existsSync(refFile)) throw e;
    log('reference from disk cache:', e.message);
    ({ partidos, nat } = JSON.parse(fs.readFileSync(refFile, 'utf8')));
  }
  CAT = P.makeCatalog(partidos);
  SCOPES = nat.mapa.map(m => ({ code: m.codigo, name: m.nombre, ccaa: (m.padres || [])[0]?.nombre || '', scopeId: m.id.scopeId }));
  fs.writeFileSync(path.join(__dirname, 'public', 'meta.json'), JSON.stringify(metaObj()));
  log('reference loaded', Object.keys(CAT.c26).length, 'parties', SCOPES.length, 'provinces');
}

function metaObj() { return { groups: P.GROUPS, agr26: P.AGR26, agr23: P.AGR23, forecast: P.FORECAST, seats23: P.SEATS23, catalog26: CAT && Object.values(CAT.c26), base: BASE.map(b => ({ district: b.district, seats26: +b.escanos, seats23: +b.escanos_2023 })) }; }

// ---------- normalisation ----------
const pv = x => (x && typeof x === 'object' && 'pro' in x) ? x.pro : x; // provisional value
const dv = x => (x && typeof x === 'object' && 'def' in x) ? x.def : x; // definitive value (2023 final results)

function normParties(list, cat, v = pv) {
  return (list || []).filter(p => p.codigo && p.codigo !== '00' && p.codigo !== '9998').map(p => {
    const c = cat[p.codigo] || { siglas: p.codigo, name: p.codigo, group: 'OTH', color: '#999' };
    return { code: p.codigo, siglas: c.siglas, name: c.name, group: c.group, votes: v(p.votos) || 0, pct: v(p.porcentaje) || 0, seats: v(p.cargos) || 0 };
  });
}

function normScope(raw, meta) {
  const s = raw.scope || raw;
  const e = s.escrutinio || {};
  const ant = (s.escrutinioAnt || []).find(a => a.convocatoria === '07-23') || {};
  const parties = normParties(e.partidos, CAT.c26).sort((a, b) => b.votes - a.votes);
  const parties23 = normParties(ant.partidos, CAT.c23, dv);
  const valid = pv(e.votosValidos) || 0;
  const seats = e.cargos || null;
  const out = {
    code: s.codigo, name: meta ? meta.name : s.nombre, ccaa: meta ? meta.ccaa : '',
    seats, updated: e.envio ? (pv(e.fecha) || null) : null, envio: e.envio ?? null,
    counted: pv(e.porcCensoNocheEscrutado) || pv(e.porcMesasEscrutadas) || 0, mesasCounted: pv(e.porcMesasEscrutadas) || 0,
    turnout: pv(e.participacion) || 0, turnout23: pv(ant.participacion) ?? null,
    valid, blank: pv(e.votosBlancos) || 0, nulls: pv(e.votosNulos) || 0, total: pv(e.votosTotales) || 0,
    parties, parties23: parties23.map(p => ({ group: p.group, siglas: p.siglas, votes: p.votes, pct: p.pct, seats: p.seats })),
    valid23: dv(ant.votosValidos) || null,
    officialLast: e.partidoUltimoEscano ? e.partidoUltimoEscano.codigo : null,
    officialNext: e.partidoCercano ? { code: e.partidoCercano.codigo, missing: e.partidoCercano.votosFaltantes ?? null } : null,
  };
  if (seats && valid > 0) {
    const votes = Object.fromEntries(parties.map(p => [p.code, p.votes]));
    const d = dhondt(votes, seats, valid, 3);
    out.dh = { seats: d.seats, last: d.last, next: d.next, gapVotes: d.gapVotes, gapPts: d.gapPts };
    out.tight = d.gapPts != null && d.gapPts < 1;
    out.dhMismatch = parties.some(p => p.seats !== (d.seats[p.code] || 0)) && parties.some(p => p.seats > 0);
  }
  return out;
}

const groupSum = (parties, field) => {
  const o = {};
  for (const p of parties) o[p.group] = (o[p.group] || 0) + (p[field] || 0);
  return o;
};

// ---------- polling ----------
let STATE = { status: 'starting', provinces: [], national: null, fetchedAt: null, errors: [] };
const CHANGES_FILE = path.join(DATA, 'changes.json');
const LIVE_CHANGES = path.join(process.env.LIVE_DIR || '/home/user/design-live', 'changes.json');
if (!fs.existsSync(CHANGES_FILE) && fs.existsSync(LIVE_CHANGES)) fs.copyFileSync(LIVE_CHANGES, CHANGES_FILE); // resume change log after restart
let CHANGES = fs.existsSync(CHANGES_FILE) ? JSON.parse(fs.readFileSync(CHANGES_FILE, 'utf8')) : [];
let lastHash = null;
let lastOk = Date.now(); let first403 = 0;
// watchdog: if nothing succeeded for 2 min, exit so the supervisor loop restarts us clean
setInterval(() => { if (Date.now() - lastOk > 120000) { log('watchdog: no successful poll for 2 min, exiting' + (first403 ? ' (HTTP 403: blocked)' : '')); process.exit(first403 ? 3 : 1); } }, 15000).unref();

async function pool(items, n, fn) {
  const out = new Array(items.length); let i = 0;
  await Promise.all(Array.from({ length: n }, async () => { while (i < items.length) { const k = i++; out[k] = await fn(items[k], k); } }));
  return out;
}

// Rate-aware polling: the official WAF blocks IPs making too many requests, so per 30 s cycle we make
// 2 summary requests (national + all-province map summary) + DETAIL_PER_CYCLE province details (~10 total).
const DETAIL = {}; // code -> { prov, at, sig }
const DETAIL_PER_CYCLE = 7;
(function seedDetail() { // resume from last published bundle so a restart does not burst 52 requests
  try {
    const b = JSON.parse(fs.readFileSync(path.join(process.env.LIVE_DIR || '/home/user/design-live', 'live.json'), 'utf8'));
    for (const p of b.provinces || []) if (p.parties && p.parties.length && !p.partial) DETAIL[p.code] = { prov: p, at: new Date(p.detailAt || b.fetchedAt).getTime(), sig: p.sig || '' };
    log('seeded detail for', Object.keys(DETAIL).length, 'provinces');
  } catch (e) {}
})();
const sigOf = m => m && m.escrutinio ? JSON.stringify([pv(m.escrutinio.votosTotales), pv(m.escrutinio.porcCensoNocheEscrutado)]) : '';

async function pollOfficial() {
  const t0 = Date.now(); const errors = [];
  if (!CAT) await loadReference();
  const base = OFFICIAL + '/backend-difu/scope/data/';
  const [natRaw, circ] = await Promise.all([
    getJSON(base + 'getScopeData/00000000000000000000000b/1/2/1/0'),
    getJSON(base + 'getScopeDataCircunsTopPartidosGanadores/00000000000000000000000b/1/2/1/1'),
  ]);
  const sum = {}; for (const m of circ.mapa || []) sum[m.codigo] = m;
  const now = Date.now();
  const cand = SCOPES.map(sc => {
    const d = DETAIL[sc.code], sig = sigOf(sum[sc.code]);
    if (!d) return [sc, 1e13, sig];
    if (d.sig === sig && now - d.at < 10 * 60000) return [sc, -1, sig];
    return [sc, (now - d.at) + (d.prov.tight ? 120000 : 0), sig];
  }).filter(x => x[1] >= 0).sort((a, b) => b[1] - a[1]).slice(0, DETAIL_PER_CYCLE);
  for (const [sc, , sig] of cand) {
    try {
      const raw = await getJSON(base + 'getScopeData/' + sc.scopeId + '/1/2/1/0');
      const pr = normScope(raw, sc); pr.detailAt = new Date().toISOString(); pr.sig = sig;
      DETAIL[sc.code] = { prov: pr, at: Date.now(), sig };
    } catch (e) { errors.push(sc.name + ': ' + e.message); }
  }
  const provs = SCOPES.map(sc => {
    const m = sum[sc.code]; const e = (m && m.escrutinio) || {};
    const fresh = { counted: pv(e.porcCensoNocheEscrutado) || 0, turnout: pv(e.participacion) || 0, summarySig: sigOf(m) };
    const d = DETAIL[sc.code];
    if (d) return { ...d.prov, ...fresh, detailBehind: d.sig !== fresh.summarySig };
    // no full detail yet: top-3 parties from the map summary
    const parties = normParties(e.partidos, CAT.c26).sort((a, b) => b.votes - a.votes);
    return { code: sc.code, name: sc.name, ccaa: sc.ccaa, seats: e.cargos || null, partial: true, parties, parties23: [], ...fresh, updated: null };
  });
  const nat = normScope(natRaw);
  const natSeats = groupSum(nat.parties, 'seats');
  const provSeats = {}; const dhByGroup = {};
  for (const p of provs) {
    for (const x of p.parties || []) provSeats[x.group] = (provSeats[x.group] || 0) + x.seats;
    if (p.dh) for (const x of p.parties) dhByGroup[x.group] = (dhByGroup[x.group] || 0) + (p.dh.seats[x.code] || 0);
  }
  const natTotal = Object.values(natSeats).reduce((a, b) => a + b, 0);
  const seatsByGroup = natTotal ? natSeats : provSeats; // official national seat totals
  const votesByGroup = groupSum(nat.parties, 'votes');
  const votes23ByGroup = groupSum(nat.parties23, 'votes');
  nat.groups = P.GROUPS.map(([k]) => ({
    key: k, seats: seatsByGroup[k] || 0, seatsDh: dhByGroup[k] || 0, seats23: P.SEATS23[k] || 0,
    votes: votesByGroup[k] || 0, pct: nat.valid ? (votesByGroup[k] || 0) / nat.valid * 100 : 0,
    pct23: nat.valid23 ? (votes23ByGroup[k] || 0) / nat.valid23 * 100 : 0, forecast: P.FORECAST[k] || 0,
  })).filter(g => g.seats || g.votes || g.seats23 || g.forecast);
  nat.seatSource = natTotal ? 'national scope' : 'sum of provinces';
  delete nat.parties23;
  lastOk = Date.now();
  const prev = STATE;
  STATE = { status: 'ok', fetchedAt: new Date().toISOString(), tookMs: Date.now() - t0, national: nat, provinces: provs, errors, detailFetched: cand.map(c => c[0].code), requestsThisCycle: 2 + cand.length };
  detectChanges(prev, STATE);
  saveSnapshot(STATE);
  log('poll ok', nat.counted + '% counted', 'details', cand.length, errors.length, 'errors', STATE.tookMs + 'ms');
}

function detectChanges(prev, cur) {
  if (!prev.provinces || !prev.provinces.length) return;
  for (const p of cur.provinces) {
    const q = prev.provinces.find(x => x.code === p.code);
    if (!q || !q.parties || !p.parties || q.partial || p.partial) continue;
    const a = groupSum(q.parties, 'seats'), b = groupSum(p.parties, 'seats');
    const ta = Object.values(a).reduce((s, v) => s + v, 0), tb = Object.values(b).reduce((s, v) => s + v, 0);
    if (!ta || !tb) continue; // first allocation is not a change of hands
    const losers = [], gainers = [];
    for (const g of new Set([...Object.keys(a), ...Object.keys(b)])) {
      const d = (b[g] || 0) - (a[g] || 0);
      for (let i = 0; i < -d; i++) losers.push(g);
      for (let i = 0; i < d; i++) gainers.push(g);
    }
    const n = Math.max(losers.length, gainers.length);
    for (let i = 0; i < n; i++) {
      CHANGES.push({ t: cur.fetchedAt, code: p.code, prov: p.name, from: losers[i] || null, to: gainers[i] || null, counted: p.counted, source: 'official', feedTime: p.updated });
    }
  }
  fs.writeFileSync(CHANGES_FILE, JSON.stringify(CHANGES));
}

function saveSnapshot(st) {
  const key = JSON.stringify(st.provinces.map(p => [p.code, p.envio, p.updated, p.counted])) + st.national.updated;
  if (key === lastHash) return;
  lastHash = key;
  const name = st.fetchedAt.replace(/[:.]/g, '-') + '.json.gz';
  fs.writeFile(path.join(SNAP, name), zlib.gzipSync(JSON.stringify(st)), () => {});
}

// ---------- media + headlines (pluggable) ----------
let MEDIA = { sources: [], fetchedAt: null };
let HEADLINES = { items: [], feeds: [], fetchedAt: null };
let media = null; try { media = require('./lib/media'); } catch (e) { log('media module missing', e.message); }
async function pollMedia() {
  if (!media) return;
  try { MEDIA = await media.pollSources(getJSON); } catch (e) { log('media err', e.message); }
}
async function pollHeadlines() {
  if (!media) return;
  try { HEADLINES = await media.pollHeadlines(getJSON); } catch (e) { log('headlines err', e.message); }
}

async function loop(fn, ms, name) {
  for (;;) {
    const t = Date.now();
    try { await fn(); } catch (e) { log(name, 'error', e.message); STATE.errors = [String(e.message)]; }
    await sleep(Math.max(1000, ms - (Date.now() - t)));
  }
}

// ---------- municipalities (best effort) ----------
const MUNI = {};
let muniIdx = 0;
async function pollMuni() {
  if (!SCOPES) return;
  const base = OFFICIAL + '/backend-difu/scope/data/getScopeDataTopPartidosGanadores/';
  const dir = path.join(LIVE_DIR, 'muni'); try { fs.mkdirSync(dir, { recursive: true }); } catch (e) {}
  const sc = SCOPES[muniIdx++ % SCOPES.length];
  try {
    const d = await getJSON(base + sc.scopeId + '/1/2/1/1/90', { timeout: 30000 });
    const rows = (d.mapa || []).map(m => {
      const e = m.escrutinio || {};
      const ps = normParties(e.partidos, CAT.c26).filter(x => x.votes > 0).sort((a, b) => b.votes - a.votes);
      return { name: m.nombre, code: m.codigo, counted: pv(e.porcCensoNocheEscrutado) || 0, turnout: pv(e.participacion) || 0, first: ps[0]?.siglas || null, firstPct: ps[0]?.pct ?? null, second: ps[1]?.siglas || null, secondPct: ps[1]?.pct ?? null };
    }).sort((a, b) => a.name.localeCompare(b.name, 'es'));
    MUNI[sc.code] = { available: rows.length > 0, rows, fetchedAt: new Date().toISOString(), source: 'Ministerio del Interior', note: rows.length ? '' : 'No municipality rows in feed' };
  } catch (e) { log('muni error', sc.name, e.message); }
}
async function muni(code) {
  return MUNI[code] || { available: false, note: 'Municipality data loading…' };
}

// ---------- publisher: push live bundle to the live-data branch (read by GitHub Pages app) ----------
const { execFile } = require('child_process');
const LIVE_DIR = process.env.LIVE_DIR || '/home/user/design-live';
let pushing = false, lastPush = Date.now(), lastSnapCount = 0;
setInterval(() => { if (process.env.PUBLISH !== '0' && fs.existsSync(path.join(LIVE_DIR, '.git')) && Date.now() - lastPush > 180000) { log('watchdog: no publish for 3 min, exiting'); process.exit(1); } }, 15000).unref();
function bundle() {
  return { ...STATE, changes: CHANGES, lastChange: CHANGES[CHANGES.length - 1] || null, media: MEDIA, headlines: HEADLINES, snapshots: fs.readdirSync(SNAP).sort(), serverTime: new Date().toISOString() };
}
const git = (args) => new Promise((ok, ko) => execFile('git', args, { cwd: LIVE_DIR, timeout: 60000 }, (e, so, se) => e ? ko(new Error(se || e.message)) : ok(so)));
const INSTANCE = process.env.INSTANCE || 'sandbox';
async function publish() {
  if (process.env.PUBLISH === '0' || pushing || !fs.existsSync(path.join(LIVE_DIR, '.git'))) return;
  pushing = true;
  try {
    // hot standby: if another instance published in the last 75 s, stay quiet
    await git(['fetch', '-q', 'origin', 'live-data']);
    let remote = {};
    try { remote = JSON.parse(await git(['show', 'FETCH_HEAD:stamp.json'])); } catch (e) {}
    if (remote.instance && remote.instance !== INSTANCE && Date.now() - new Date(remote.fetchedAt).getTime() < 75000) {
      lastPush = Date.now(); // standby is healthy behaviour, not a stall
      if (!publish.standbyLogged) { log('standby: ' + remote.instance + ' is publishing'); publish.standbyLogged = true; }
      return;
    }
    publish.standbyLogged = false;
    await git(['reset', '-q', '--hard', 'FETCH_HEAD']);
    fs.writeFileSync(path.join(LIVE_DIR, 'live.json'), JSON.stringify(bundle()));
    fs.writeFileSync(path.join(LIVE_DIR, 'stamp.json'), JSON.stringify({ fetchedAt: STATE.fetchedAt, instance: INSTANCE }));
    fs.mkdirSync(path.join(LIVE_DIR, 'snapshots'), { recursive: true });
    for (const f of fs.readdirSync(SNAP)) { const d = path.join(LIVE_DIR, 'snapshots', f); if (!fs.existsSync(d)) fs.copyFileSync(path.join(SNAP, f), d); }
    fs.mkdirSync(path.join(LIVE_DIR, 'muni'), { recursive: true });
    for (const [code, m] of Object.entries(MUNI)) fs.writeFileSync(path.join(LIVE_DIR, 'muni', code + '.json'), JSON.stringify(m));
    fs.writeFileSync(path.join(LIVE_DIR, 'changes.json'), JSON.stringify(CHANGES));
    await git(['add', '-A']);
    await git(['-c', 'user.name=election-bot', '-c', 'user.email=bot@localhost', 'commit', '-q', '-m', 'live ' + STATE.fetchedAt + ' ' + INSTANCE]);
    await git(['push', '-q', 'origin', 'HEAD:live-data']);
    lastPush = Date.now();
  } catch (e) { log('publish error', String(e.message).slice(0, 300)); }
  finally { pushing = false; }
}

// ---------- HTTP ----------
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
function send(req, res, code, body, type = 'application/json', extra = {}) {
  let buf = Buffer.isBuffer(body) ? body : Buffer.from(typeof body === 'string' ? body : JSON.stringify(body));
  const h = { 'content-type': type, 'access-control-allow-origin': '*', ...extra };
  if (/gzip/.test(req.headers['accept-encoding'] || '') && buf.length > 1024) { buf = zlib.gzipSync(buf); h['content-encoding'] = 'gzip'; }
  res.writeHead(code, h); res.end(buf);
}

const server = http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x');
  try {
    if (u.pathname === '/stamp.json') return send(req, res, 200, { fetchedAt: STATE.fetchedAt }, 'application/json', { 'cache-control': 'no-store' });
    if (u.pathname === '/live.json') return send(req, res, 200, bundle(), 'application/json', { 'cache-control': 'no-store' });
    if (u.pathname === '/api/state') return send(req, res, 200, { ...STATE, changes: CHANGES.slice(-50), lastChange: CHANGES[CHANGES.length - 1] || null, serverTime: new Date().toISOString() }, 'application/json', { 'cache-control': 'no-store' });
    if (u.pathname === '/api/meta') return send(req, res, 200, metaObj());
    if (u.pathname === '/api/muni') return send(req, res, 200, await muni(u.searchParams.get('code')));
    if (u.pathname === '/api/changes') return send(req, res, 200, CHANGES);
    if (u.pathname === '/api/media') return send(req, res, 200, MEDIA, 'application/json', { 'cache-control': 'no-store' });
    if (u.pathname === '/api/headlines') return send(req, res, 200, HEADLINES, 'application/json', { 'cache-control': 'no-store' });
    if (u.pathname === '/api/snapshots') return send(req, res, 200, fs.readdirSync(SNAP).sort());
    if (u.pathname === '/api/snapshot') {
      const f = path.basename(u.searchParams.get('f') || '');
      const fp = path.join(SNAP, f);
      if (!f || !fs.existsSync(fp)) return send(req, res, 404, { error: 'not found' });
      return send(req, res, 200, zlib.gunzipSync(fs.readFileSync(fp)));
    }
    if (u.pathname.startsWith('/api/official/')) { // raw proxy, 30 s cache, whitelisted
      const p = u.pathname.slice('/api/official'.length);
      if (!/^\/(backend-difu\/(scope\/data|nomenclator|web)\/[A-Za-z0-9/]+|shared-assets\/current\.json)$/.test(p)) return send(req, res, 400, { error: 'path not allowed' });
      const v = await cached('raw' + p, 30000, () => getJSON(OFFICIAL + p, { text: true }));
      return send(req, res, 200, v, 'application/json', { 'cache-control': 'public, max-age=30' });
    }
    let f = u.pathname === '/' ? '/index.html' : u.pathname;
    f = path.join(__dirname, 'public', path.normalize(f).replace(/^(\.\.[/\\])+/, ''));
    if (!f.startsWith(path.join(__dirname, 'public')) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) return send(req, res, 404, 'not found', 'text/plain');
    const ext = path.extname(f);
    return send(req, res, 200, fs.readFileSync(f), MIME[ext] || 'application/octet-stream', { 'cache-control': ext === '.html' ? 'no-cache' : 'public, max-age=300' });
  } catch (e) { send(req, res, 502, { error: e.message }); }
});

server.listen(PORT, () => log('listening on', PORT));
loop(async () => { await pollOfficial(); publish(); }, POLL_MS, 'official');
setTimeout(() => loop(pollMuni, 30000, 'muni'), 15000);
setTimeout(() => loop(pollMedia, 60000, 'media'), 5000);
setTimeout(() => loop(pollHeadlines, 90000, 'headlines'), 8000);
