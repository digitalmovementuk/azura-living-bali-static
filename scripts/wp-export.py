#!/usr/bin/env python3
"""Export the WordPress staging site as static files for azuralivingbali.com (GitHub Pages).

usage: python3 scripts/wp-export.py [--capture assets.json] [--out wordpress/export-dist]

1. Starts from a copy of public/ so every address that works today keeps working
   (CNAME, robots.txt, sitemap.xml, Google verification file, favicons, old assets).
2. Fetches the three WordPress pages (home, early-bird, bali-property-investment) fresh.
3. Downloads every same-host file the pages use: found in the HTML/CSS, plus the list
   recorded by scripts/wp-export-capture.cjs (files a real browser only asks for at runtime).
4. Rewrites the staging address to https://azuralivingbali.com and strips the WordPress-only
   head tags (noindex, REST/oEmbed/RSD/feed links, generator, shortlink).
5. Speed pass on the copied pages (see speed()).
6. Gates: handover dates (Q4 2028), analytics, no staging address, no noindex.
"""
import json, os, re, shutil, subprocess, sys, time, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGING = 'https://happy-lemonchiffon-kudu-60.hostingersite.com'
LIVE = 'https://azuralivingbali.com'
PAGES = ['', 'early-bird/', 'bali-property-investment/']
GA4 = 'G-Q8P7PZWE38'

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
    t = speed(clean(t), p)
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

# 5c. phones get phone-sized hero photos (desktop files and markup unchanged)
PHONE = [  # (photo, crop width:height, max width, pages)
    ('/wp-content/uploads/2025/07/4-fasad-belakang-scaled.webp', 0.8, 1080, ['early-bird/']),   # early-bird background (phone largest paint)
    ('/assets/images/azura-hero-poster.jpg', 0.5, 1080, ['', 'bali-property-investment/']),   # home + guide hero behind the video
]
MQ = '(max-width:767px)'
def phone_copy(rel, aspect, width):
    src = os.path.join(OUT, rel.lstrip('/'))
    im = Image.open(src).convert('RGB'); W, H = im.size
    cw = min(W, round(H * aspect)); x = (W - cw) // 2
    im = im.crop((x, 0, x + cw, H))
    if cw > width: im = im.resize((width, round(H * width / cw)), Image.LANCZOS)
    dst = re.sub(r'\.\w+$', '-phone.webp', src); im.save(dst, 'WEBP', quality=80, method=6)
    return '/' + os.path.relpath(dst, OUT)
phones = {rel: (phone_copy(rel, a, w), pg) for rel, a, w, pg in PHONE if os.path.exists(os.path.join(OUT, rel.lstrip('/')))}
def imp(body):  # every declaration !important so late WordPress/WP Rocket styles cannot undo it
    return ';'.join(d if '!important' in d or not d.strip() else d + '!important' for d in body.split(';'))
n_phone = 0
for p in html:
    fp = os.path.join(OUT, p, 'index.html'); t = open(fp, encoding='utf-8').read(); o = t
    rules, pre = [], []
    for rel, (ph, pg) in phones.items():
        if p not in pg: continue
        for m in re.finditer(r'url\([\'"]?' + re.escape(rel) + r'[\'"]?\)', t):
            lb = t.rfind('{', 0, m.start()); rb = t.find('}', m.end())
            if lb < 0 or rb < 0 or '}' in t[lb:m.start()] or '<' in t[lb:rb]: continue   # not inside a CSS rule
            cut = t.rfind('}', 0, lb); st = t.rfind('<style', 0, lb)
            if st > cut: cut = t.find('>', st)
            sel = t[cut + 1:lb].strip()
            if sel and '<' not in sel and not sel.startswith('@'):
                body = imp(t[lb + 1:rb].replace(rel, ph))
                if '--wpr-bg-' in body: body = body.rstrip(';') + f";background-image:url('{ph}')!important"   # WP Rocket waits for a script; phones show it at once
                rules.append(sel + '{' + body + '}')
        if any(ph in r for r in rules):
            pre.append(f'<link rel="preload" as="image" href="{ph}" media="{MQ}" fetchpriority="high">')
            # an existing desktop preload of the same photo now only runs on bigger screens
            t = re.sub(r'(<link rel="preload" as="image" href="' + re.escape(rel) + r'")(?![^>]*media=)', r'\1 media="(min-width:768px)"', t)
    if rules:
        css = '<style id="azura-phone-photos">@media ' + MQ + '{' + ''.join(dict.fromkeys(rules)) + '}</style>'
        t = t.replace('</head>', ''.join(pre) + css + '</head>', 1)
        # put the phone preload early, before the big style sheets
        t = t.replace(''.join(pre), '', 1); t = re.sub(r'(<meta charset[^>]*>)', lambda m: m.group(1) + ''.join(pre), t, count=1)
    if t != o: open(fp, 'w', encoding='utf-8').write(t); n_phone += 1
print(f'phone photos: {len(phones)} files, {n_phone} pages')

# 6. gates
errors = []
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
    if name in ('home', 'early-bird/') and 'azura-phone-photos' not in t: errors.append(f'{name}: phone photo missing')
for c in ['CNAME', 'robots.txt', 'sitemap.xml', '.nojekyll']:
    if not os.path.exists(os.path.join(OUT, c)): errors.append(f'{c} missing')
if open(os.path.join(OUT, 'CNAME')).read().strip() != 'azuralivingbali.com': errors.append('CNAME wrong')

print(f'files fetched: {len(done)}, failed: {len(failed)}')
for f in failed[:20]: print('  fail', f)
if errors:
    print('GATE FAIL:'); [print('  ' + e) for e in errors]; sys.exit(1)
print('GATES PASS ->', OUT)
