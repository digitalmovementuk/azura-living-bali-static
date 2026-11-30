"""Prepare responsive hero media for the static WordPress export."""

import re
from pathlib import Path

from PIL import Image

HOME_POSTER = "/assets/images/azura-hero-poster.jpg"
EARLY_BIRD_PHOTO = "/wp-content/uploads/2025/07/4-fasad-belakang-scaled.jpg"
MOBILE = "(max-width:767px)"
DESKTOP = "(min-width:768px)"


def save_photo(output, source, suffix, width, quality, aspect=None):
    source_file = output / source.lstrip("/")
    target = source_file.with_name(f"{source_file.stem}{suffix}.webp")
    with Image.open(source_file) as original:
        photo = original.convert("RGB")
        if aspect:
            crop_width = min(photo.width, round(photo.height * aspect))
            left = (photo.width - crop_width) // 2
            photo = photo.crop((left, 0, left + crop_width, photo.height))
        if photo.width > width:
            height = round(photo.height * width / photo.width)
            photo = photo.resize((width, height), Image.Resampling.LANCZOS)
        photo.save(target, "WEBP", quality=quality, method=6)
    return "/" + target.relative_to(output).as_posix()


def viewport_preloads(html, desktop, mobile):
    # A phone can evaluate the desktop preload against its default 980px viewport
    # if the preload appears before the viewport declaration.
    viewport = re.search(r'<meta\b[^>]+\bname=["\']viewport["\'][^>]*>', html, re.I)
    if not viewport:
        raise ValueError("Hero preloads require a viewport meta tag")
    html = html[:viewport.start()] + html[viewport.end():]
    preloads = "".join(
        f'<link rel="preload" as="image" href="{photo}" media="{query}" fetchpriority="high">'
        for photo, query in ((mobile, MOBILE), (desktop, DESKTOP))
    )
    return re.sub(r"<meta charset[^>]*>", lambda match: match[0] + viewport[0] + preloads, html, count=1)


def prepare_heroes(output, page, html):
    if page not in ("", "early-bird/", "bali-property-investment/"):
        return html
    output = Path(output)
    html = re.sub(
        r'<link\b(?=[^>]*\brel=["\']preload["\'])(?=[^>]*\bhref=["\']'
        + re.escape(HOME_POSTER) + r'["\'])[^>]*>\s*',
        "",
        html,
    )
    if page == "bali-property-investment/":
        # This page inherits the home head. Its guide hero is text on a solid background.
        return html

    if page == "":
        desktop = save_photo(output, HOME_POSTER, "-desktop", 1440, 74)
        mobile = save_photo(output, HOME_POSTER, "-phone", 540, 75, aspect=0.5)
        poster_url = re.compile(r'url\(["\']?' + re.escape(HOME_POSTER) + r'["\']?\)')
        html, count = poster_url.subn("var(--azura-hero-photo)", html)
        if not count:
            raise ValueError("Home hero CSS no longer contains its poster")
        # The responsive CSS already paints the fallback beneath the ambient video.
        html = re.sub(
            r'(<video\b[^>]*\bdata-azura-hero-video\b[^>]*?)\s+poster=["\'][^"\']*["\']',
            r"\1",
            html,
        )
        # Safari can fetch the full below-the-fold film with preload=metadata.
        html = re.sub(
            r'(<video\b[^>]*\bdata-azura-founder-video\b[^>]*?\bpreload=)["\']metadata["\']',
            r'\1"none"',
            html,
        )
        background = ""
    else:
        desktop = save_photo(output, EARLY_BIRD_PHOTO, "-desktop", 1600, 78)
        mobile = save_photo(output, EARLY_BIRD_PHOTO, "-phone", 900, 75, aspect=0.8)
        early_bird_url = re.escape(EARLY_BIRD_PHOTO.removesuffix(".jpg")) + r"\.(?:jpg|webp)"
        rule = re.compile(
            r'([^{}]+)\{\s*--wpr-bg-[\w-]+:\s*url\(["\']?'
            + early_bird_url + r'["\']?\)'
        )
        selector = next(
            (
                match[1].strip()
                for style in re.finditer(r"<style\b[^>]*>(.*?)</style>", html, re.DOTALL)
                if (match := rule.search(style[1]))
            ),
            None,
        )
        if not selector:
            raise ValueError("Early-bird hero CSS no longer contains its background")
        # Select the image in CSS immediately instead of waiting for WP Rocket.
        background = selector + "{background-image:var(--azura-hero-photo)!important}"

    css = (
        f"<style id=\"azura-phone-photos\">:root{{--azura-hero-photo:url('{desktop}')}}"
        f"@media {MOBILE}{{:root{{--azura-hero-photo:url('{mobile}')}}}}"
        f"{background}</style>"
    )
    html = viewport_preloads(html, desktop, mobile)
    return html.replace("</head>", css + "</head>", 1)
