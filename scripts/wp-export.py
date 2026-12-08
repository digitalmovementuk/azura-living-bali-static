#!/usr/bin/env python3
"""Export the WordPress staging site as static files for azuralivingbali.com (GitHub Pages).

usage: python3 scripts/wp-export.py [--capture assets.json] [--out wordpress/export-dist]

1. Starts from a copy of public/ so every address that works today keeps working
   (CNAME, robots.txt, sitemap.xml, Google verification file, favicons, old assets).
2. Fetches the published WordPress pages (home and bali-property-investment) fresh.
3. Downloads every same-host file the pages use: found in the HTML/CSS, plus the list
   recorded by scripts/wp-export-capture.cjs (files a real browser only asks for at runtime).
4. Rewrites the staging address to https://azuralivingbali.com and strips the WordPress-only
   head tags (noindex, REST/oEmbed/RSD/feed links, generator, shortlink).
5. Speed pass on the copied pages (see speed()).
6. Gates: handover dates (Q4 2028), analytics, no staging address, no noindex.
"""
import json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.parse
from html import unescape

from wp_export_heroes import prepare_heroes
from wp_export_motion import polish
from azura_ctas import update as update_ctas
from azura_footer import update as update_footer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGING = 'https://happy-lemonchiffon-kudu-60.hostingersite.com'
LIVE = 'https://azuralivingbali.com'
PAGES = ['', 'bali-property-investment/']
GA4 = 'G-Q8P7PZWE38'
RETIRED_COPY = re.compile(
    r'\bfully[\s\-–—]+furnished\b|\bearly[\s\-–—]+(?:bird(?!-bali-villa)|investor)\b'
    r'|\$(?:69,000|391,000)\b',
    re.I,
)
BROCHURE_PATH = re.compile(r'\bhref=["\'](/wp-content/uploads/\d{4}/\d{2}/azura-brochure(?:-\d+)?\.pdf)["\']')

args = sys.argv[1:]
def opt(name, default):
    return args[args.index(name) + 1] if name in args else default
OUT = os.path.join(ROOT, opt('--out', 'wordpress/export-dist'))
CAPTURE = opt('--capture', None)

host = urllib.parse.urlparse(STAGING).netloc
UA = {'User-Agent': 'Mozilla/5.0 (static-export)'}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            if attempt == 2: raise
            time.sleep(2)

# 1. base = current public/
if os.path.exists(OUT): shutil.rmtree(OUT)
shutil.copytree(os.path.join(ROOT, 'public'), OUT)
open(os.path.join(OUT, '.nojekyll'), 'w').close()

# 2. pages
html = {}
nc = str(int(time.time()))
for p in PAGES:
    html[p] = get(f'{STAGING}/{p}?nc={nc}').decode('utf-8')

# 3. same-host files
host_re = re.compile(r'(?:https?:)?(?:\\?/){2}' + re.escape(host).replace('\\.', r'\.') + r'((?:\\?/)[^\s"\'<>()\\]*(?:\\/[^\s"\'<>()\\]*)*)')
path_re = re.compile(r'["\'(\s,](\\?/wp-(?:content|includes)\\?/[^\s"\'<>()?#,]+)')
def paths_in(text):
    found = set()
    for m in host_re.finditer(text):
        found.add(m.group(1).replace('\\/', '/').split('?')[0].split('#')[0])
    for m in path_re.finditer(text):
        found.add(m.group(1).replace('\\/', '/'))
    return {urllib.parse.unquote(x) for x in found
            if x.startswith('/wp-') and not x.endswith('/') and '*' not in x and '\\' not in x}

todo = set()
for t in html.values(): todo |= paths_in(t)
if CAPTURE:
    todo |= {p for p in json.load(open(CAPTURE)) if p.startswith('/wp-')}
done, failed = set(), []
while todo:
    p = todo.pop()
    if p in done: continue
    done.add(p)
    dest = os.path.join(OUT, p.lstrip('/'))
    try:
        data = get(STAGING + urllib.parse.quote(p))
    except Exception as e:
        failed.append(f'{p}: {e}'); continue
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if p.endswith('.css'):
        css = data.decode('utf-8', 'replace')
        base = os.path.dirname(p)
        for u in re.findall(r'url\(\s*["\']?([^"\')]+)', css):
            if u.startswith('data:') or u.startswith('#'): continue
            if u.startswith('http') or u.startswith('//'):
                if host not in u: continue
                q = urllib.parse.urlparse(u if u.startswith('http') else 'https:' + u).path
            elif u.startswith('/'):
                q = u
            else:
                q = os.path.normpath(os.path.join(base, u.split('?')[0].split('#')[0]))
            q = urllib.parse.unquote(q.split('?')[0].split('#')[0])
            if q.startswith('/wp-') and '*' not in q and not q.endswith('/') and q not in done: todo.add(q)
        css = css.replace(STAGING, LIVE).replace('//' + host, '//azuralivingbali.com')
        data = css.encode('utf-8')
    elif p.endswith('.js'):
        js = data.decode('utf-8', 'replace')
        if host in js:
            js = js.replace(STAGING, LIVE).replace(STAGING.replace('/', '\\/'), LIVE.replace('/', '\\/'))
            data = js.encode('utf-8')
    open(dest, 'wb').write(data)

# 4. rewrite + strip
STRIP = [
    r'<meta name=["\']robots["\'][^>]*noindex[^>]*>\s*',
    r'<link rel=["\']https://api\.w\.org/["\'][^>]*>\s*',
    r'<link rel=["\']EditURI["\'][^>]*>\s*',
    r'<link rel=["\']shortlink["\'][^>]*>\s*',
    r'<link rel=["\']alternate["\'][^>]*(?:oembed|application/json|rss\+xml)[^>]*>\s*',
    r'<meta name=["\']generator["\'][^>]*>\s*',
]
def clean(t):
    t = t.replace(STAGING, LIVE).replace(STAGING.replace('/', '\\/'), LIVE.replace('/', '\\/'))
    t = t.replace('//' + host, '//azuralivingbali.com')
    for s in STRIP: t = re.sub(s, '', t, flags=re.I)
    return t

# 5. speed pass (export only; WordPress keeps its own markup)
def speed(t, page):
    # Hero image: preload it and fetch it first; the first image is never lazy.
    imgs = list(re.finditer(r'<img\b[^>]*>', t))
    first = True
    def fix(m):
        nonlocal first
        tag = m.group(0)
        if first:
            first = False
            tag = re.sub(r'\sloading=["\']lazy["\']', '', tag)
            if 'fetchpriority' not in tag: tag = tag.replace('<img', '<img fetchpriority="high"', 1)
            return tag
        if 'loading=' not in tag: tag = tag.replace('<img', '<img loading="lazy" decoding="async"', 1)
        return tag
    t = re.sub(r'<img\b[^>]*>', fix, t)
    # Third-party iframes (GoHighLevel forms + booking) load lazily: they stay below the first screen.
    t = re.sub(r'<iframe\b(?![^>]*\bloading=)', '<iframe loading="lazy"', t)
    return t

for p, t in html.items():
    t = polish(update_ctas(speed(clean(t), p)))
    t = update_footer(t, '/' + p)
    dest = os.path.join(OUT, p, 'index.html')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'w', encoding='utf-8').write(t)

# 5b. big WordPress photos -> WebP copies (same pixels, ~70-90% smaller); pages and styles point to the copy
from PIL import Image
up = os.path.join(OUT, 'wp-content', 'uploads')
swaps = {}
for dp, _, fs in os.walk(up):
    for f in fs:
        src = os.path.join(dp, f)
        if not re.search(r'\.(jpe?g|png)$', f, re.I) or os.path.getsize(src) < 150_000: continue
        dst = re.sub(r'\.(jpe?g|png)$', '.webp', src, flags=re.I)
        try:
            im = Image.open(src)
            if im.mode not in ('RGB', 'RGBA'): im = im.convert('RGBA' if 'A' in im.getbands() or 'transparency' in im.info else 'RGB')
            im.save(dst, 'WEBP', quality=82, method=6)
        except Exception as e:
            print('webp skip', f, e); continue
        if os.path.getsize(dst) < os.path.getsize(src) * 0.9:
            rel = '/' + os.path.relpath(src, OUT)
            swaps[rel] = '/' + os.path.relpath(dst, OUT)
        else:
            os.remove(dst)
names = {}
for a in swaps: names.setdefault(os.path.basename(a), []).append(a)
def webp(t):
    for a, b in swaps.items():
        name = os.path.basename(a)
        if len(names[name]) == 1:   # unique file name: swap it however WordPress escaped the folder part
            t = re.sub(r'(?<=/)' + re.escape(name) + r'(?![\w.-])', os.path.basename(b), t)
        else:
            t = t.replace(a, b).replace(a.replace('/', '\\/'), b.replace('/', '\\/'))
    return t
targets = [os.path.join(OUT, p, 'index.html') for p in html]
for dp, _, fs in os.walk(os.path.join(OUT, 'wp-content')):
    targets += [os.path.join(dp, f) for f in fs if f.endswith(('.css', '.js'))]
for fp in targets:
    t = open(fp, encoding='utf-8', errors='surrogateescape').read()
    n = webp(t)
    if n != t: open(fp, 'w', encoding='utf-8', errors='surrogateescape').write(n)
print(f'webp copies: {len(swaps)}')

# 5c. Preload only the hero image that the current page and screen size use.
for p in PAGES:
    fp = os.path.join(OUT, p, 'index.html')
    with open(fp, encoding='utf-8') as page_file:
        original = page_file.read()
    # An export from the performance plugin already includes the responsive markup and its assets.
    if 'name="azura-performance"' in original:
        continue
    optimized = prepare_heroes(OUT, p, original)
    if optimized != original:
        with open(fp, 'w', encoding='utf-8') as page_file:
            page_file.write(optimized)

# 6. gates
errors = []
brochure_paths = set()
home = open(os.path.join(OUT, 'index.html'), encoding='utf-8').read()
pub = open(os.path.join(ROOT, 'public', 'index.html'), encoding='utf-8').read()
q4 = lambda s: len(re.findall(r'Q4 2028|late 2028|fourth quarter of 2028', s))
if q4(home) != q4(pub): errors.append(f'Q4 2028 wording {q4(home)} vs live build {q4(pub)}')
if re.search(r'Q1 2028|Q1 2027|early 2028', home): errors.append('stale handover date on home')
for p in PAGES:
    t = open(os.path.join(OUT, p, 'index.html'), encoding='utf-8').read()
    name = p or 'home'
    if host in t: errors.append(f'{name}: staging address left')
    if re.search(r'noindex', t, re.I): errors.append(f'{name}: noindex left')
    if GA4 not in t: errors.append(f'{name}: GA4 missing')
    if 'wa.me' not in t: errors.append(f'{name}: WhatsApp link missing')
    if name == 'home' and 'azura-phone-photos' not in t: errors.append(f'{name}: phone photo missing')
    if RETIRED_COPY.search(re.sub(r'<[^>]*>', ' ', unescape(t))) or re.search(
        r"""(?:href|content)=['"][^'"]*/early-bird(?:[/#?]|['"])""", t, re.I
    ):
        errors.append(f'{name}: retired offer or furnishing claim found')
    downloads = {
        match[1]
        for anchor in re.finditer(r'<a\b[^>]*\bdownload=["\']azura-brochure\.pdf["\'][^>]*>', t, re.I)
        if (match := BROCHURE_PATH.search(anchor[0]))
    }
    if len(downloads) != 1:
        errors.append(f'{name}: expected one current brochure download URL')
    brochure_paths.update(downloads)
    for path in sorted(paths_in(t)):
        if path.startswith('/wp-content/plugins/azura-performance/') and not os.path.isfile(os.path.join(OUT, path.lstrip('/'))):
            errors.append(f'{name}: performance asset missing: {path}')
for c in ['CNAME', 'robots.txt', 'sitemap.xml', '.nojekyll']:
    if not os.path.exists(os.path.join(OUT, c)): errors.append(f'{c} missing')
if open(os.path.join(OUT, 'CNAME')).read().strip() != 'azuralivingbali.com': errors.append('CNAME wrong')
if len(brochure_paths) > 1:
    errors.append('Published pages use different brochure files')
for path in brochure_paths:
    pdf = os.path.join(OUT, path.lstrip('/'))
    if not os.path.isfile(pdf) or open(pdf, 'rb').read(5) != b'%PDF-':
        errors.append(f'Brochure missing or invalid: {path}')

print(f'files fetched: {len(done)}, failed: {len(failed)}')
for f in failed[:20]: print('  fail', f)
if errors:
    print('GATE FAIL:'); [print('  ' + e) for e in errors]; sys.exit(1)
print('GATES PASS ->', OUT)
