// Records every same-host file a real browser asks for on the WordPress pages (desktop Chrome 1440 + iPhone WebKit 375),
// including files Elementor and the lazy loader only request at runtime (scroll, taps).
// usage: NODE_PATH=<dir with playwright-core> node scripts/wp-export-capture.cjs <wp-base-url> <out.json> <page> [<page> ...]
const pw = require('playwright-core');
const fs = require('fs');
(async () => {
  const [base, out, ...pages] = process.argv.slice(2);
  const host = new URL(base).host;
  const seen = new Set();
  const runs = [
    { name: 'desktop', launch: () => pw.chromium.launch({ channel: 'chrome' }), ctx: { viewport: { width: 1440, height: 900 } } },
    { name: 'mobile', launch: () => pw.webkit.launch(), ctx: { ...pw.devices['iPhone 13'], viewport: { width: 375, height: 812 } } },
  ];
  for (const r of runs) {
    const b = await r.launch();
    for (const pg of pages) {
      const ctx = await b.newContext(r.ctx);
      const p = await ctx.newPage();
      p.on('request', q => { try { const u = new URL(q.url()); if (u.host === host) seen.add(u.pathname); } catch {} });
      await p.goto(base + pg + '?nc=' + Date.now(), { waitUntil: 'load', timeout: 180000 });
      if (r.name === 'mobile') await p.touchscreen.tap(5, 300); else await p.mouse.move(300, 300);
      await p.waitForTimeout(1500);
      const H = await p.evaluate(() => document.documentElement.scrollHeight);
      for (let y = 0; y < H + 900; y += 400) { await p.evaluate(t => scrollTo(0, t), y); await p.waitForTimeout(250); }
      await p.evaluate(() => scrollTo(0, 0));
      // open the mobile menu / any toggles so their icons and scripts load too
      for (const sel of ['.elementor-menu-toggle', '[aria-label*="enu"]']) { const h = await p.$(sel); if (h && await h.isVisible()) { await h.click().catch(() => {}); await p.waitForTimeout(600); } }
      await p.waitForTimeout(2500);
      await ctx.close();
      console.log(r.name, pg || '/', seen.size);
    }
    await b.close();
  }
  fs.writeFileSync(out, JSON.stringify([...seen].sort(), null, 1));
})();
