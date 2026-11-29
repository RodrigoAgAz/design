'use strict';
// Media cross-check sources + election headlines.
// Plain HTTP only (getJSON from server.js). Every source is isolated: one failure never breaks the others.
// HARD RULE: numbers come only from the fetched feeds. Nothing is estimated, hardcoded or carried over.
const P = require('./parties');

const SOURCE_TIMEOUT = 15000;
const GROUP_KEYS = P.GROUPS.map(g => g[0]);
const KEY_GROUPS = ['PP', 'PSOE', 'VOX', 'FA', 'ERC', 'JUNTS', 'BILDU', 'PNV', 'UPNPP'];

const errMsg = e => (e && e.name === 'AbortError') ? 'timeout' : String((e && e.message) || e).slice(0, 160);
const num = v => (v == null || v === '' || isNaN(+v)) ? null : +v;
const iso = d => { const t = d instanceof Date ? d : new Date(d); return isNaN(t) ? null : t.toISOString(); };
const withTimeout = (p, ms, label) => Promise.race([p, new Promise((_, rej) => setTimeout(() => rej(new Error(label + ': timeout ' + ms + 'ms')), ms))]);

// official agrupación code (2026) -> group (several feeds reuse the Interior codes)
const byAgr = code => P.AGR26[String(parseInt(code, 10))] || 'OTH';

// party label -> group (for feeds keyed by acronym / name)
const LABELS = [
  [/^UPN[\s-]*PP$/i, 'UPNPP'],
  [/^(PP|PARTIDO POPULAR)$/i, 'PP'],
  [/PSOE|^PSC|PSdeG|PARTIDO SOCIALISTA/i, 'PSOE'],
  [/^VOX$/i, 'VOX'],
  [/^(FA|F\.\s*AMPLIO|FRENTE AMPLIO)$/i, 'FA'],
  [/^(ERC|ESQUERRA)/i, 'ERC'],
  [/^(JUNTS|JXCAT)/i, 'JUNTS'],
  [/BILDU/i, 'BILDU'],
  [/PNV/i, 'PNV'],
  [/^(BNG|BLOQUE NACIONALISTA)/i, 'BNG'],
  [/^(CC|CCA|CCA-1ºCAN|COALICI[OÓ]N CANARIA)$/i, 'CC'],
  [/^(AA|ADELANTE|ADEL\. AND\.|ADELANTE ANDALUC[IÍ]A)/i, 'ADELANTE'],
  [/^COMP/i, 'COMPROMIS'],
  [/^(UPC|UNIDAD DEL PUEBLO CANARIO)$/i, 'UPC'],
  [/^PODEMOS$/i, 'PODEMOS'],
  [/^(GBAI|GEROA)/i, 'GBAI'],
  [/^(SALF|SE ACAB[OÓ] LA FIESTA)$/i, 'SALF'],
];
const byLabel = s => { s = String(s || '').trim(); for (const [re, g] of LABELS) if (re.test(s)) return g; return 'OTH'; };

// seats object: every group the feed reports, plus null for key groups the feed cannot express
function seatObj(pairs) {
  const o = {};
  for (const [g, n] of pairs) o[g] = (o[g] || 0) + (n || 0);
  for (const k of KEY_GROUPS) if (!(k in o)) o[k] = null;
  return o;
}
const sumSeats = s => Object.values(s || {}).reduce((a, v) => a + (v || 0), 0);

// Madrid local "dd/mm/yyyy HH:MM" -> ISO (Madrid is UTC+1 in November)
function madridDMY(s) {
  const m = /^(\d{2})\/(\d{2})\/(\d{4})\s+(\d{2}):(\d{2})/.exec(String(s || ''));
  return m ? iso(`${m[3]}-${m[2]}-${m[1]}T${m[4]}:${m[5]}:00+01:00`) : null;
}

// ---------------------------------------------------------------- sources
// Each source: async fn(getJSON, tried) -> partial result {status, seats, counted, updated, note, ...}
const SOURCES = [
  {
    name: 'RTVE', url: 'https://resultados-elecciones.rtve.es/generales/2026/congreso/',
    async fetch(get, tried) {
      const u = 'https://resultados-elecciones.rtve.es/datos/congreso/2026/11/resultados/2026-resultados.json';
      const j = await step(tried, u, () => get(u, { timeout: SOURCE_TIMEOUT, headers: { referer: 'https://resultados-elecciones.rtve.es/generales/2026/congreso/' } }));
      const r = j && j.resultados;
      if (!r || !Array.isArray(r.partidos)) throw new Error('unexpected schema (no resultados.partidos)');
      const seats = seatObj(r.partidos.map(p => [byAgr(p.cod_candidatura), num(p.escanos)]));
      let counted = num(r.escrutado);
      return {
        seats, counted, updated: iso(r.lastModifiedTime), turnout: num(r.participacion),
        note: `RTVE own JSON (resultados.partidos[].escanos by cod_candidatura = Interior agrupación code). escanos_total=${r.escanos_total}. "escrutado" assumed to be % (still 0 pre-count; scale unverified).`,
      };
    },
  },
  {
    name: 'El País', url: 'https://elpais.com/espana/elecciones/generales/',
    async fetch(get, tried) {
      const E = '3f76725621f83cd4a08cd6a60bf755d2', T = 'dcb1e6685c6631a2a1a93bd3eab9fc39';
      const u = `https://api.scores.be.as.com/v2/services/elections/election/${E}/territory/${T}/politicalPartyEvolution?bu=el-pais&edition=es`;
      const j = await step(tried, u, () => get(u, { timeout: SOURCE_TIMEOUT, headers: { referer: 'https://elpais.com/', origin: 'https://elpais.com' } }));
      const d = j && j.data;
      if (!d || !Array.isArray(d.evolutions)) throw new Error('unexpected schema (no data.evolutions)');
      const pairs = [];
      for (const ev of d.evolutions) {
        const e26 = (ev.elections || []).find(e => e.id === E || e.name === '2026');
        if (!e26 || !e26.result) continue; // 2023-only candidacies (Sumar, CUP…) have no 2026 entry
        pairs.push([byLabel(ev.candidacy && ev.candidacy.acronym), num(e26.result.totalDeputies)]);
      }
      const t = d.territory || {};
      return {
        seats: seatObj(pairs), counted: num(t.percentageCountedCensus), turnout: num(t.totalPercentageVoters),
        updated: t.lastUpdate ? iso(t.lastUpdate * 1000) : null,
        note: `Prisa elections API (api.scores.be.as.com, also used by AS/SER). Mapped by candidacy acronym. counted = percentageCountedCensus (% of census, not % of polling stations). Feed state: ${t.state || '?'}.`,
      };
    },
  },
  {
    name: 'El Mundo', url: 'https://www.elmundo.es/elecciones/elecciones-generales/resultados/index.html',
    async fetch(get, tried) {
      const u = 'https://elecciones.unidadeditorial.es/elecciones-generales/resultados/congreso/2026/99.json';
      const j = await step(tried, u, () => get(u, { timeout: SOURCE_TIMEOUT, headers: { referer: 'https://www.elmundo.es/' } }));
      if (!j || !Array.isArray(j.partidos)) throw new Error('unexpected schema (no partidos)');
      if (+j.year !== 2026) throw new Error('feed year is ' + j.year + ', not 2026');
      const pairs = j.partidos.map(p => [byAgr(p.id), num(p.diputados)]);
      // El Mundo folds UPN-PP (0067) into PP (0007). Split it back out using their own Navarra (31) row.
      const nav = j.circunscripciones && j.circunscripciones['31'];
      let navNote = 'UPN-PP not separable (no Navarra row) — PP includes UPN-PP.';
      const seats = seatObj(pairs);
      if (nav && Array.isArray(nav.partidos)) {
        const np = nav.partidos.find(p => p.id === '0007');
        const n = np ? num(np.diputados) || 0 : 0;
        seats.UPNPP = n; seats.PP = (seats.PP || 0) - n;
        navNote = 'UPN-PP split out of PP using El Mundo\'s own Navarra (circ. 31) PP row.';
      }
      return {
        seats, counted: num(j.porcentaje_censo_escrutado), turnout: num(j.porcentaje_total_votantes), updated: madridDMY(j.last_update),
        note: `Unidad Editorial JSON (partidos[].diputados; ids = Interior agrupación codes). ${navNote} counted = porcentaje_censo_escrutado (% census). last_update is Madrid local time.`,
      };
    },
  },
  {
    name: 'elDiario.es', url: 'https://elecciones.eldiario.es/generales/congreso/29-noviembre-2026',
    async fetch(get, tried) {
      const H = { referer: 'https://elecciones.eldiario.es/', origin: 'https://elecciones.eldiario.es' };
      const u = 'https://elecciones-api.eldiario.es/data/2611/congreso.json?key=9999';
      const um = 'https://elecciones-api.eldiario.es/data/2611/congreso_partidos.json';
      const [j, map] = await Promise.all([
        step(tried, u, () => get(u, { timeout: SOURCE_TIMEOUT, headers: H })),
        step(tried, um, () => get(um, { timeout: SOURCE_TIMEOUT, headers: H })),
      ]);
      if (!j || !j.i || !j.v) throw new Error('unexpected schema (no i/v)');
      // v is keyed by group code (= Interior agrupación code, zero-padded); map file confirms the grouping
      const pairs = Object.entries(j.v).map(([code, x]) => [byAgr((map && map[code] && map[code].group) || code), num(x.s)]);
      const esc = num(j.i.escrutado);
      return {
        seats: seatObj(pairs), counted: esc == null ? null : esc / 100, updated: null,
        note: `elDiario.es API (key 9999 = Spain; v[group].s = seats). "escrutado" is in hundredths of % (2023 file shows 10000 = 100%). Feed has no timestamp. Census ${j.i.censo}, seats ${j.i.seats}.`,
      };
    },
  },
  {
    name: 'La Vanguardia', url: 'https://www.lavanguardia.com/elecciones/generales-2026',
    async fetch(get, tried) {
      const u = 'https://www.lavanguardia.com/elecciones/generales-2026';
      tried.push('Playwright sniff of ' + u + ': no JSON/XHR results feed — the page is server-rendered HTML tables; parsing the HTML table instead');
      const h = await step(tried, u, () => get(u, { text: true, timeout: SOURCE_TIMEOUT, headers: { accept: 'text/html', referer: 'https://www.lavanguardia.com/' } }));
      const tables = String(h).match(/<table[\s\S]*?<\/table>/g) || [];
      const tbl = tables.find(t => /Partidos/.test(t) && /Esca/.test(t) && /2026/.test(t));
      if (!tbl) throw new Error('results table (2026|2023 · Partidos · Escaños) not found in HTML');
      const cells = tr => (tr.match(/<t[dh][^>]*>[\s\S]*?<\/t[dh]>/g) || []).map(c => c.replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').trim());
      const rows = (tbl.match(/<tr[\s\S]*?<\/tr>/g) || []).map(cells).filter(r => r.length >= 8);
      // columns: [_, party, seats26, votes26, pct26, seats23, votes23, pct23]
      const has26 = rows.some(r => /^\d+$/.test(r[2]));
      const sumT = tables.find(t => /Resumen escrutinio Congreso/.test(t)) || '';
      const sumYear = (/Resumen escrutinio Congreso\s*\((\d{4})\)/.exec(sumT.replace(/<[^>]+>/g, ' ')) || [])[1];
      const esc = /Escrutado[\s\S]*?([\d.,]+)\s*%/.exec(sumT.replace(/<[^>]+>/g, ' '));
      const upd = /Actualizado a\s*(?:<[^>]+>\s*)*(\d{2}\/\d{2}\/\d{4}\s+\d{2}:\d{2})/.exec(h);
      if (!has26) {
        return { status: 'pending', seats: null, counted: null, updated: upd ? madridDMY(upd[1]) : null,
          note: `HTML table found (${rows.length} party rows) but the 2026 columns are still "-" (summary box shows ${sumYear || '?'} data). Will parse once filled.` };
      }
      const pairs = rows.filter(r => /^\d+$/.test(r[2])).map(r => [byLabel(r[1]), +r[2]]);
      return {
        seats: seatObj(pairs), counted: sumYear === '2026' && esc ? +esc[1].replace(/\./g, '').replace(',', '.') : null,
        updated: upd ? madridDMY(upd[1]) : null,
        note: 'Parsed from server-rendered HTML table (no JSON feed exists); party labels mapped by name. Counted only if the summary box is labelled 2026. "Actualizado" is the article timestamp, not necessarily the data timestamp.',
      };
    },
  },
  {
    name: 'El Confidencial', url: 'https://www.elconfidencial.com/espana/2026-11-28/elecciones-generales-29-noviembre-directo_4470989/',
    async fetch(get, tried) {
      tried.push('Playwright sniff of https://www.elconfidencial.com/elecciones-generales/ : only analytics XHR, no results feed');
      tried.push('Playwright sniff of live blog …/elecciones-generales-29-noviembre-directo_4470989/ : no results JSON/XHR (only ad/consent calls); page links to the official Interior site');
      tried.push('https://www.elconfidencial.com/elecciones-generales/resultados/ : hCaptcha bot wall');
      // Re-check the live blog each poll in case a results widget gets embedded later tonight
      const u = 'https://www.elconfidencial.com/espana/2026-11-28/elecciones-generales-29-noviembre-directo_4470989/';
      const h = await step(tried, u, () => get(u, { text: true, timeout: SOURCE_TIMEOUT, headers: { accept: 'text/html' } }));
      const cand = [...new Set((String(h).match(/https?:\/\/[^"'\s<>]+?\.json[^"'\s<>]*/g) || []).filter(x => /elecci|result|escrut|generales/i.test(x)))];
      tried.push(cand.length ? 'candidate JSON URLs in live blog HTML (not yet parsed): ' + cand.slice(0, 3).join(' ') : 'no results JSON URL referenced in live-blog HTML');
      return { status: 'unavailable', seats: null, counted: null, updated: null, note: 'No machine-readable results feed found for El Confidencial.' };
    },
  },
  {
    name: 'ElectoralLab', url: 'https://electorallab.com/resultados-29n.html',
    async fetch(get, tried) {
      const H = { referer: 'https://electorallab.com/resultados-29n.html' };
      const uv = 'https://electorallab.com/version-29n.txt';
      const ver = await step(tried, uv, () => get(uv, { text: true, timeout: SOURCE_TIMEOUT, headers: H })).catch(() => null);
      const um = 'https://electorallab.com/municipios-29n.json';
      const j = await step(tried, um, () => get(um, { timeout: SOURCE_TIMEOUT, headers: H }));
      const fase = j && j.fase;
      tried.push(`municipios-29n.json: fase="${fase}", envio=${j && j.envio}; it carries per-municipality data only (no seats)`);
      // Seats are only rendered into the HTML page; try to read a national seats table once counting is on.
      if (fase !== 'escrutinio') {
        return { status: 'pending', seats: null, counted: null, updated: null,
          note: `ElectoralLab phase "${fase}" (version ${String(ver || '').trim() || '?'}). Seats appear only after counting starts; their poll-based estimate is never used here.` };
      }
      const u = 'https://electorallab.com/resultados-29n.html';
      const h = await step(tried, u, () => get(u, { text: true, timeout: SOURCE_TIMEOUT, headers: { accept: 'text/html' } }));
      const seats = parseSeatsTable(String(h), tried);
      if (!seats) return { status: 'unavailable', seats: null, counted: null, updated: null, note: 'Counting phase, but no parseable seats table found in the HTML.' };
      const cm = /con el ([\d.,]+)(?:&nbsp;|\s)*%\s*escrutado/i.exec(String(h));
      const counted = cm ? +cm[1].replace(/\./g, '').replace(',', '.') : null;
      return { seats, counted, updated: null, note: 'Parsed from the national table in ElectoralLab HTML (first seats table on the page).' };
    },
  },
];

// Generic: find a table whose header mentions party + seats ("Partido"/"Candidatura" + "Escaños"/"Diputados")
function parseSeatsTable(h, tried) {
  const tables = h.match(/<table[\s\S]*?<\/table>/g) || [];
  for (const t of tables) {
    const strip = s => s.replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').trim();
    const rows = (t.match(/<tr[\s\S]*?<\/tr>/g) || []).map(r => (r.match(/<t[dh][^>]*>[\s\S]*?<\/t[dh]>/g) || []).map(strip));
    if (!rows.length) continue;
    const head = rows[0].map(x => x.toLowerCase());
    const pi = head.findIndex(x => /partido|candidatura|lista/.test(x));
    const si = head.findIndex(x => /esca|diputad/.test(x));
    if (pi < 0 || si < 0) continue;
    const pairs = rows.slice(1).filter(r => /^\d+/.test(r[si] || '')).map(r => [byLabel(r[pi]), parseInt(r[si], 10)]);
    const tot = pairs.reduce((a, [, n]) => a + n, 0);
    if (pairs.length && tot > 0 && tot <= 350) { tried.push(`seats table parsed: ${pairs.length} rows, ${tot} seats`); return seatObj(pairs); }
  }
  return null;
}

// record each attempt in `tried`
async function step(tried, url, fn) {
  const t0 = Date.now();
  try {
    const v = await fn();
    tried.push(`${url} → OK (${Date.now() - t0} ms)`);
    return v;
  } catch (e) {
    tried.push(`${url} → ${errMsg(e)}`);
    throw e;
  }
}

async function runSource(src, getJSON) {
  const tried = [];
  const base = { name: src.name, url: src.url, status: 'unavailable', seats: null, counted: null, updated: null, fetchedAt: null, note: '', tried };
  try {
    const r = await withTimeout(src.fetch(getJSON, tried), SOURCE_TIMEOUT + 3000, src.name);
    const out = { ...base, status: 'ok', ...r, fetchedAt: new Date().toISOString(), tried };
    if (out.status === 'ok' && out.seats) out.seatsTotal = sumSeats(out.seats);
    return out;
  } catch (e) {
    return { ...base, fetchedAt: new Date().toISOString(), note: 'Error: ' + errMsg(e) };
  }
}

async function pollSources(getJSON) {
  const sources = await Promise.all(SOURCES.map(s => runSource(s, getJSON)));
  return { fetchedAt: new Date().toISOString(), sources };
}

// ---------------------------------------------------------------- headlines
const FEEDS = [
  ['RTVE', 'https://api2.rtve.es/rss/temas_noticias.xml'],
  ['El País', 'https://feeds.elpais.com/mrss-s/list/ep/site/elpais.com/section/espana/subsection/elecciones-generales'],
  ['El País', 'https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/espana/portada'],
  ['El Mundo', 'https://e00-elmundo.uecdn.es/elmundo/rss/espana.xml'],
  ['elDiario.es', 'https://www.eldiario.es/rss/politica/'],
  ['El Confidencial', 'https://rss.elconfidencial.com/espana/'],
  ['La Vanguardia', 'https://www.lavanguardia.com/rss/politica.xml'],
  ['ABC', 'https://www.abc.es/rss/2.0/espana/'],
  ['Europa Press', 'https://www.europapress.es/rss/rss.aspx?ch=00066'],
  ['20minutos', 'https://www.20minutos.es/rss/nacional/'],
  ['El Periódico', 'https://www.elperiodico.com/es/rss/politica/rss.xml'],
];
const ELECTION_RE = /elecci[oó]n|electoral|29N|29-N|escrutinio|Feij[oó]o|S[aá]nchez|Abascal|votos?\b|votaci|vota[nr]?\b|escaños?|participaci[oó]n|generales|urnas|sondeo|colegios? electoral|recuento|Frente Amplio|Colau|Congreso/i;

const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };
function decode(s) {
  return String(s || '').replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1')
    .replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) => e[0] === '#' ? String.fromCodePoint(e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : +e.slice(1)) : (ENT[e.toLowerCase()] ?? m))
    .replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
}
const tag = (block, names) => {
  for (const n of names) {
    const m = new RegExp(`<${n}(?:\\s[^>]*)?>([\\s\\S]*?)</${n}>`, 'i').exec(block);
    if (m && m[1].trim()) return m[1];
  }
  return null;
};

function parseFeed(xml, outlet) {
  const blocks = xml.match(/<item[\s>][\s\S]*?<\/item>/gi) || xml.match(/<entry[\s>][\s\S]*?<\/entry>/gi) || [];
  const out = [];
  for (const b of blocks) {
    const title = decode(tag(b, ['title']));
    let link = decode(tag(b, ['link', 'guid']));
    if (!/^https?:/.test(link)) {
      const m = /<link[^>]*rel=["']alternate["'][^>]*href=["']([^"']+)/i.exec(b) || /<link[^>]*href=["']([^"']+)/i.exec(b);
      link = m ? decode(m[1]) : '';
    }
    const d = decode(tag(b, ['pubDate', 'dc:date', 'published', 'updated', 'a10:updated']));
    const time = d ? iso(d) : null;
    if (title && link && time) out.push({ title, outlet, time, link });
  }
  return out;
}

async function pollHeadlines(getJSON) {
  const feeds = [];
  const lists = await Promise.all(FEEDS.map(async ([outlet, url]) => {
    try {
      const xml = await withTimeout(getJSON(url, { text: true, timeout: SOURCE_TIMEOUT, headers: { accept: 'application/rss+xml, application/atom+xml, application/xml, text/xml, */*', referer: '' } }), SOURCE_TIMEOUT + 2000, outlet);
      const items = parseFeed(String(xml), outlet);
      const elec = items.filter(i => ELECTION_RE.test(i.title));
      feeds.push({ outlet, url, ok: true, items: items.length, election: elec.length });
      return elec;
    } catch (e) {
      feeds.push({ outlet, url, ok: false, error: errMsg(e) });
      return [];
    }
  }));
  const seen = new Set(); const items = []; const perOutlet = {};
  const now = Date.now();
  for (const it of lists.flat().sort((a, b) => b.time.localeCompare(a.time))) {
    if (Date.parse(it.time) > now + 10 * 60000) continue; // ignore bogus future dates
    const k1 = it.link.replace(/[?#].*$/, ''), k2 = it.title.toLowerCase().normalize('NFD').replace(/[^a-z0-9]/g, '');
    if (seen.has(k1) || seen.has(k2)) continue;
    seen.add(k1); seen.add(k2);
    if ((perOutlet[it.outlet] = (perOutlet[it.outlet] || 0) + 1) > 12) continue; // keep the mix diverse
    items.push(it);
    if (items.length >= 80) break;
  }
  // keep feed order stable for the UI
  feeds.sort((a, b) => FEEDS.findIndex(f => f[1] === a.url) - FEEDS.findIndex(f => f[1] === b.url));
  return { fetchedAt: new Date().toISOString(), feeds, items };
}

module.exports = { pollSources, pollHeadlines, _parseFeed: parseFeed, _SOURCES: SOURCES };
