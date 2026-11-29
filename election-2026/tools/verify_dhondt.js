// Reproduce the 2023 Congress result from datos/base_23J.csv (gastiaso/porra-electoral).
const fs = require('fs'); const { dhondt } = require('../lib/dhondt');
const [h, ...rows] = fs.readFileSync(process.argv[2], 'utf8').trim().split('\n').map(l => l.split(','));
const parties = ['PP','PSOE','VOX','SUMAR','ERC','JUNTS','BILDU','PNV','BNG','CC','UPN'];
const tot = {}; let mism = [];
for (const r of rows) {
  const o = Object.fromEntries(h.map((k, i) => [k, r[i]]));
  const votes = Object.fromEntries(parties.map(p => [p, +o[p]]));
  const out = dhondt(votes, +o.escanos_2023, +o.validos, 3);
  for (const p of parties) tot[p] = (tot[p] || 0) + out.seats[p];
}
const sum = Object.values(tot).reduce((a, b) => a + b, 0);
console.log(JSON.stringify(tot), 'total', sum, 'districts', rows.length);
const exp = { PP: 137, PSOE: 121, VOX: 33, SUMAR: 31 };
const ok = Object.entries(exp).every(([p, v]) => tot[p] === v) && sum === 350;
console.log(ok ? 'PASS: matches PP 137, PSOE 121, Vox 33, Sumar 31' : 'FAIL'); process.exit(ok ? 0 : 1);
