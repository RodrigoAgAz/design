'use strict';
// Party grouping. EDIT HERE to correct the mapping (shown in the app's Sources tab).
// 2026 groups are keyed by the official catalogue's "agrupacion" code (convocatoria 11-26).
const GROUPS = [
  // key, label, colour, bloc ('R' = PP+Vox bloc, 'L' = PSOE+FA+left/nationalist, 'O' = other)
  ['PP', 'PP', '#1d5fae', 'R'],
  ['UPNPP', 'UPN-PP', '#2e86c1', 'R'],
  ['PSOE', 'PSOE', '#e11318', 'L'],
  ['VOX', 'Vox', '#3bb33a', 'R'],
  ['FA', 'Frente Amplio', '#a7c93e', 'L'],
  ['ERC', 'ERC', '#f1a33a', 'L'],
  ['BILDU', 'EH Bildu', '#0f9b8e', 'L'],
  ['JUNTS', 'Junts', '#1fb5c7', 'L'],
  ['PNV', 'PNV', '#2b7a3d', 'L'],
  ['BNG', 'BNG', '#76b2e1', 'L'],
  ['CC', 'CC', '#e8c900', 'R'],
  ['ADELANTE', 'Adelante Andalucía', '#24c87f', 'L'],
  ['COMPROMIS', 'Compromís-Front Valencià', '#e07b28', 'L'],
  ['UPC', 'Unidad del Pueblo Canario', '#c2185b', 'L'],
  ['PODEMOS', 'Podemos', '#8a64e9', 'L'],
  ['GBAI', 'Geroa Bai', '#fa8278', 'L'],
  ['SALF', 'SALF', '#9d4f2a', 'O'],
  ['OTH', 'Others', '#9e9e9e', 'O'],
];
const G = Object.fromEntries(GROUPS.map(([k, label, color, bloc]) => [k, { key: k, label, color, bloc }]));

// official agrupacion code (2026) -> group
const AGR26 = {
  '7': 'PP', '67': 'UPNPP', '1': 'PSOE', '6': 'VOX', '13': 'FA', '43': 'ERC', '133': 'BILDU',
  '42': 'JUNTS', '70': 'PNV', '109': 'BNG', '28': 'CC', '4': 'ADELANTE', '77': 'COMPROMIS',
  '30': 'UPC', '12': 'PODEMOS', '66': 'GBAI', '3': 'SALF',
};
// official agrupacion code (2023, convocatoria 07-23) -> 2026 group used for "change vs 2023".
// Sumar (2023) is compared with Frente Amplio (2026) as its successor list.
const AGR23 = {
  '5': 'PP', '74': 'UPNPP', '2': 'PSOE', '6': 'VOX', '10': 'FA', '50': 'ERC', '71': 'BILDU',
  '57': 'JUNTS', '75': 'PNV', '65': 'BNG', '31': 'CC', '12': 'ADELANTE', '73': 'GBAI',
};

// User-supplied forecast
const FORECAST = { PP: 130, UPNPP: 2, PSOE: 115, VOX: 56, FA: 8, ERC: 11, BILDU: 8, JUNTS: 5, PNV: 4, BNG: 2, CC: 1, ADELANTE: 4, COMPROMIS: 3, UPC: 1 };
// Official 2023 national seats (for reference / cross-check)
const SEATS23 = { PP: 137, PSOE: 121, VOX: 33, FA: 31, ERC: 7, JUNTS: 7, BILDU: 6, PNV: 5, BNG: 1, CC: 1, UPNPP: 1 };

function makeCatalog(partidosJson) {
  const e = partidosJson.elecciones.find(x => x.eleccion === 2);
  const build = (conv, agrMap) => {
    const out = {};
    for (const [code, p] of Object.entries(e.convocatoria[conv].partidos)) {
      out[code] = { code, siglas: p.siglas, name: p.nombre, agr: p.agrupacion, color: p.color, group: agrMap[p.agrupacion] || 'OTH' };
    }
    return out;
  };
  return { c26: build('11-26', AGR26), c23: build('07-23', AGR23) };
}
module.exports = { GROUPS, G, AGR26, AGR23, FORECAST, SEATS23, makeCatalog };
