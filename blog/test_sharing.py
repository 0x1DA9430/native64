"""Exercise the offline article's share controls. Optionally keep verified exports in a ZIP."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright


HERE = Path(__file__).resolve().parent
DOCUMENT = (HERE/'index.html').read_text()
POSTS = json.loads((HERE/'posts.json').read_text())
COVER = (HERE/'og.png').read_bytes()
LOOPBACK = 'http://localhost:3000/'


def verify_png(data, key):
    if key == 'article':
        assert data == COVER
        return
    study, trial = key.split('/')
    root = HERE.parent / ('followups' if study == 'pelican' else 'experiments')
    source = root / study / 'previews' / (trial + '.png')
    with Image.open(source) as original, Image.open(BytesIO(data)) as saved:
        k = (2048 + original.width - 1) // original.width
        assert saved.format == 'PNG' and saved.size == (original.width*k, original.height*k)
        expected = original.convert('RGB').resize(saved.size, Image.Resampling.NEAREST)
        assert ImageChops.difference(saved.convert('RGB'), expected).getbbox() is None, key
        if 'A' in saved.getbands():
            assert saved.getchannel('A').getextrema() == (255,255)


def controls(page, exports):
    image = page.locator('meta[property="og:image"]').get_attribute('content')
    assert image.endswith('og.png') and page.locator('meta[name="twitter:image"]').get_attribute('content') == image
    assert not page.locator('a[href*="/images/"]').count()
    page.set_viewport_size({'width':390, 'height':780})
    # Stand-in for the OS share sheet. Capture the payload without sending it to an app.
    page.evaluate("""() => {
      window.shares = []
      Object.defineProperties(navigator, {
        canShare:{value: data => data.files?.length===1 && data.files[0].type==='image/png'},
        share:{value: async data => window.shares.push(data)}
      })
    }""")
    for key, (name, title, post) in POSTS.items():
        if key == 'article':
            selector = '.share-entry'
        elif key.startswith(('pelican/ppm54_', 'pelican/ppm60_')):
            selector = f'[data-trial="{key}"]'
        elif key == 'phase_01/008-2':
            selector = f'[data-open="{key}"]'
        else:
            selector = f'img[data-id="{key}"]'
        # Use the real UI on touch and keyboard, regardless of where a picture occurs.
        button = page.locator(selector).first
        button.tap()
        page.wait_for_selector('#save-image:enabled')
        assert page.locator('#post-text').inner_text() == post
        assert page.locator('#trial').evaluate('d => d.scrollWidth <= d.clientWidth')
        if key != 'article':
            assert page.locator('#trial-picture img').get_attribute('data-id') == key
        with page.expect_download() as event:
            page.locator('#save-image').click()
        download = event.value
        assert download.suggested_filename == 'native64-' + name + '.png'
        data = download.path().read_bytes()
        verify_png(data, key)
        exports[key] = data
        if key in ('article','scenes192/021-3','p6_search/015-3'):
            page.locator('#copy-post').click()
            page.wait_for_function("document.querySelector('#share-feedback').textContent==='Post copied.'")
            assert page.evaluate("navigator.clipboard.readText()") == post
            page.locator('#copy-image').click()
            page.wait_for_function("document.querySelector('#share-feedback').textContent==='Image copied.'")
            # Chromium may re-encode an image on the system clipboard.
            assert page.evaluate("""async () => {
                const clip = await (await navigator.clipboard.read())[0].getType('image/png')
                const img = await createImageBitmap(clip)
                window.clipSize = [img.width,img.height]
                return clip.size > 0
            }""")
            assert tuple(page.evaluate('clipSize')) == Image.open(BytesIO(data)).size
            page.locator('#share-native').click()
            result = page.evaluate("""async () => {
                const payload = window.shares.pop()
                const file = payload.files[0]
                return [Object.keys(payload).sort(),payload.text,file.name,file.size]
            }""")
            assert result == [['files','text'],post,download.suggested_filename,len(data)]
        page.keyboard.press('Escape')
        page.wait_for_selector('#trial', state='hidden')
    assert page.evaluate('shares.length') == 0
    # Reject both clipboard APIs. The visible paragraph remains available as plain text.
    page.evaluate("""() => {
      Object.defineProperty(navigator, 'clipboard', {value:undefined})
      document.execCommand = () => false
    }""")
    page.locator('.cover img').press('Enter')
    page.locator('#copy-image').click()
    assert 'PNG download' in page.locator('#share-feedback').text_content()
    page.locator('#copy-post').click()
    assert page.evaluate('getSelection().toString()') == POSTS['p6_search/015-3'][2]
    page.keyboard.press('Escape')
    page.locator('.marks [data-trial="scenes192/020-3"]').click()
    assert page.locator('#share-panel').is_hidden()


def write_exports(path, exports):
    with ZipFile(path, 'w', compression=ZIP_DEFLATED) as z:
        for key, png in exports.items():
            name, _, text = POSTS[key]
            prefix = 'Native64/native64-' + name
            z.writestr(prefix+'.png', png)
            z.writestr(prefix+'.txt', text)
        z.writestr('Native64/README.txt',
                   'Can an LLM write an image file?\n\nPair each PNG with the text file of the same name. The article PNG is the cover.\n'
                   'The other PNGs are nearest-neighbor enlargements of the archived previews.\n'
                   'Four files opened but failed validation. Their captions describe the failures.\n'
                   'All submissions have unverified tool use. See the article for the protocol.\n')
    with ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist()) == 2 * len(POSTS) + 1


def test(path=None):
    exports = {}
    assert len(POSTS) == 45 and Image.open(BytesIO(COVER)).size == (1200,630)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        page = browser.new_page(offline=True, has_touch=True, permissions=['clipboard-read','clipboard-write'])
        page.set_default_timeout(8000)
        errors, requests = [], []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('request', lambda req: requests.append(req.url[:100]))
        # Supply a secure local context in memory for a real clipboard round trip.
        page.route(LOOPBACK, lambda route:route.fulfill(content_type='text/html', body=DOCUMENT))
        page.goto(LOOPBACK)
        assert page.locator('#share-native').is_hidden()
        controls(page, exports)
        browser.close()
        assert not errors and requests == [LOOPBACK], (errors, requests)
    if path:
        write_exports(path, exports)
    print('OK: cover, 44 pixel-exact PNGs, offline clipboard, denied permissions, simulated share sheet.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--zip', type=Path)
    test(parser.parse_args().zip)
