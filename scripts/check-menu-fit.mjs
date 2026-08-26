// The mobile menu has to fit one phone screen. Not "mostly fit", and not "fit once
// you scroll" -- every nav link, the Contact button, the WhatsApp line and all four
// icons visible at once, on the smallest screen a visitor can hand us.
//
// That smallest screen is not the phone's spec sheet. iOS reports 844px for an
// iPhone 14, but with Safari's address bar and toolbar showing, roughly 724px of it
// is actually on screen. The heights below are those bars-showing heights, so the
// drawer is measured against the least room a visitor will ever have.
//
// A desktop browser at the same pixel size cannot reproduce the failure this check
// exists to catch, which is why the drawer shipped broken for so long: the phone
// rules only bite under a phone-width viewport, and the height only bites under the
// bars. Run with an optional CSS argument to inject a fault and prove it complains.
//
//   node scripts/check-menu-fit.mjs                     -- gate public/
//   node scripts/check-menu-fit.mjs --check             -- same, for deploy.sh
//   node scripts/check-menu-fit.mjs public '<css>'      -- negative test

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const PLAYWRIGHT = '/Users/raoulito/digital-movement-uk/Websites/Azura Living Bali/node_modules/playwright/index.mjs';
let chromium;
try {
  ({ chromium } = await import(PLAYWRIGHT));
} catch {
  // Better to stop the deploy than to wave it through with the drawer unmeasured.
  console.error(`FAIL  cannot run the drawer check: no playwright at ${PLAYWRIGHT}`);
  process.exit(1);
}

const args = process.argv.slice(2).filter((a) => a !== '--check');
const ROOT = args[0] || 'public';
const INJECT = args[1] || '';

// Bars-showing heights for the phones in service.
const PHONES = [
  ['iPhone SE', 375, 553],
  ['iPhone mini', 375, 693],
  ['iPhone 13/14', 390, 724],
  ['iPhone 15/16', 393, 734],
  ['iPhone Pro Max', 430, 814],
];
const PAGES = ['/', '/bali-property-investment/'];

// A local folder is served here; an http root is checked where it actually lives,
// because the live host is the only place that proves what a visitor gets.
const REMOTE = ROOT.startsWith('http');
const TYPES = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.woff2': 'font/woff2', '.mp4': 'video/mp4', '.webp': 'image/webp' };
const server = http.createServer((req, res) => {
  let f = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f) || !fs.statSync(f).isFile()) { res.writeHead(404); return res.end('404'); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
});
if (!REMOTE) await new Promise((r) => server.listen(0, r));
const base = REMOTE ? ROOT.replace(/\/$/, '') : `http://127.0.0.1:${server.address().port}`;

const browser = await chromium.launch({ channel: 'chrome' });
const failures = [];
let tightest = Infinity;

for (const pagePath of PAGES) {
  for (const [phone, w, h] of PHONES) {
    const where = `${pagePath} on ${phone} (${w}x${h})`;
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
    const page = await ctx.newPage();
    await page.goto(base + pagePath, { waitUntil: 'networkidle' });
    if (INJECT) await page.evaluate((css) => { const s = document.createElement('style'); s.textContent = css; document.body.appendChild(s); }, INJECT);
    await page.evaluate(() => {
      const t = document.getElementById('menu-toggle');
      if (t) { t.checked = true; t.dispatchEvent(new Event('change', { bubbles: true })); }
    });
    await page.waitForTimeout(1100); // the drawer slides in, and the parts fade in behind it

    const d = await page.evaluate(() => {
      const panel = document.querySelector('.menu-popup');
      if (!panel) return { missing: 'the drawer' };
      const chips = document.querySelector('.azura-invest-social--menu');
      const links = [...document.querySelectorAll('.menu-content .menu-link')];
      const btn = document.querySelector('.menu-contact-panel .contact-button');
      const wa = document.querySelector('.menu-whatsapp');
      if (!chips) return { missing: 'the icon row in the drawer' };
      if (!btn) return { missing: 'the Contact button in the drawer' };
      const rect = (e) => { const r = e.getBoundingClientRect(); return { top: r.top, bottom: r.bottom, left: r.left, right: r.right }; };
      const name = (e) => (e.getAttribute('aria-label') || e.className.split(' ').pop() || e.tagName).trim();
      return {
        innerH: innerHeight,
        scrollH: panel.scrollHeight,
        clientH: panel.clientHeight,
        chipCount: [...chips.querySelectorAll('a')].filter((a) => a.getBoundingClientRect().height > 0).length,
        chipsTop: chips.getBoundingClientRect().top,
        chipsBottom: chips.getBoundingClientRect().bottom,
        parts: [...links, btn, wa, chips].filter(Boolean).map((e) => ({ name: name(e), ...rect(e) })),
      };
    });

    const say = (m) => failures.push(`${where}: ${m}`);
    if (d.missing) { say(`${d.missing} is not there`); await ctx.close(); continue; }
    if (d.scrollH > d.clientH + 1) say(`the drawer scrolls -- ${Math.round(d.scrollH)}px of menu in a ${Math.round(d.clientH)}px screen`);
    if (d.chipCount !== 4) say(`${d.chipCount} icons in the drawer, expected 4 (WhatsApp, phone, Facebook, Instagram)`);
    if (d.chipsBottom > d.innerH + 1) say(`the icons end ${Math.round(d.chipsBottom - d.innerH)}px below the bottom of the screen`);
    if (d.chipsTop < -1) say('the icons sit above the top of the screen');

    // Nothing in the drawer may be drawn on top of anything else in it. This is the
    // check that catches a part yanked out of its own box by a stray negative margin,
    // which does not scroll and so looks like a fit.
    const seen = new Set();
    for (let i = 0; i < d.parts.length; i++) {
      for (let j = i + 1; j < d.parts.length; j++) {
        const a = d.parts[i], b = d.parts[j];
        const over = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        const sideBySide = a.right <= b.left + 1 || b.right <= a.left + 1;
        if (over > 1 && !sideBySide) {
          const key = `${a.name}|${b.name}`;
          if (!seen.has(key)) { seen.add(key); say(`"${a.name}" is drawn on top of "${b.name}" -- ${Math.round(over)}px of overlap`); }
        }
      }
    }
    if (!d.missing) tightest = Math.min(tightest, d.innerH - d.chipsBottom);
    await ctx.close();
  }
}

await browser.close();
if (!REMOTE) server.close();

if (failures.length) {
  console.error(`FAIL  the mobile menu does not fit (${failures.length}):`);
  failures.forEach((f) => console.error(`  - ${f}`));
  process.exit(1);
}
console.log(`OK    ${REMOTE ? base + ' — ' : ''}the mobile menu fits every phone screen checked (${PAGES.length} pages x ${PHONES.length} sizes); tightest gap under the icons: ${Math.round(tightest)}px`);
