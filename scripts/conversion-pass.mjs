#!/usr/bin/env node
/**
 * conversion-pass.mjs — the conversion audit fixes (30.11.2026), applied after
 * seo-patch.mjs and before build-guide.mjs.
 *
 *   node scripts/conversion-pass.mjs          patch public/index.html + public/early-bird/index.html
 *   node scripts/conversion-pass.mjs --check  exit 1 if either page still needs the pass
 *
 * Every inserted block is wrapped in <div class="azura-invest-conv …">…<!--/conv-->
 * so seo-patch --check can strip them before it counts handover dates.
 * The pass is idempotent: a second run changes nothing.
 *
 * Facts used here were confirmed by the client (Ayham, 30.11.2026):
 * 15% off = $69,000 saving on $460,000 ($391,000), the next 2 units,
 * 10 of 12 villas available on 30.11.2026, 11 villa types, replies usually
 * within a day, payment 5 / 25 / 30 / 20 / 10 / 10, office Mengwi, site Tabanan.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..');
const HOME = path.join(ROOT, 'public', 'index.html');
const EARLY = path.join(ROOT, 'public', 'early-bird', 'index.html');
const CHECK = process.argv.includes('--check');

const WA = 'https://wa.me/6282322846087';
const BOOK = 'https://calendar.app.google/QbmsJvrpmma7gYuN8';
const enc = (t) => encodeURIComponent(t);
const BROCHURE_URL = '/wp-content/uploads/2026/12/azura-brochure.pdf';
const WA_NUMBERS = `${WA}?text=${enc('Hi, please send me the full ROI numbers for an Azura villa.')}`;
const WA_HELLO = `${WA}?text=${enc('Hi, I have a question about Azura Living Bali.')}`;
const REPLY = 'Usually replies within a day';
const AVAIL = 'Availability updated 30.11.2026: 10 of 12 villas available';
const END = '<!--/conv-->';

const failures = [];

/** Index just after the closing </div> of the Elementor element with this data-id. */
function endOf(html, id) {
  const at = html.indexOf(`data-id="${id}"`);
  if (at === -1) return -1;
  const start = html.lastIndexOf('<div', at);
  const re = /<div\b|<\/div>/g;
  re.lastIndex = start;
  let depth = 0, m;
  while ((m = re.exec(html))) {
    depth += m[0] === '</div>' ? -1 : 1;
    if (depth === 0) return m.index + 6;
  }
  return -1;
}
function startOf(html, id) {
  const at = html.indexOf(`data-id="${id}"`);
  return at === -1 ? -1 : html.lastIndexOf('<div', at);
}
function insertAfter(html, id, key, block, label) {
  if (html.includes(key)) return html;
  const e = endOf(html, id);
  if (e === -1) { failures.push(`${label}: element ${id} not found`); return html; }
  return html.slice(0, e) + '\n' + block + html.slice(e);
}
function replaceElement(html, id, key, block, label) {
  if (html.includes(key)) return html;
  const s = startOf(html, id), e = endOf(html, id);
  if (s === -1 || e === -1) { failures.push(`${label}: element ${id} not found`); return html; }
  return html.slice(0, s) + block + html.slice(e);
}
/** Replace every copy of `from`. Fails only when neither `from` nor `to` is on the page. */
function subAll(html, from, to, label) {
  if (html.includes(from)) return html.split(from).join(to);
  if (!html.includes(to)) failures.push(`${label}: "${from.slice(0, 40)}" not found`);
  return html;
}
function headInsert(html, key, block, label) {
  if (html.includes(key)) {
    // Refresh an older copy of the style block so CSS edits reach pages patched in place.
    if (key === 'id="azura-invest-conv-css"') {
      const a = html.indexOf('<style id="azura-invest-conv-css"'), b = html.indexOf('</style>', a);
      const fresh = CONV_CSS.slice(0, CONV_CSS.indexOf('</style>'));
      if (a !== -1 && b !== -1 && html.slice(a, b) !== fresh) html = html.slice(0, a) + fresh + html.slice(b);
      // Same for the script block, so JS edits reach pages patched in place too.
      const c = html.indexOf('<script id="azura-invest-conv-js">'), d = html.indexOf('</script>', c);
      if (c !== -1 && d !== -1 && html.slice(c, d + 9) !== CONV_JS) html = html.slice(0, c) + CONV_JS + html.slice(d + 9);
    }
    return html;
  }
  const i = html.indexOf('</head>');
  if (i === -1) { failures.push(`${label}: no </head>`); return html; }
  return html.slice(0, i) + block + '\n' + html.slice(i);
}

// ---------------------------------------------------------------------------
// Shared CSS + JS (home, early-bird; the guide inherits home's <head>).
// One palette: cream #f5efe6, dark #2C2C2C, gold #D1A30A.
// ---------------------------------------------------------------------------
const CONV_CSS = `<style id="azura-invest-conv-css">
:root{--az-cream:#f5efe6;--az-dark:#2C2C2C;--az-gold:#D1A30A}
.elementor-element.elementor-element-13c0a9d,.elementor-element.elementor-element-632664f,.elementor-element.elementor-element-559eba4,.elementor-element.elementor-element-9a20093,.elementor-element.elementor-element-b1f60b8,.elementor-element.elementor-element-c617dc1{display:none!important}
html body.home.page-id-4371 .elementor-4371 .elementor-element.elementor-element-cf6720d{background-image:linear-gradient(rgba(6,8,8,.1),rgba(6,8,8,.24)),url('/assets/images/azura-hero-poster.jpg')!important}
.elementor-element.elementor-element-cf6720d .elementor-background-video-container{filter:brightness(1.14) saturate(1.05)}
.elementor-element.elementor-element-a2ea496{background:var(--az-dark)!important;background-image:none!important}
.elementor-element.elementor-element-a2ea496::before,.elementor-element.elementor-element-a2ea496>.elementor-background-overlay{display:none!important}
.elementor-element.elementor-element-a2ea496 :is(h1,h2,h3,h4,p,div,span){color:var(--az-cream)!important}
.elementor-element.elementor-element-a2ea496 .elementor-button{background:var(--az-gold)!important;color:var(--az-dark)!important;border-radius:999px!important}
.elementor-element.elementor-element-a2ea496 .elementor-button *{color:var(--az-dark)!important}
.azura-invest-conv,.azura-invest-conv-sticky,.azura-invest-conv-sticky a{font-family:Inter,system-ui,-apple-system,sans-serif}
.azura-invest-conv-sticky a{text-decoration:none!important}
.azura-invest-conv{box-sizing:border-box;color:var(--az-dark)}
.azura-invest-conv *{box-sizing:border-box}
.azura-invest-conv a{text-decoration:none}
.azura-invest-conv-btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:12px 24px;border-radius:999px;font-weight:600;font-size:16px;line-height:1.2;text-align:center;cursor:pointer;border:0}
.azura-invest-conv-btn--gold{background:var(--az-gold);color:var(--az-dark)!important}
.azura-invest-conv-btn--dark{background:var(--az-dark);color:var(--az-cream)!important}
.azura-invest-conv-btn--line{background:transparent;color:var(--az-dark)!important;box-shadow:inset 0 0 0 1.5px var(--az-dark)}
.azura-invest-conv-reply{display:block;margin-top:8px;font-size:13px;opacity:.75}
.azura-invest-conv-proof{background:var(--az-dark);color:var(--az-cream);padding:14px 16px;text-align:center;font-size:15px;line-height:1.5;letter-spacing:.01em}
.azura-invest-conv-proof span{white-space:nowrap}
.azura-invest-conv-proof span+span::before{content:"·";margin:0 10px;color:var(--az-gold)}
.azura-invest-conv-band{background:var(--az-cream);padding:56px 16px}
.azura-invest-conv-band--dark{background:var(--az-dark);color:var(--az-cream)}
.azura-invest-conv-inner{max-width:1040px;margin:0 auto}
.azura-invest-conv h2.azura-invest-conv-h{font-size:clamp(28px,4vw,40px);line-height:1.15;margin:0 0 12px;color:inherit;font-weight:500}
.azura-invest-conv-lead{font-size:17px;line-height:1.55;margin:0 0 24px;max-width:640px}
.azura-invest-conv-safe ul{list-style:none;margin:0 0 24px;padding:0;display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.azura-invest-conv-safe li{background:#fff;border-radius:16px;padding:18px 18px 18px 20px;font-size:16px;line-height:1.5;border-left:4px solid var(--az-gold)}
.azura-invest-conv-safe li strong{display:block;margin-bottom:4px;font-size:17px}
.azura-invest-conv-link{font-weight:600;color:var(--az-dark)!important;border-bottom:2px solid var(--az-gold)}
.azura-invest-conv-form{display:grid;gap:14px;grid-template-columns:1fr 1fr;max-width:760px}
.azura-invest-conv-form label{display:grid;gap:6px;font-size:14px;font-weight:600}
.azura-invest-conv-form label.wide,.azura-invest-conv-form .wide{grid-column:1/-1}
.azura-invest-conv-form input,.azura-invest-conv-form select,.azura-invest-conv-form textarea{font:inherit;font-size:16px;font-weight:400;padding:12px 14px;border-radius:12px;border:1px solid #cfc6b8;background:#fff;color:var(--az-dark);width:100%;min-height:48px}
.azura-invest-conv-form textarea{min-height:84px;resize:vertical}
.azura-invest-conv-form .opt{font-weight:400;opacity:.7}
.azura-invest-conv-avail{display:inline-block;margin:0 0 18px;padding:6px 12px;border-radius:999px;background:#fff;font-size:14px;font-weight:600}
.azura-invest-conv-avail::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:#3b8f5a;margin-right:8px;vertical-align:1px}
.azura-invest-conv-roi{background:var(--az-dark);color:var(--az-cream);padding:28px 16px;text-align:center;margin:0 0 60px}
.azura-invest-conv-roi p{margin:0 0 14px;font-size:18px;line-height:1.5}
.azura-invest-conv-roi small{display:block;font-size:13px;opacity:.7;margin-top:8px}
.azura-invest-conv-cta{padding:28px 16px;text-align:center;background:var(--az-cream)}
.azura-invest-conv-caption{margin:12px 0 0;font-size:15px;line-height:1.4;color:inherit;opacity:.9}
.azura-invest-conv-office{display:block;margin-top:8px}
.azura-invest-conv-sticky{display:none}
@media (max-width:767px){
  .elementor-element.elementor-element-9fb1f82,.azura-fab,.elementor-element.elementor-element-00a2c3b{display:none!important}
  .azura-invest-conv-form{grid-template-columns:1fr}
  .azura-invest-conv-band{padding:40px 16px}
  .azura-invest-conv-proof{font-size:14px;padding:12px 16px}
  .azura-invest-conv-proof span{display:block}
  .azura-invest-conv-proof span+span::before{content:none}
  .azura-invest-conv-sticky{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:9990;gap:8px;padding:8px 12px calc(8px + env(safe-area-inset-bottom));background:rgba(44,44,44,.97);transform:translateY(110%);transition:transform .3s ease}
  .azura-invest-conv-sticky.is-on{transform:none}
  html.az-sticky-on .chaty{display:none!important}
  .azura-invest-conv-sticky a{flex:1;min-height:46px;font-size:15px;padding:10px 12px}
  html.az-sticky-on body{padding-bottom:calc(64px + env(safe-area-inset-bottom))!important}
  /* Scroll lines fix (30.11.2026): Elementor animated container borders from 3px to 0 while scrolling; borders now change instantly. */
  :root{--border-transition:0s}
  .e-con,.e-con>.e-con-inner,.elementor-widget-container,.elementor-element{transition-property:background,background-color,box-shadow,transform,opacity!important}
  /* Blurred calculator cards drew a hairline at their edge on iPhone; plain tinted cards instead. */
  .backdrop-blur{-webkit-backdrop-filter:none!important;backdrop-filter:none!important}
  .backdrop-blur.bg-\\[\\#ffffff1a\\]{background-color:rgba(20,24,20,.38)!important}
  .azura-invest-conv-sticky{will-change:transform}
  .elementor-element.elementor-element-14f696b:not(:has(img)),.elementor-element.elementor-element-4f51ba4:not(:has(img,iframe,video,svg)),.elementor-element.elementor-element-cf89dcf:not(:has(img,iframe,svg)){display:none!important}
  .elementor-element.elementor-element-91a1df6,.elementor-element.elementor-element-468b24c{display:none!important}
  html.az-solid-head header[data-rocket-location-hash] .e-con.e-parent,html.az-solid-head header[data-rocket-location-hash] .elementor-sticky--active{background:var(--az-dark)!important;background-image:none!important}
}
/* Investment page: solid dark header on every screen size so the white logo and menu button stay readable on the cream top (09.12.2026). */
html.az-solid-head header[data-rocket-location-hash] .e-con.e-parent,html.az-solid-head header[data-rocket-location-hash] .elementor-sticky--active{background:var(--az-dark)!important;background-image:none!important}
.elementor-element.elementor-element-06ed216 div{white-space:nowrap}
body .elementor-element.elementor-element-83f1007.elementor-invisible,body .azura-invest-conv-eb-avail{visibility:visible!important;opacity:1!important}
.azura-invest-conv-eb-avail{text-align:center;padding:18px 16px}
.azura-invest-conv-eb-avail .azura-invest-conv-avail{background:var(--az-cream);margin:0}
.elementor-element.elementor-element-6c57fc5{position:relative!important;top:auto!important;bottom:auto!important;transform:none!important}
.elementor-element-6c57fc5+.elementor-sticky__spacer{display:none!important}
.elementor-element.elementor-element-42d674a img,.elementor-element.elementor-element-982417b img{filter:brightness(.18)!important}
.elementor-element.elementor-element-cde4aea .elementor-widget-container,.elementor-element.elementor-element-cde4aea .elementor-widget-container *,.elementor-element.elementor-element-e43175b .elementor-widget-container,.elementor-element.elementor-element-e43175b .elementor-widget-container *,.elementor-element.elementor-element-d7dc4d9 .elementor-widget-container,.elementor-element.elementor-element-d7dc4d9 .elementor-widget-container *,.elementor-element.elementor-element-f9afb80 .elementor-widget-container,.elementor-element.elementor-element-f9afb80 .elementor-widget-container *,.elementor-element.elementor-element-42d674a .elementor-widget-container,.elementor-element.elementor-element-42d674a .elementor-widget-container *,.elementor-element.elementor-element-982417b .elementor-widget-container,.elementor-element.elementor-element-982417b .elementor-widget-container *{color:var(--az-dark,#2c2c2c)!important}
/* Key-fact icons are cream line drawings made for a dark background; darken them to match the text. */
.elementor-element.elementor-element-42d674a img,.elementor-element.elementor-element-982417b img{filter:brightness(.18)!important}
</style>`;

const CONV_JS = `<script id="azura-invest-conv-js">
(function(){
  // WP Rocket holds the carousels, maps and icons until the visitor interacts.
  // A phone visitor who only scrolls never "interacts", so we pass the first
  // scroll on as the touch WP Rocket is waiting for.
  addEventListener('scroll',function(){try{dispatchEvent(new Event('touchstart'));dispatchEvent(new Event('mousemove'));}catch(e){}},{once:true,passive:true});
  if (location.pathname.indexOf('/bali-property-investment')===0) document.documentElement.classList.add('az-solid-head');
  function ready(){
    // Brochure mini-form: builds the WhatsApp message, never submits anywhere.
    var f=document.getElementById('azura-invest-brochure-form');
    if(f){var go=f.querySelector('[data-conv-wa]');
      go.addEventListener('click',function(ev){
        if(!f.reportValidity()){ev.preventDefault();return;}
        var v=function(n){var el=f.elements[n];return el&&el.value?el.value.trim():'';};
        var t='Hi, could you please send me the Azura brochure?\\nName: '+v('name')+'\\nWhatsApp: '+v('phone')+'\\nEmail: '+v('email');
        if(v('budget'))t+='\\nBudget: '+v('budget');
        if(v('timing'))t+='\\nTiming: '+v('timing');
        if(v('need'))t+='\\nI need: '+v('need');
        go.href='${WA}?text='+encodeURIComponent(t);
      });}
    // Sticky phone bar, shown once the hero has scrolled away.
    if(!document.querySelector('.azura-invest-conv-sticky')){
      var bar=document.createElement('div');bar.className='azura-invest-conv-sticky';bar.setAttribute('aria-label','Contact');
      var brochure=document.querySelector('a[download="azura-brochure.pdf"]');
      bar.innerHTML='<a class="azura-invest-conv-btn azura-invest-conv-btn--line" style="box-shadow:inset 0 0 0 1.5px #f5efe6;color:#f5efe6!important" href="${WA_HELLO}" target="_blank" rel="noopener">WhatsApp us</a>';
      if(brochure){
        var download=document.createElement('a');
        download.className='azura-invest-conv-btn azura-invest-conv-btn--gold';
        download.href=brochure.href;
        download.download=brochure.download;
        download.textContent='Download brochure';
        bar.appendChild(download);
      }
      document.body.appendChild(bar);
      var hero=document.querySelector('.elementor-element-cf6720d');
      var set=function(on){bar.classList.toggle('is-on',on);document.documentElement.classList.toggle('az-sticky-on',on);};
      if(hero&&'IntersectionObserver' in window){new IntersectionObserver(function(es){set(!es[0].isIntersecting);}).observe(hero);}
      else{var chk=function(){set(scrollY>innerHeight*0.8);};addEventListener('scroll',chk,{passive:true});chk();}
    }
  }
  // Speed fix (30.11.2026): the 2.2 MB hero film starts after the page has loaded; the poster shows until then.
  var startHero=function(){var hv=document.querySelector('video[data-azura-hero-video][data-src]');if(!hv)return;hv.src=hv.getAttribute('data-src');hv.removeAttribute('data-src');var pr=hv.play&&hv.play();if(pr&&pr.catch)pr.catch(function(){});};
  if(document.readyState==='complete')setTimeout(startHero,300);else addEventListener('load',function(){setTimeout(startHero,300);});
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ready);else ready();
})();
</script>`;

// ---------------------------------------------------------------------------
// Home page blocks
// ---------------------------------------------------------------------------
const PROOF = `<div class="azura-invest-conv azura-invest-conv-proof" role="note"><span>From USD 460,000</span><span>Fully managed</span><span>Leasehold up to 80 years</span><span>Handover Q4 2028</span></div>${END}`;

const SAFE = `<div class="azura-invest-conv azura-invest-conv-band azura-invest-conv-safe" id="azura-invest-safe"><div class="azura-invest-conv-inner">
<h2 class="azura-invest-conv-h">Safe investment routes in Bali</h2>
<p class="azura-invest-conv-lead">Buying off-plan abroad needs proof, not promises. This is what you get before and during the build.</p>
<ul>
<li><strong>Your title</strong>Leasehold up to 80 years, signed in front of an Indonesian notaris (public notary).</li>
<li><strong>Who builds it</strong>Ultimate Horizons Property. The founder is a civil engineer with 20+ years of building experience.</li>
<li><strong>See before you pay</strong>A site walk or video call, monthly dated progress photos, and the building permit handed to your lawyer before you pay.</li>
<li><strong>When you get the keys</strong>Handover Q4 2028, with payments tied to building progress.</li>
</ul>
<a class="azura-invest-conv-link" href="/bali-property-investment/">Read the full buyer's guide</a>
</div></div>${END}`;

// Raoul 30.11.2026: the brochure mini-form repeated the enquiry form above; only the dated availability line stays.
const AVAILBOX = `<div class="azura-invest-conv azura-invest-conv-band azura-invest-conv-availband" id="azura-invest-avail"><div class="azura-invest-conv-inner">
<p class="azura-invest-conv-avail">${AVAIL}</p>
</div></div>${END}`;
const BROCHURE_HREF = `href="${BROCHURE_URL}" download="azura-brochure.pdf"`;

const ROI = `<div class="azura-invest-conv azura-invest-conv-roi" id="azura-invest-roi-numbers">
<p>Projected 12.1–18.1% p.a.</p>
<a class="azura-invest-conv-btn azura-invest-conv-btn--gold" href="${WA_NUMBERS}" target="_blank" rel="noopener">Send me the full numbers</a>
<small>Projections, not guarantees. ${REPLY}.</small>
</div>${END}`;

const PAYCTA = `<div class="azura-invest-conv azura-invest-conv-cta"><a class="azura-invest-conv-btn azura-invest-conv-btn--dark" href="${BOOK}" target="_blank" rel="noopener">Book a call</a><span class="azura-invest-conv-reply">A 30-minute video call about the payment plan</span></div>${END}`;

const CAPTION = `<div class="azura-invest-conv"><p class="azura-invest-conv-caption">Ayham Muhrez, founder, civil engineer, 1 min</p></div>${END}`;

const FOOTWA = `<div class="azura-invest-conv azura-invest-conv-cta" style="background:var(--az-dark)"><a class="azura-invest-conv-btn azura-invest-conv-btn--gold" href="${WA_HELLO}" target="_blank" rel="noopener">WhatsApp us</a><span class="azura-invest-conv-reply" style="color:#f5efe6">${REPLY}</span></div>${END}`;

const OFFICE = ' <span class="azura-invest-conv-office">Office in Mengwi (Badung); the villas are built in Tabanan.</span>';

function patchHome(html) {
  html = headInsert(html, 'id="azura-invest-conv-css"', CONV_CSS + '\n' + CONV_JS, 'home head');
  // Speed fix: hero film loads after the page (src moved to data-src, started by CONV_JS).
  html = subAll(html, 'data-azura-hero-video role="presentation" src="/assets/video/azura-hero-sunset-optimized.mp4"', 'data-azura-hero-video role="presentation" data-src="/assets/video/azura-hero-sunset-optimized.mp4"', 'hero video defer');

  // Item 2: the calculator runs without waiting for a tap, and shows its numbers before it runs.
  html = subAll(html, '<script type="rocketlazyloadscript">\n      const BG_URL =', '<script>\n      const BG_URL =', 'calculator de-lazy');
  html = subAll(html, '<span id="villa-price"></span>', '<span id="villa-price">USD 460,000</span>', 'calculator price');
  html = subAll(html, '<span id="ccy-label"></span>', '<span id="ccy-label">USD</span>', 'calculator currency');

  // Items 5 + 6: every brochure button downloads the current PDF.
  html = html.split('href="#azura-invest-brochure"').join(BROCHURE_HREF);
  html = subAll(html, 'href="#azura-invest-enquiry">\n\t\t\t\t\t\t<span class="elementor-button-content-wrapper">\n\t\t\t\t\t\t\t\t\t<span class="elementor-button-text"><div class="hero-dl-brochure">Ask for the <br /> brochure</div>',
    BROCHURE_HREF + '>\n\t\t\t\t\t\t<span class="elementor-button-content-wrapper">\n\t\t\t\t\t\t\t\t\t<span class="elementor-button-text"><div class="hero-dl-brochure">Download brochure</div>', 'hero brochure button');
  html = subAll(html, 'href="#azura-invest-enquiry">\n\t\t\t\t\t\t<span class="elementor-button-content-wrapper">\n\t\t\t\t\t\t\t\t\t<span class="elementor-button-text"><div class="hero-dl-brochure">Ask for the brochure</div>',
    BROCHURE_HREF + '>\n\t\t\t\t\t\t<span class="elementor-button-content-wrapper">\n\t\t\t\t\t\t\t\t\t<span class="elementor-button-text"><div class="hero-dl-brochure">Download brochure</div>', 'hero brochure button 2');
  html = subAll(html, 'href="#azura-invest-enquiry">\n\t\t\t\t\t\t<span class="elementor-button-content-wrapper">\n\t\t\t\t\t\t\t\t\t<span class="elementor-button-text">Ask for the brochure</span>',
    BROCHURE_HREF + '>\n\t\t\t\t\t\t<span class="elementor-button-content-wrapper">\n\t\t\t\t\t\t\t\t\t<span class="elementor-button-text">Download brochure</span>', 'body brochure buttons');

  // Item 8: proof strip under the hero.
  html = insertAfter(html, 'cf6720d', 'role="note"><span>From USD 460,000', PROOF, 'proof strip');
  // Items 7 + 5 + 13: "Is this safe?", then the brochure mini-form with the dated availability line.
  html = insertAfter(html, '8dd7359', 'id="azura-invest-safe"', SAFE + '\n' + AVAILBOX, 'safe + availability');
  // Raoul's four edits (30.11.2026) on pages patched before them.
  html = subAll(html, 'Is this safe?</h2>', 'Safe investment routes in Bali</h2>', 'safe heading');
  { const a = html.indexOf('<div class="azura-invest-conv azura-invest-conv-band" id="azura-invest-brochure">');
    if (a !== -1) { const b = html.indexOf(END, a); html = html.slice(0, a) + AVAILBOX + html.slice(b + END.length); } }
  // Item 2 fallback: the static projection and its WhatsApp button under the calculator.
  html = insertAfter(html, '49a1d52', 'id="azura-invest-roi-numbers"', ROI, 'roi numbers');
  html = subAll(html, '<p>Projected 12.1% p.a. (realistic) · 18.1% p.a. (optimistic)</p>', '<p>Projected 12.1–18.1% p.a.</p>', 'roi labels');
  // Item 6: payment -> Book a call.
  html = insertAfter(html, '8639f82', 'A 30-minute video call about the payment plan', PAYCTA, 'payment cta');
  // Item 10: founder video caption.
  html = insertAfter(html, '6203356', 'Ayham Muhrez, founder, civil engineer, 1 min', CAPTION, 'founder caption');
  // Items 6 + 14: footer -> WhatsApp us.
  if (!html.includes('azura-invest-conv-cta" style="background:var(--az-dark)"')) {
    const s = startOf(html, '466b779');
    if (s === -1) failures.push('footer whatsapp: 466b779 not found');
    else html = html.slice(0, s) + FOOTWA + '\n' + html.slice(s);
  }

  // Item 12: wording.
  html = subAll(html, 'Rooted in Piece', 'Rooted in Peace', 'Piece');
  html = subAll(html, 'villas units', 'villa units', 'villas units');
  html = subAll(html, '4,5 bath', '4.5 bath', '4,5 bath');
  html = subAll(html, 'Well<span class="monserrat-text">&#8211;</span>being', 'Wellbeing', 'Well-being');
  html = subAll(html, '© 2025 ULTIMATE HORIZONS PROPERTY', '© 2026 ULTIMATE HORIZONS PROPERTY', '© 2026');
  // Item 13 (home): the early-bird box still named the expired 21 August date.
  html = subAll(html, 'Only valid until <br class="spc" />21 August', 'Only valid for <br class="spc" />the next 2 villa units', 'home 21 August');
  if (!html.includes('Office in Mengwi')) html = subAll(html, 'Bali 80351\nBali, Indonesia', 'Bali 80351\nBali, Indonesia' + OFFICE, 'Mengwi/Tabanan');
  return html;
}

// ---------------------------------------------------------------------------
// Early-bird page
// ---------------------------------------------------------------------------
function patchEarly(html) {
  html = headInsert(html, 'id="azura-invest-conv-css"', CONV_CSS + '\n' + CONV_JS, 'early head');
  // The real numbers, shown at once (no count-up that WP Rocket never starts).
  for (const [to, shown] of [['69000', '69,000'], ['21.3', '21.3'], ['14.2', '14.2']]) {
    html = subAll(html, `data-to-value="${to}" data-from-value="0" data-delimiter=",">0</span>`,
      `data-to-value="${to}" data-from-value="${to}" data-delimiter=",">${shown}</span>`, `counter ${to}`);
  }
  // Item 13: the countdown ran out on 21 August; a dated availability line replaces it.
  html = replaceElement(html, '669204e', 'Offer valid for the next 2 villa units.',
    `<div class="azura-invest-conv azura-invest-conv-eb-avail"><p class="azura-invest-conv-avail">${AVAIL}</p><span class="azura-invest-conv-reply">Offer valid for the next 2 villa units.</span></div>${END}`, 'countdown');
  // The availability box sat in a container pinned to the screen bottom and floated over content.
  html = html.replace(/(data-id="6c57fc5"[^>]*?data-settings=")[^"]*"/, '$1{&quot;az_sticky_off&quot;:1}"');
  if (!html.includes('{&quot;az_sticky_off&quot;:1}')) throw new Error('6c57fc5 sticky off not applied');
  html = subAll(html, 'Key turn handover', 'Turnkey handover', 'Key turn');
  // Raoul 30.11.2026: no speculative scenario labels; the figures stay as they are.
  html = subAll(html, 'Optimistic Case', 'Upper projection', 'optimistic label');
  html = subAll(html, 'Realistic Case', 'Base projection', 'realistic label');
  html = subAll(html, 'villas ownership', 'villa ownership', 'villas ownership');
  html = subAll(html, '© 2025 ULTIMATE HORIZONS PROPERTY', '© 2026 ULTIMATE HORIZONS PROPERTY', 'early © 2026');
  if (!html.includes('Office in Mengwi')) html = subAll(html, 'Bali 80351<br />Bali, Indonesia', 'Bali 80351<br />Bali, Indonesia' + OFFICE, 'early Mengwi/Tabanan');
  return html;
}

let changed = 0;
for (const [file, fn] of [[HOME, patchHome], [EARLY, patchEarly]]) {
  const before = fs.readFileSync(file, 'utf8');
  const after = fn(before);
  if (after !== before) {
    changed++;
    if (!CHECK) fs.writeFileSync(file, after);
  }
}
if (CHECK && changed) failures.push(`${changed} page(s) still need the conversion pass — run scripts/conversion-pass.mjs`);
if (failures.length) {
  console.error('conversion-pass FAILED:\n  ' + failures.join('\n  '));
  process.exit(1);
}
console.log(CHECK ? 'OK — conversion pass is on both pages' : `Conversion pass applied (${changed} page(s) changed)`);
