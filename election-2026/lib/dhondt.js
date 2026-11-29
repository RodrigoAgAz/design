'use strict';
// D'Hondt with a provincial threshold (% of valid votes, blank included).
// votes: {party: votes}; returns seats per party plus the last-seat fight.
function dhondt(votes, seats, valid, thresholdPct = 3) {
  const min = valid * thresholdPct / 100;
  const eligible = Object.entries(votes).filter(([, v]) => v > 0 && v >= min);
  const res = Object.fromEntries(Object.keys(votes).map(p => [p, 0]));
  if (!seats || !eligible.length) return { seats: res, last: null, next: null };
  const q = [];
  for (const [p, v] of eligible) for (let d = 1; d <= seats + 1; d++) q.push({ p, v, d, q: v / d });
  q.sort((a, b) => b.q - a.q || b.v - a.v);
  const won = q.slice(0, seats);
  for (const w of won) res[w.p]++;
  const last = won[won.length - 1];
  // next in line: best quotient that did not win, from a party's next divisor
  const next = q.slice(seats).find(x => x.d === res[x.p] + 1) || null;
  let gapVotes = null, gapPts = null;
  if (next) {
    gapVotes = Math.ceil((last.q - next.q) * next.d); // extra votes runner-up needs, others fixed
    gapPts = valid ? gapVotes / valid * 100 : null;
  }
  return {
    seats: res,
    last: last && { party: last.p, divisor: last.d, quotient: Math.round(last.q) },
    next: next && { party: next.p, divisor: next.d, quotient: Math.round(next.q) },
    gapVotes, gapPts,
  };
}
module.exports = { dhondt };
