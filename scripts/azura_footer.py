"""Set the shared footer credit on an Azura page before publication."""

import re
from pathlib import Path


CREDIT = Path(__file__).with_name('footer-credit.html').read_text(encoding='utf-8').strip()
CREDIT_BLOCK = re.compile(
    r'''<div\b[^>]*\bclass=["'][^"']*\bdm-powered-by\b[^"']*["'][^>]*>'''
    r'(?:(?!</?div\b).)*</div>',
    re.DOTALL,
)


def update(html, page):
    result, count = CREDIT_BLOCK.subn(lambda _: CREDIT, html)
    if count != 1:
        raise ValueError(f'{page}: expected one Azura footer credit, found {count}')
    return result
