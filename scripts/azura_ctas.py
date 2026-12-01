"""Keep the brochure, WordPress export and launch assets on the verified contact routes."""
import re

BOOKING = 'https://calendar.app.google/QbmsJvrpmma7gYuN8'
OLD_BOOKING = 'https://api.leadconnectorhq.com/widget/bookings/azura-discovery-call'
WHATSAPP = 'https://wa.me/6282322846087'
EMAIL = 'info@azuraboutiquevillas.com'

def copy_update(text):
    return (text.replace(OLD_BOOKING, BOOKING)
                .replace('20-minute video call about the payment plan', '30-minute video call about the payment plan')
                .replace("h.indexOf('widget/bookings/')>-1", "(h.includes('calendar.app.google/')||h.includes('calendar.google.com/calendar/appointments/schedules/'))"))

def update(html):
    html = copy_update(html)
    html = html.replace('mailto:' + EMAIL, WHATSAPP)
    html = html.replace('Email Azura Living Bali at ' + EMAIL, 'Message Azura Living Bali on WhatsApp')
    html = html.replace('<span>' + EMAIL + '</span>', '<span>WhatsApp Azura</span>')
    html = html.replace('<p>' + EMAIL + '</p>', '<p>WhatsApp Azura</p>')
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
