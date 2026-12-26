"""Typeset the one article cover offline, using only the archived sunset preview."""
from pathlib import Path
import shutil
from string import Template

from playwright.sync_api import sync_playwright

from build import EXP, uri


HERE = Path(__file__).resolve().parent


def render():
    card = Template((HERE/'card.html.in').read_text()).substitute(
        src=uri(EXP/'p6_search/previews/015-3.png', 'image/png'))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        page = browser.new_page(viewport={'width':1200, 'height':630}, offline=True)
        page.set_content(card)
        assert page.evaluate('Array.from(document.images).every(im => im.complete && im.naturalWidth)')
        page.screenshot(path=HERE/'og.png')
        browser.close()


if __name__ == '__main__':
    render()
