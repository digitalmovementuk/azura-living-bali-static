// With the mobile menu open, the page behind it must not move at all.
//
// The page's own lock was overflow:hidden on <html> and <body>. Desktop browsers
// obey that; iOS Safari ignores it for a touch drag, so a visitor who swiped down
// scrolled straight past the drawer -- which is only as tall as the screen -- and
// saw the site sliding along underneath it. That is exactly what was reported.
//
// A desktop browser cannot reproduce an iOS touch drag, so "the page did not move"
// would be a check that passes even on the broken build. This one asserts the
// mechanism iOS does honour instead:
//
//   1. the body is taken out of the scroll flow (position:fixed, top:-<scrollY>px),
//      so there is physically nothing left for a drag to scroll;
//   2. the drawer keeps its own overscroll to itself (overscroll-behavior contain),
//      so a drag inside it does not chain to the page once it runs out;
//   3. closing hands the exact scroll position back, to the pixel.
//
//   node scripts/check-menu-lock.mjs                    -- gate public/
//   node scripts/check-menu-lock.mjs --check            -- same, for deploy.sh
//   node scripts/check-menu-lock.mjs https://host/      -- gate the live site
//   node scripts/check-menu-lock.mjs public '<css>'     -- negative test

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const PLAYWRIGHT = '/Users/raoulito/digital-movement-uk/Websites/Azura Living Bali/node_modules/playwright/index.mjs';
let chromium;
try {
  ({ chromium } = await import(PLAYWRIGHT));
} catch {
  console.error(`FAIL  cannot run the scroll-lock check: no playwright at ${PLAYWRIGHT}`);
  process.exit(1);
}

const args = process.argv.slice(2).filter((a) => a !== '--check');
const ROOT = args[0] || 'public';
const INJECT = args[1] || '';

const PHONES = [
  ['iPhone SE', 375, 553],
  ['iPhone 13/14', 390, 724],
  ['iPhone Pro Max', 430, 814],
];
const PAGES = ['/', '/bali-property-investment/'];
const START = 900;   // where the visitor is standing when they open the menu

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
let checked = 0;

const toggle = () => {
  const t = document.getElementById('menu-toggle');
  if (!t) return false;
  t.checked = !t.checked;
  t.dispatchEvent(new Event('change', { bubbles: true }));
  return true;
};

for (const pagePath of PAGES) {
  for (const [phone, w, h] of PHONES) {
    const where = `${pagePath} on ${phone} (${w}x${h})`;
    const say = (m) => failures.push(`${where}: ${m}`);
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
    const page = await ctx.newPage();
    await page.goto(base + pagePath, { waitUntil: 'networkidle' });
    if (INJECT) await page.evaluate((css) => { const s = document.createElement('style'); s.textContent = css; document.body.appendChild(s); }, INJECT);

    // Stand somewhere down the page, the way a visitor who reaches for the menu is.
    await page.evaluate((y) => { document.documentElement.style.scrollBehavior = 'auto'; window.scrollTo(0, y); }, START);
    await page.waitForTimeout(400);
    const startY = await page.evaluate(() => Math.round(window.pageYOffset));
    if (startY < 200) { say(`could not scroll the page down before opening (stopped at ${startY}px)`); await ctx.close(); continue; }

    const opened = await page.evaluate(toggle);
    if (!opened) { say('the menu checkbox is not there'); await ctx.close(); continue; }
    await page.waitForTimeout(900);

    const open = await page.evaluate(() => {
      const cs = getComputedStyle(document.body);
      const panel = document.querySelector('.menu-popup');
      const before = window.pageYOffset;
      window.scrollTo(0, 4000);                       // shove the document hard
      const after = window.pageYOffset;
      window.scrollTo(0, before);
      return {
        pos: cs.position,
        top: cs.top,
        drawerOpen: document.documentElement.classList.contains('azura-menu-open'),
        docScrollable: document.documentElement.scrollHeight - window.innerHeight,
        moved: Math.abs(after - before),
        overscroll: panel ? getComputedStyle(panel).overscrollBehaviorY : null,
      };
    });

    if (!open.drawerOpen) say('the drawer did not open');
    if (open.pos !== 'fixed') say(`with the menu open the body is position:${open.pos}; iOS only stops scrolling when it is fixed`);
    const wantTop = -startY;
    const gotTop = Math.round(parseFloat(open.top) || 0);
    if (Math.abs(gotTop - wantTop) > 2) say(`the body is held at top:${gotTop}px but the visitor was at ${startY}px, so the page jumps when the menu opens`);
    if (open.docScrollable > 2) say(`with the menu open the document still has ${Math.round(open.docScrollable)}px left to scroll`);
    if (open.moved > 2) say(`the page moved ${Math.round(open.moved)}px while the menu was open`);
    if (open.overscroll !== 'contain') say(`the drawer's overscroll-behavior is "${open.overscroll}", so a drag inside it chains to the page`);

    await page.evaluate(toggle);
    await page.waitForTimeout(900);
    const shut = await page.evaluate(() => ({
      pos: getComputedStyle(document.body).position,
      y: Math.round(window.pageYOffset),
      cls: document.body.className,
    }));
    if (shut.pos === 'fixed') say('the body is still fixed after the menu closed — the page can no longer be scrolled at all');
    if (Math.abs(shut.y - startY) > 2) say(`closing the menu put the visitor at ${shut.y}px instead of ${startY}px`);
    if (/azura-scroll-lock/.test(shut.cls)) say('the lock class is still on the body after closing');

    checked++;
    await ctx.close();
  }
}

await browser.close();
if (!REMOTE) server.close();

if (failures.length) {
  console.error(`FAIL  the page still scrolls behind the open menu (${failures.length}):`);
  failures.forEach((f) => console.error(`  - ${f}`));
  process.exit(1);
}
console.log(`OK    ${REMOTE ? base + ' — ' : ''}with the menu open the page is frozen and comes back to the same spot (${checked} of ${PAGES.length * PHONES.length} page/size combinations)`);
