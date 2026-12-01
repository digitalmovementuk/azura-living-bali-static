"""Scope the motion layer to the two public pages and retire their older scroll handlers."""

import re
from pathlib import Path
from sys import argv

from azura_ctas import BOOKING, WHATSAPP

ASSETS = '<link rel="stylesheet" href="/assets/css/azura-motion.css"><script defer src="/assets/js/azura-motion.js"></script>'
SCRIPT = re.compile(r'<script\b(?P<attrs>[^>]*)>(?P<body>.*?)</script>', re.I | re.S)

# The card sits beside the desktop headline and follows the hero on phones.
# Run directly after the hero so the mobile layout is ready before the deferred scripts.
MOBILE_ENQUIRY = """<script id="azura-mobile-enquiry">
(() => {
  const form = document.getElementById('azura-invest-enquiry');
  const hero = form?.closest('.elementor-element-cf6720d');
  if (!hero) return;
  const phone = matchMedia('(max-width: 767px)');
  const slot = document.createElement('span');
  slot.className = 'azura-enquiry-slot';
  slot.hidden = true;
  form.before(slot);
  const band = document.createElement('div');
  band.className = 'azura-enquiry-band';
  function place() {
    if (phone.matches) {
      hero.after(band);
      if (form.parentElement !== band) band.append(form);
    } else if (form.parentElement === band) {
      slot.after(form);
      band.remove();
    }
  }
  place();
  phone.addEventListener('change', place);
})();
</script>"""

FOOTER_ACTIONS = """<div class="azura-footer-body">
  <h2>Book a Discovery Call</h2>
  <p>{availability}</p>
  <div class="azura-footer-actions">
    <a class="azura-footer-primary" href="{booking}" target="_blank" rel="noopener">Choose a time with Ayham</a>
    <a class="azura-footer-secondary" href="{whatsapp}" target="_blank" rel="noopener">WhatsApp Azura</a>
  </div>
</div>"""


def div_bounds(html, attribute, value):
    opening = re.search(
        r"""<div\b(?=[^>]*\b""" + attribute + r"""=["']""" + re.escape(value) + r"""["'])[^>]*>""",
        html,
    )
    if not opening:
        return None
    depth = 1
    for tag in re.finditer(r'<div\b[^>]*>|</div\s*>', html[opening.end():], re.I):
        depth += -1 if tag[0].startswith('</') else 1
        if depth == 0:
            return opening.start(), opening.end(), opening.end() + tag.start(), opening.end() + tag.end()
    return None


def clean_layout(html):
    # These two desktop/tablet variants float inside the amenities and payment content.
    for widget in ('5552c20', '9fb1f82'):
        bounds = div_bounds(html, 'data-id', widget)
        if bounds:
            start, _, _, end = bounds
            html = html[:start] + html[end:]
    footer = div_bounds(html, 'id', 'book')
    if footer:
        _, content_start, content_end, _ = footer
        availability = re.search(
            r'(\d+)\s+of\s+(\d+)\s+villas\s+(?:left|available)',
            html[content_start:content_end],
            re.I,
        )
        if availability:
            actions = FOOTER_ACTIONS.format(
                availability=f'{availability[1]} of {availability[2]} villas available.',
                booking=BOOKING,
                whatsapp=WHATSAPP,
            )
            html = html[:content_start] + actions + html[content_end:]
    return html

def polish(html):
    if '/assets/js/azura-motion.js' in html:
        return html

    def remove_legacy(match):
        attrs = match['attrs']
        body = match['body']
        if any(key in attrs for key in ('azura-runtime-polish', 'azura-menu-scroll-lock', 'azura-invest-ui', 'azura-tailwind-loader',
                                        'lenis@0.2.28', 'azura-performance/video.js')):
            return ''
        if any(key in body for key in ('const targetKey = this.getAttribute(\'data-target\')', 'function smoothScrollTo(targetY',
                                        'const stepsWrapper = document.getElementById("stepsWrapper")',
                                        'const stepperContainer = document.querySelector(".stepper-container-desktop")')):
            return ''
        if 'azura-invest-conv-js' in attrs:
            # The new module owns media playback. Keep the existing floating CTA and lazy asset trigger.
            body = re.sub(r'  // Speed fix[^\n]*\n  var startHero=.*?\n  if\(document\.readyState===\'complete\'\)setTimeout\(startHero,[^\n]+\n',
                          '', body, flags=re.S)
            return '<script' + attrs + '>' + body + '</script>'
        return match[0]

    html = clean_layout(SCRIPT.sub(remove_legacy, html))
    html = re.sub(
        r'(<p\b[^>]*id="azura-invest-enquiry-title"[^>]*>)Book a discovery call(</p>)',
        r'\1Talk to an advisor\2',
        html,
        count=1,
    )
    assets = ASSETS
    if 'id="annual-ROI"' in html:
        assets += '<link rel="stylesheet" href="/assets/css/azura-calculator.css">'
    html = html.replace('</head>', assets + '\n</head>', 1)
    if 'id="azura-invest-enquiry"' in html:
        marker = re.search(r'<div\b[^>]*class="[^"]*\bazura-invest-conv-proof\b[^"]*"[^>]*>', html)
        if marker:
            html = html[:marker.start()] + MOBILE_ENQUIRY + '\n' + html[marker.start():]
    return html

if __name__ == '__main__':
    paths = [Path(name) for name in argv[1:]]
    for file in paths:
        original = file.read_text()
        updated = polish(original)
        if original != updated:
            file.write_text(updated)
