#!/usr/bin/env python3
"""Azura static site -> editable WordPress import package (v1.0.0, 30.11.2026).

Usage: python3 build.py <public-dir> <out-dir>
Writes <out-dir>/azura-import.zip (theme, add-on plugin, uploads, root files, pages.json)
and <out-dir>/report.json. Same block contract as the Kißelbach build:
containers -> core/group, text -> core/paragraph / core/heading, images -> core/image,
everything that must stay exactly as built (forms, booking, video, iframes, svg, scripts)
-> azura/embed "fixed piece" printed from a fragment file.
"""
import hashlib, json, os, re, sys, zipfile
from bs4 import BeautifulSoup, Comment, NavigableString, Tag, Doctype, Declaration, ProcessingInstruction

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = [  # slug, source file (relative to public/), order
    ("home", "index.html", 0),
    ("early-bird", "early-bird/index.html", 1),
    ("bali-property-investment", "bali-property-investment/index.html", 2),
]
ROOT_FILES = ["favicon.ico", "site.webmanifest", "google57d4d69de2ed0bd4.html"]
ROOT_DIRS = ["assets", "recovery"]
TEXT_EXT = {".css", ".js", ".json", ".html", ".htm", ".svg", ".webmanifest", ".txt", ".xml"}
FIXED = {"script", "style", "noscript", "svg", "form", "video", "iframe", "select", "textarea", "input",
         "audio", "canvas", "object", "embed", "template", "link", "meta", "map", "picture", "math"}
INLINE = {"span", "b", "strong", "em", "i", "br", "a", "small", "sup", "sub", "u", "mark", "s", "abbr",
          "time", "code", "del", "ins", "q", "cite", "bdi", "wbr"}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
WS = re.compile(r"[ \t\n\r\f]+")  # not \s: keeps no-break spaces

# ---------- path rewrite ----------
P1, P2 = "\x00AZM\x00", "\x01AZM\x01"
M1, M2 = "/wp-content/themes/azura/m", "\\/wp-content\\/themes\\/azura\\/m"
R_DOM = re.compile(r"(?:https?:)?//(?:www\.)?azuralivingbali\.com(/(?:wp-content/(?:plugins|cache|themes)|wp-includes)/)")
R_DOM_E = re.compile(r"(?:https?:)?\\/\\/(?:www\.)?azuralivingbali\.com(\\/(?:wp-content\\/(?:plugins|cache|themes)|wp-includes)\\/)")
R_REL = re.compile(r"(?<![\w\x00\x01.\\])(/(?:wp-content/(?:plugins|cache|themes)|wp-includes)/)")
R_REL_E = re.compile(r"(?<![\w\x00\x01.])(\\/(?:wp-content\\/(?:plugins|cache|themes)|wp-includes)\\/)")
# mixed form "/wp-content/plugins\/x\/" (first slash plain, rest escaped), e.g. elementorFrontendConfig urls.assets
R_REL_M = re.compile(r"(?<![\w\x00\x01.\\])(/(?:wp-content/(?:plugins|cache|themes)|wp-includes)\\/)")
R_UP = re.compile(r"(?:https?:)?//(?:www\.)?azuralivingbali\.com/wp-content/uploads/")
R_UP_E = re.compile(r"(?:https?:)?\\/\\/(?:www\.)?azuralivingbali\.com\\/wp-content\\/uploads\\/")
R_SITE = re.compile(r"https?://(?:www\.)?azuralivingbali\.com(?=/|[\"'\s#?]|$)")
R_SITE_E = re.compile(r"https?:\\/\\/(?:www\.)?azuralivingbali\.com(?=\\/|[\"'\s#?]|$)")


def rw(t, body=False):
    t = R_DOM.sub(lambda m: P1 + m.group(1), t)
    t = R_DOM_E.sub(lambda m: P2 + m.group(1), t)
    t = R_REL.sub(lambda m: P1 + m.group(1), t)
    t = R_REL_E.sub(lambda m: P2 + m.group(1), t)
    t = R_REL_M.sub(lambda m: P1 + m.group(1), t)
    if body:
        t = R_UP.sub("/wp-content/uploads/", t)
        t = R_UP_E.sub("\\/wp-content\\/uploads\\/", t)
        t = R_SITE.sub("", t)
        t = R_SITE_E.sub("", t)
    return t.replace(P1, M1).replace(P2, M2)


# ---------- block helpers ----------
def battrs(d):
    s = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    return s.replace("--", "\\u002d\\u002d").replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def esc_attr(v):
    return v.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def attrs_of(el, body=True):
    out = {}
    for k, v in el.attrs.items():
        if isinstance(v, list):
            v = " ".join(v)
        out[k] = rw(v if v is not None else "", body)
    return out


def attr_str(d):
    return "".join(f' {k}="{esc_attr(v)}"' if v != "" else f" {k}" for k, v in d.items())


class Ctx:
    def __init__(self):
        self.frags, self.stats, self.media, self.flags = {}, {}, set(), []

    def count(self, k):
        self.stats[k] = self.stats.get(k, 0) + 1


def is_phrasing(el):
    for d in el.descendants:
        if isinstance(d, Tag) and d.name not in INLINE:
            return False
    return True


def has_text(el):
    return bool(WS.sub("", el.get_text()))


def inner_html(el):
    parts = []
    for c in el.children:
        if isinstance(c, Comment):
            continue
        parts.append(c.decode(formatter="minimal") if isinstance(c, Tag) else c.output_ready(formatter="minimal"))
    return WS.sub(" ", "".join(parts)).strip()


def embed(ctx, html, label):
    html = rw(html, True)
    h = hashlib.sha1(html.encode()).hexdigest()[:16]
    ctx.frags[h] = html
    ctx.count("embed")
    return f'<!-- wp:azura/embed {battrs({"ref": h, "label": label})} /-->'


def label_for(el, html):
    n = el.name
    m = re.search(r"leadconnectorhq\.com/widget/form/([A-Za-z0-9]+)", html)
    if m:
        return f"GoHighLevel form {m.group(1)}"
    if "widget/bookings/" in html:
        return "Booking calendar"
    if n == "iframe" or n == "noscript":
        if "recovery/maps" in html:
            return "Map background"
        if "recovery/silk" in html:
            return "Background"
        return "Embedded frame"
    if n == "svg":
        return "Icon"
    if n == "form":
        return "Brochure form" if "elementor-form" in (" ".join(el.get("class", [])) if isinstance(el.get("class"), list) else el.get("class", "")) else "Form"
    if n == "video":
        return "Video"
    if n == "style":
        return "Style"
    return "Code"


def convert_children(ctx, el):
    out, kids = [], [c for c in el.children if not isinstance(c, (Comment, Doctype, Declaration, ProcessingInstruction))]
    i = 0
    while i < len(kids):
        c = kids[i]
        if isinstance(c, Tag):
            nxt = None
            j = i + 1
            while j < len(kids) and isinstance(kids[j], NavigableString) and not WS.sub("", str(kids[j])):
                j += 1
            if j < len(kids) and isinstance(kids[j], Tag) and kids[j].name == "noscript":
                nxt = kids[j]
            if c.name == "img" and nxt is not None and nxt.find("img"):
                out.append(convert(ctx, c)); i = j + 1; ctx.count("noscript-img-dropped"); continue
            if c.name == "iframe" and nxt is not None and nxt.find("iframe"):
                html = c.decode() + nxt.decode()
                out.append(embed(ctx, html, label_for(c, html))); i = j + 1; continue
            out.append(convert(ctx, c))
        else:
            t = WS.sub(" ", c.output_ready(formatter="minimal")).strip()
            if t:
                ctx.count("loose-text")
                out.append(f'<!-- wp:paragraph {battrs({"azEl": {"t": "", "a": {}}})} -->\n<p>{t}</p>\n<!-- /wp:paragraph -->')
        i += 1
    return out


def convert(ctx, el):
    n = el.name
    a = attrs_of(el)
    for k, v in a.items():
        if k.startswith("on") or re.match(r"\s*javascript:", v, re.I):
            ctx.flags.append(f"{n}[{k}]")
    if n in FIXED:
        html = el.decode()
        return embed(ctx, html, label_for(el, html))
    if n == "img":
        for k in ("src", "srcset", "sizes"):
            lk = "data-lazy-" + k
            if lk in a:
                a[k] = a.pop(lk)
        if el.get("data-lazy-src") is not None:
            a["loading"] = "lazy"
            a.pop("data-ll-status", None)
            cls = [x for x in a.get("class", "").split() if x not in ("rocket-lazyload", "lazyloaded", "entered")]
            if cls:
                a["class"] = " ".join(cls)
            else:
                a.pop("class", None)
        src, alt = a.get("src", ""), a.get("alt", "")
        m = re.match(r"/wp-content/uploads/(.+)$", src)
        if m:
            ctx.media.add(m.group(1).split("?")[0])
        ctx.count("image")
        return (f'<!-- wp:image {battrs({"azEl": {"t": "img", "a": a}})} -->\n'
                f'<figure class="wp-block-image"><img src="{esc_attr(src)}" alt="{esc_attr(alt)}"/></figure>\n<!-- /wp:image -->')
    if is_phrasing(el) and has_text(el) and n not in INLINE - {"a", "span", "b", "strong", "em", "i", "small", "time", "q", "cite", "mark", "u", "s", "abbr", "code", "sup", "sub", "del", "ins", "bdi"} | {"br", "wbr"}:
        inner = rw(inner_html(el), True)
        if n in HEADINGS:
            lvl = int(n[1])
            ba = {"azEl": {"t": n, "a": a}}
            if lvl != 2:
                ba = {"level": lvl, **ba}
            ctx.count("heading")
            return f'<!-- wp:heading {battrs(ba)} -->\n<{n} class="wp-block-heading">{inner}</{n}>\n<!-- /wp:heading -->'
        ctx.count("paragraph")
        return f'<!-- wp:paragraph {battrs({"azEl": {"t": n, "a": a}})} -->\n<p>{inner}</p>\n<!-- /wp:paragraph -->'
    ctx.count("group")
    inner = "\n\n".join(convert_children(ctx, el))
    return f'<!-- wp:group {battrs({"azEl": {"t": n, "a": a}})} -->\n<div class="wp-block-group">{inner}</div>\n<!-- /wp:group -->'


def convert_page(ctx, raw):
    head = re.search(r"<head\b[^>]*>(.*?)</head>", raw, re.S | re.I).group(1)
    head = re.sub(r"<meta\s+name=[\"']robots[\"'][^>]*>\s*", "", head, flags=re.I)
    soup = BeautifulSoup(raw, "html.parser", multi_valued_attributes=None)
    body = soup.body
    kids = [c for c in body.children if not isinstance(c, Comment)]
    last = max(i for i, c in enumerate(kids) if isinstance(c, Tag) and c.name != "script")
    foot = "".join(c.decode() if isinstance(c, Tag) else str(c) for c in kids[last + 1:]).strip()
    for c in kids[last + 1:]:
        c.extract()
    blocks = convert_children(ctx, body)
    title = soup.title.get_text().strip() if soup.title else ""
    return {
        "head": rw(head.strip()) + "\n",
        "foot": rw(foot, True) + "\n",
        "meta": {"html": attr_str(attrs_of(soup.html, False)).strip(), "body": attr_str(attrs_of(body)).strip()},
        "content": "\n\n".join(blocks),
        "title": title,
    }


def add_tree(z, src, arc, rewrite=True):
    n = 0
    for root, dirs, files in os.walk(src):
        dirs.sort()
        for f in sorted(files):
            if f == ".DS_Store":
                continue
            p = os.path.join(root, f)
            a = os.path.join(arc, os.path.relpath(p, src))
            add_file(z, p, a, rewrite)
            n += 1
    return n


def add_file(z, p, a, rewrite=True):
    if rewrite and os.path.splitext(p)[1].lower() in TEXT_EXT:
        with open(p, encoding="utf-8", errors="surrogateescape") as fh:
            t = fh.read()
        z.writestr(a, rw(t, True).encode("utf-8", errors="surrogateescape"))
    else:
        z.write(p, a)


def main():
    pub, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    ctx, pages, report = Ctx(), [], {"pages": {}}
    for slug, rel, order in PAGES:
        with open(os.path.join(pub, rel), encoding="utf-8") as fh:
            raw = fh.read()
        before = dict(ctx.stats)
        r = convert_page(ctx, raw)
        r["slug"], r["order"] = slug, order
        pages.append(r)
        report["pages"][slug] = {k: ctx.stats.get(k, 0) - before.get(k, 0) for k in ctx.stats}
        report["pages"][slug]["content_bytes"] = len(r["content"])
    zp = os.path.join(out, "azura-import.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        T = "wp-content/themes/azura"
        add_tree(z, os.path.join(HERE, "theme", "azura"), T, rewrite=False)
        for r in pages:
            z.writestr(f"{T}/pages/{r['slug']}/head.html", r["head"])
            z.writestr(f"{T}/pages/{r['slug']}/foot.html", r["foot"])
            z.writestr(f"{T}/pages/{r['slug']}/page.json", json.dumps(r["meta"], ensure_ascii=False))
        files = 0
        for sub in ("plugins", "cache", "themes"):
            d = os.path.join(pub, "wp-content", sub)
            if os.path.isdir(d):
                files += add_tree(z, d, f"{T}/m/wp-content/{sub}")
        if os.path.isdir(os.path.join(pub, "wp-includes")):
            files += add_tree(z, os.path.join(pub, "wp-includes"), f"{T}/m/wp-includes")
        P = "wp-content/plugins/azura-addon"
        add_tree(z, os.path.join(HERE, "plugin", "azura-addon"), P, rewrite=False)
        for h, html in sorted(ctx.frags.items()):
            z.writestr(f"{P}/fragments/{h}.html", html)
        files += add_tree(z, os.path.join(pub, "wp-content", "uploads"), "wp-content/uploads")
        for d in ROOT_DIRS:
            files += add_tree(z, os.path.join(pub, d), d)
        for f in ROOT_FILES:
            add_file(z, os.path.join(pub, f), f, rewrite=(f == "site.webmanifest"))
        z.writestr("wp-content/azura-import/pages.json", json.dumps(
            [{"slug": r["slug"], "title": r["title"], "content": r["content"], "order": r["order"]} for r in pages], ensure_ascii=False))
        z.writestr("wp-content/azura-import/media.json", json.dumps(sorted(ctx.media)))
    report.update(fragments=len(ctx.frags), media=len(ctx.media), flags=sorted(set(ctx.flags)),
                  mirrored_and_upload_files=files, zip_mb=round(os.path.getsize(zp) / 1e6, 1))
    with open(os.path.join(out, "report.json"), "w") as fh:
        json.dump(report, fh, indent=1)
    for r in pages:  # local copies for review
        with open(os.path.join(out, f"{r['slug']}.blocks.html"), "w") as fh:
            fh.write(r["content"])
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
