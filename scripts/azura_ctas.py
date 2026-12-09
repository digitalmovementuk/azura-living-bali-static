"""Keep the brochure, WordPress export and launch assets on the verified contact routes."""
import re

BOOKING = 'https://calendar.app.google/QbmsJvrpmma7gYuN8'
OLD_BOOKING = 'https://api.leadconnectorhq.com/widget/bookings/azura-discovery-call'
WHATSAPP = 'https://wa.me/6282322846087'
EMAIL = 'info@azuraboutiquevillas.com'
PHONE = 'tel:+6282322846087'
PHONE_DISPLAY = '+62 823-2284-6087'

# Contact icons, 09.12.2026 (Raoul): the email address gets the envelope, in
# the top bar and in the footer; every WhatsApp link with an icon gets the
# WhatsApp mark. The staging site still sends the older top bar, where the
# WhatsApp link carried the envelope, so the export rebuilds that bar from
# these constants every time.
_SVG = '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24"><path d="{}"></path></svg>'
ICON_PHONE = _SVG.format('M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z')
ICON_MAIL = _SVG.format('M4 5h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2zm0 2v.5l8 5 8-5V7H4zm16 2.85-7.47 4.67a1 1 0 0 1-1.06 0L4 9.85V17h16V9.85z')
ICON_WHATSAPP = _SVG.format(
    'M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 0 1-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 0 1-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 0 1 2.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0 0 12.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 0 0 5.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 0 0-3.48-8.413Z')

TOPCONTACT = (
    '<div class="azura-invest-topcontact">'
    f'<a class="azura-invest-topcontact__link" href="{PHONE}" aria-label="Call Azura Living Bali on {PHONE_DISPLAY}">{ICON_PHONE}<span>{PHONE_DISPLAY}</span></a>'
    f'<a class="azura-invest-topcontact__link azura-invest-topcontact__link--email" href="mailto:{EMAIL}" aria-label="Email Azura Living Bali at {EMAIL}">{ICON_MAIL}<span>{EMAIL}</span></a>'
    f'<a class="azura-invest-topcontact__link azura-invest-topcontact__link--whatsapp" href="{WHATSAPP}" target="_blank" rel="noopener" aria-label="Message Azura Living Bali on WhatsApp">{ICON_WHATSAPP}<span>WhatsApp Azura</span></a>'
    '</div>'
)
FOOTER_EMAIL_CHIP = (
    f'<a class="azura-invest-social-link azura-invest-social-link--email" href="mailto:{EMAIL}"'
    f' aria-label="Email Azura Living Bali at {EMAIL}" title="{EMAIL}">{ICON_MAIL}</a>'
)
FOOTER_EMAIL_LINE = f'<a class="azura-invest-footer-email" href="mailto:{EMAIL}">{EMAIL}</a>'
# Higher specificity than the bar's own rules, which come later in the page.
CONTACT_CSS = (
    '<style id="azura-contact-icons-css">'
    '.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp svg{fill:#49E670}'
    '.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp:hover svg,.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp:focus-visible svg{fill:currentColor}'
    '@media(max-width:1024px){.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp{background:#49E670}'
    '.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp svg{fill:#fff}'
    '.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp:hover,.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp:focus-visible{background:#D1A30A}'
    '.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp:hover svg,.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp:focus-visible svg{fill:#2C2C2C}}'
    '.azura-invest-social--footer+.azura-invest-footer-email{display:block;width:max-content;max-width:100%;margin:12px auto 0;'
    'color:inherit!important;font:500 14px/1.4 Poppins,sans-serif;letter-spacing:.02em;text-decoration:none!important;opacity:.85}'
    '.azura-invest-social--footer+.azura-invest-footer-email:hover,.azura-invest-social--footer+.azura-invest-footer-email:focus-visible{color:#D1A30A!important;opacity:1}'
    # Keep the centred logo clear: icon-only WhatsApp on desktop, icon-only phone up to 1366px, smaller circles on phones.
    '@media(min-width:1025px){.azura-invest-topcontact .azura-invest-topcontact__link--whatsapp span{display:none}}'
    '@media(min-width:1025px) and (max-width:1366px){.azura-invest-topcontact .azura-invest-topcontact__link:not(.azura-invest-topcontact__link--email) span{display:none}}'
    '@media(max-width:480px){div.azura-invest-topcontact{gap:5px}.azura-invest-topcontact .azura-invest-topcontact__link{width:38px;height:38px;min-height:38px}}'
    # The chat bubble sits above the open menu and covers its last chip; hide it while the menu is open.
    'body:has(#menu-toggle:checked) .chaty-widget{display:none!important}'
    '@media(max-width:350px){div.azura-invest-topcontact{gap:4px}.azura-invest-topcontact .azura-invest-topcontact__link{width:34px;height:34px;min-height:34px}.azura-invest-topcontact .azura-invest-topcontact__link svg{width:16px;height:16px}}'
    '</style>'
)

def copy_update(text):
    return (text.replace(OLD_BOOKING, BOOKING)
                .replace('20-minute video call about the payment plan', '30-minute video call about the payment plan')
                .replace("h.indexOf('widget/bookings/')>-1", "(h.includes('calendar.app.google/')||h.includes('calendar.google.com/calendar/appointments/schedules/'))"))


def contact_update(html):
    """Top bar: phone, email, WhatsApp, each with its own icon. Footer: email chip plus the address written out.

    Safe to run again on its own output: each block is rebuilt, never added twice."""
    html = re.sub(r'<div class="azura-invest-topcontact">.*?</div>', lambda m: TOPCONTACT, html, flags=re.S)
    html = re.sub(r'<a class="azura-invest-social-link azura-invest-social-link--email"[^>]*>.*?</a>', '', html, flags=re.S)
    html = re.sub(r'<a class="azura-invest-footer-email"[^>]*>.*?</a>', '', html, flags=re.S)
    html = re.sub(
        r'(<div class="azura-invest-social azura-invest-social--footer">(?:(?!</div>).)*?<a class="azura-invest-social-link azura-invest-social-link--phone"[^>]*>.*?</a>)((?:(?!</div>).)*?</div>)',
        lambda m: m[1] + FOOTER_EMAIL_CHIP + m[2] + FOOTER_EMAIL_LINE,
        html, flags=re.S)
    html = re.sub(r'<style id="azura-contact-icons-css">.*?</style>', '', html, flags=re.S)
    if 'azura-invest-topcontact' in html or 'azura-invest-footer-email' in html:
        html = html.replace('</head>', CONTACT_CSS + '</head>', 1)
    return html

def update(html):
    html = copy_update(html)
    html = contact_update(html)
    html = re.sub(r'(<a\b[^>]*\bhref=)"#"(?=[^>]*>(?:\s|<[^>]*>)*\s*Book a Call\b)',
                  lambda m: m[1] + '"' + BOOKING + '"', html, flags=re.I)
    # The calculator action needs a destination even before its script starts.
    html, replaced = re.subn(
        r'<div(?P<attrs>[^>]*\bid="whatsappBtn"[^>]*)>\s*Receive Investment Details(?P<icon>.*?)</div>',
        lambda m: (
            f'<a{m["attrs"]} href="{BOOKING}" target="_blank" rel="noopener">'
            f'Book a discovery call{m["icon"]}</a>'
        ),
        html,
        count=1,
        flags=re.S,
    )
    if replaced:
        html = re.sub(r'^[ \t]*const whatsappBtn = document\.getElementById\("whatsappBtn"\);\n', '', html, flags=re.M)
        html = re.sub(
            r'^[ \t]*// whatsapp\n[ \t]*const msg = \x60Hi, I just calculated my ROI.*?whatsappBtn\.onclick = \(\) =>.*?window\.open\(\s*"'
            + re.escape(BOOKING) + r'",\s*"_blank"\s*\);\n',
            '',
            html,
            flags=re.M | re.S,
        )
    return html
