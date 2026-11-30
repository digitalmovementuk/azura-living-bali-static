// Azura WordPress staging QA v1.0 (30.11.2026)
// usage: node pix.js OUTDIR slug [slug...]   ("home" = front page)
// static source served locally on http://127.0.0.1:8766/ (python3 -m http.server 8766 in public/)
const { chromium } = require('playwright-core');
const OUT=process.argv[2], slugs=process.argv.slice(3);
const V=process.env.STATIC||'http://127.0.0.1:8766/', W=process.env.SITE||'https://happy-lemonchiffon-kudu-60.hostingersite.com/';
const path=s=>s==='home'?'':s+'/';
(async()=>{const b=await chromium.launch({channel:'chrome'});
for (const s of slugs) for (const w of (process.env.WIDTHS||'1440,375').split(',').map(Number)) {
 for (const [k,base] of [['v',V],['w',W]]) {
  const ctx=await b.newContext({viewport:{width:w,height:900},deviceScaleFactor:1,isMobile:w<500,hasTouch:w<500});
  const p=await ctx.newPage(); const errs=[]; const reqs={ghl:0,ga:0};
  p.on('request',r=>{const u=r.url(); if(/leadconnectorhq|msgsndr/.test(u))reqs.ghl++; if(/googletagmanager|google-analytics/.test(u))reqs.ga++;});
  p.on('console',m=>{if(m.type()==='error')errs.push(m.text().slice(0,160))}); p.on('pageerror',e=>errs.push('PE '+e.message.slice(0,160)));
  await p.goto(base+path(s)+(k==='w'?'?nc='+Date.now():''),{waitUntil:'load',timeout:120000});
  await p.waitForTimeout(3000);
  await p.evaluate(async()=>{for(let y=0;y<document.body.scrollHeight;y+=500){window.scrollTo(0,y);await new Promise(r=>setTimeout(r,120));}});
  await p.waitForTimeout(2500); await p.evaluate(()=>window.scrollTo(0,0)); await p.waitForTimeout(1500);
  const m=await p.evaluate(()=>({H:document.documentElement.scrollHeight,sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth,
     fonts:[...document.fonts].filter(f=>f.status==='loaded').length,
     forms:[...document.querySelectorAll('iframe')].map(f=>f.src||f.dataset.src||f.dataset.lazySrc||'').filter(u=>/leadconnector|msgsndr|booking/.test(u)).map(u=>u.split('/').slice(-1)[0].split('?')[0]),
     wa:[...document.querySelectorAll('a[href*="wa.me"]')].length, gtag:typeof window.gtag, dl:(window.dataLayer||[]).length,
     robots:(document.querySelector('meta[name=robots]')||{}).content||''}));
  await p.screenshot({path:`${OUT}/${s}-${k}-${w}.png`,fullPage:true,animations:'disabled',caret:'hide'});
  require('fs').writeFileSync(`${OUT}/${s}-${k}-${w}.json`,JSON.stringify({...m,reqs,errs}));
  console.log(s,k,w,JSON.stringify({H:m.H,sw:m.sw,forms:m.forms.length,uniq:[...new Set(m.forms)].length,wa:m.wa,gtag:m.gtag,robots:m.robots,reqs,errs:errs.length}));
  await ctx.close();
 }
}
await b.close();})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
