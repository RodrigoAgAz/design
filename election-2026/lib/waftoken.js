'use strict';
// Obtains the AWS WAF token the official site issues to real browsers (headless Chromium
// loads the public page once and runs the site's own challenge). Reused for plain requests.
const { chromium, devices } = require('playwright');
let token = null, ua = devices['iPhone 13'].userAgent, gotAt = 0, inflight = null;
async function fetchToken(site) {
  const b = await chromium.launch({ timeout: 30000 });
  const kill = setTimeout(() => { try { b.close(); } catch (e) {} }, 75000); // never hang
  try {
    const ctx = await b.newContext({ ...devices['iPhone 13'], locale: 'es-ES' });
    const p = await ctx.newPage();
    await p.goto(site, { waitUntil: 'networkidle', timeout: 60000 }).catch(() => {});
    const c = (await ctx.cookies()).find(c => c.name === 'aws-waf-token');
    if (!c) throw new Error('no aws-waf-token cookie');
    token = c.value; gotAt = Date.now();
    return token;
  } finally { clearTimeout(kill); await Promise.race([b.close(), new Promise(r => setTimeout(r, 5000))]).catch(() => {}); }
}
function refresh(site, force) {
  if (!force && token && Date.now() - gotAt < 30 * 60000) return Promise.resolve(token);
  if (inflight) return inflight;
  if (force && Date.now() - gotAt < 45000) return Promise.resolve(token); // throttle
  inflight = Promise.race([fetchToken(site), new Promise((_, ko) => setTimeout(() => ko(new Error('token refresh timeout')), 90000))])
    .finally(() => { inflight = null; });
  return inflight;
}
module.exports = { refresh, get: () => token, ua: () => ua, age: () => gotAt };
