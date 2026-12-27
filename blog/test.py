"""Offline browser checks for the standalone reading edition."""
import base64
import hashlib
import json
from pathlib import Path
import shutil

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
EXP = HERE.parent / 'experiments'
PELICANS = HERE.parent / 'followups' / 'pelican'
HTML = (HERE / 'index.html').read_text()
DOWNLOADS = {
    'sunset-60.txt': EXP / 'p6_search/raw/015-3.txt',
    'sunset-60.ppm': EXP / 'p6_search/decoded/015-3.ppm',
    'camera-48.txt': EXP / 'phase_01/raw/008-2.txt',
    'sunset-24.png': EXP / 'extension/decoded/004-1.png',
    'native64-129.csv': HERE / 'measurements.csv',
}


def images(page):
    for item in page.locator('img').evaluate_all("""imgs => imgs.map(img =>
       [img.dataset.id, img.getAttribute('src'), img.alt, img.complete, img.naturalWidth])"""):
        key, src, alt, complete, size = item
        if key:
            study, name = key.split('/')
            root = PELICANS if study == 'pelican' else EXP / study
            expected = (root / 'previews' / (name + '.png')).read_bytes()
        else:
            expected = (PELICANS / 'diagnostics/pbm384_2-whitespace.png').read_bytes()
        assert complete and size and alt and src.startswith('data:image/png;base64,')
        assert base64.b64decode(src.split(',', 1)[1], validate=True) == expected
    assert page.locator('.stages tbody th').all_text_contents() == [
        'Coast 24', 'Coast 512', 'Coast 1,024']
    assert page.locator('#notes a[download]').count() == 2
    assert page.locator('#code-license pre').text_content() == (HERE.parent/'LICENSE').read_text()
    assert page.locator('a[rel=license]').get_attribute('href') == 'https://creativecommons.org/licenses/by/4.0/'
    assert page.locator('.story figure').count() == 17
    assert page.locator('.story figure b').all_text_contents() == [f'Fig. {i}' for i in range(1, 18)]
    assert page.locator('.scene-chart tfoot td').all_text_contents() == ['5/12','1/12','4/12','1/12','4/12','0/12']
    assert page.locator('.scene-print').count() == 6
    assert page.locator('#complex-scenes .marks button').count() == 24
    assert page.evaluate("""() => [...document.querySelectorAll('[aria-describedby]')].every(el =>
        document.getElementById(el.getAttribute('aria-describedby')))""")
    assert page.locator('.chart tbody .dot').count() == 18
    assert page.locator('.dots .full').count() == 5
    assert page.locator('.dots .some').count() == 4
    assert page.locator('.dots .none').count() == 9


def downloads(page):
    found = set()
    for link in page.locator('a[download]').all():
        name = link.get_attribute('download')
        with page.expect_download(timeout=5000) as event:
            link.click()
        assert event.value.suggested_filename == name
        if name == 'native64-pelican-21.json':
            rows = json.loads(event.value.path().read_bytes())
            assert len(rows) == 21
            for row in rows:
                key = row['id']
                assert row['audit'] == 'UNVERIFIED'
                for field, folder, stem in [('prompt','prompts',key.split('_')[0]), ('transcript','raw',key)]:
                    data = (PELICANS / folder / (stem + '.txt')).read_bytes()
                    assert data == row[field].encode()
                    assert hashlib.sha256(data).hexdigest() == row[field + '_sha256']
            continue
        if name == 'native64-replies.json':
            rows = json.loads(event.value.path().read_bytes())
            assert len(rows) == 129 and sum(r['transcript'] is None for r in rows) == 6
            assert sum('scene' in r for r in rows) == 24
            for row in rows:
                for field in ('prompt','transcript'):
                    if row[field] is not None:
                        assert hashlib.sha256(row[field].encode()).hexdigest() == row[field+'_sha256']
                if row['study'] == 'phase_01' and row['id'] == '008-2':
                    assert row['prompt'] == page.locator('#prompt').text_content()
            continue
        assert event.value.path().read_bytes() == DOWNLOADS[name].read_bytes(), name
        found.add(name)
    assert found == DOWNLOADS.keys()


def controls(page):
    rgb = page.locator('canvas').evaluate("""canvas =>
      Array.from(canvas.getContext('2d').getImageData(0, 0, 60, 60).data)""")
    with Image.open(DOWNLOADS['sunset-60.ppm']) as ppm:
        assert bytes(rgb) == ppm.convert('RGBA').tobytes()
    assert page.locator('#decoded').is_visible()
    words = page.locator('.encoded').evaluate_all('items => items.map(i => i.lastChild.data)')
    head = page.locator('.filehead code').text_content()
    assert head + ''.join(words) == DOWNLOADS['camera-48.txt'].read_text()
    assert page.locator('.coda code').text_content() == DOWNLOADS['sunset-60.txt'].read_text()[:16]
    camera = page.locator('#camera')

    def check(row):
        assert page.locator('.active').get_attribute('data-row') == str(row)
        assert camera.get_attribute('aria-valuenow') == str(row)
        assert page.locator('#lineNum').text_content() == str(row)
        assert page.locator('#rowCode').text_content() == words[row-1]
        expected = ''.join(f'{byte:08b}' for byte in base64.b64decode(words[row-1]))
        assert ''.join(page.locator('#bytes span').all_text_contents()) == expected
        y = camera.evaluate("""el => {
           const stripe = el.querySelector('.stripe').getBoundingClientRect()
           const rect = el.getBoundingClientRect()
           return 48 * (stripe.top - rect.top) / rect.height
        }""")
        assert abs(y - row + 1) < .01

    check(16)
    page.locator('[data-row="31"] i').click()
    check(31)
    height = camera.bounding_box()['height']
    camera.click(position={'x': 3, 'y': height * .51})
    check(25)
    for key, line in [('End', 48), ('ArrowDown', 48), ('ArrowUp', 47),
                      ('Home', 1), ('ArrowUp', 1), ('ArrowRight', 2)]:
        camera.press(key)
        check(line)
    page.locator('[data-row="42"]').tap()
    check(42)
    camera.tap(position={'x': 10, 'y': 2})
    check(1)
    for selector in ['.mast a[href="#setup"]', '.mast a[href="#results"]', '.quiet', '.end a', '.coda a']:
        a = page.locator(selector)
        dest = a.get_attribute('href')
        a.click()
        assert page.evaluate('location.hash') == dest
        assert page.locator(dest).count() == 1


def pixel_pair(page):
    section = page.locator('#pixel-comparison')
    slider = section.locator('input')
    cells = section.locator('tbody td').all_text_contents()
    assert cells == ['384 × 384', '60 × 60', '147,456', '3,600',
                     '24,592', '14,420', '4/9 · 44%', '1/3 · 33%']
    assert section.locator('h2').text_content() == '40.96× the pixels, 1.71× the text'

    def check(zoom):
        left, right = section.locator('img').evaluate_all(
            'imgs => imgs.map(img => img.getBoundingClientRect().width)')
        assert abs(right - left * zoom / 6.4) < 0.05
        assert slider.get_attribute('aria-valuetext') == f'{zoom} times'
        assert section.locator('output').text_content() == f'Color zoom {zoom}×'

    for width in (320, 461, 1280):
        page.set_viewport_size({'width': width, 'height': 850})
        check(1)
        section.get_by_text('Equal width', exact=True).tap()
        check(6.4)
        slider.press('ArrowLeft')
        check(6.3)
        slider.press('Home')
        check(1)
        slider.press('End')
        check(6.4)
        section.get_by_text('Same scale', exact=True).click()
        check(1)


def scenes(page):
    archive = {}
    for study in ('scenes192','scenes384'):
        group = json.loads((EXP/study/'manifest.json').read_bytes())
        for r in group['attempts']:
            archive[study+'/'+r['id']] = r
    page.set_viewport_size({'width': 461, 'height': 768})
    page.locator('.lead a[href="#complex-scenes"]').click()
    assert page.evaluate('location.hash') == '#complex-scenes'
    dialog = page.locator('#trial')
    marks = page.locator('#complex-scenes .marks button')
    assert marks.evaluate_all('items => items.map(i => i.dataset.trial)') == [
        f'scenes{size}/{task:03d}-{i}' for task in range(18,22)
        for size in (192,384) for i in (1,2,3)]
    for button in marks.all():
        key = button.get_attribute('data-trial')
        study, name = key.split('/')
        trial = archive[key]
        validation = trial['validation'] or {}
        expected = ('No reply' if not validation else 'Valid file' if validation['full_format']
                    else 'Extra byte' if validation['decoder_success'] else 'Base64 failed')
        button.tap()
        assert dialog.is_visible()
        assert page.locator('#trial-verdict').text_content() == expected
        assert page.locator('#trial-prompt').text_content() == (EXP/study/trial['prompt_file']).read_bytes().decode()
        assert page.locator('#trial-text pre').text_content() == ((EXP/study/'raw'/(name+'.txt')).read_bytes().decode() if validation else '')
        assert page.locator('#trial-text').is_visible() == bool(validation)
        assert page.locator('#trial-picture img').count() == int(bool(validation.get('decoder_success')))
        if validation.get('decoder_success'):
            assert page.locator('#trial-picture img').get_attribute('data-id') == key
        links = dialog.locator('a[download]').all()
        assert len(links) == int(bool(validation)) + int(bool(validation.get('decoder_success')))
        if page.locator('#trial-picture img').count():
            page.wait_for_selector('#save-image:enabled')
        for link in links:
            with page.expect_download() as event:
                link.click(delay=75)
            filename = event.value.suggested_filename
            ext = Path(filename).suffix
            assert filename == f"pbm-{trial['size']}-{name}{ext}"
            folder = {'.txt':'raw', '.pbm':'decoded'}[ext]
            assert event.value.path().read_bytes() == (EXP/study/folder/(name+ext)).read_bytes()
        page.keyboard.press('Escape')
        assert dialog.is_hidden()
    for w in (320, 461, 1280):
        page.set_viewport_size({'width':w, 'height':768})
        for button in page.locator('.scene-print').all():
            button.press('Enter')
            assert dialog.is_visible()
            image = dialog.locator('img')
            assert image.get_attribute('data-id') == button.get_attribute('data-trial')
            dialog.locator('summary').first.click()
            dialog.locator('#trial-text summary').click()
            assert dialog.evaluate('d => d.scrollWidth <= d.clientWidth')
            dialog.get_by_role('button', name='Close trial').click()
            assert dialog.is_hidden() and button.evaluate('b => document.activeElement === b')


def pelicans(page):
    rows = json.loads((PELICANS / 'manifest.json').read_bytes())
    page.locator('.update-link a').click()
    assert page.evaluate('location.hash') == '#pelican'
    page.set_viewport_size({'width': 360, 'height': 780})
    marks = page.locator('#pelican .marks button')
    assert marks.count() == 21
    assert page.locator('#pelican .mark.pass').count() == 9
    assert page.locator('#pelican td:last-child').all_text_contents() == [
        '0/3','1/3','0/3','2/3','2/3','3/3','1/3']
    for r, button in zip(rows, marks.all(), strict=True):
        key = r['key']
        assert button.get_attribute('data-trial') == 'pelican/' + key
        button.tap()
        assert page.locator('#trial').is_visible()
        assert page.locator('#trial').evaluate('el => el.scrollWidth <= el.clientWidth')
        assert page.locator('#trial-picture img').count() == int(r['valid'])
        assert page.locator('#share-panel').is_visible() == r['valid']
        assert page.locator('#trial-verdict').inner_text() == ('Valid file' if r['valid'] else
               'Invalid header' if r['canonical'] else 'Base64 failed')
        assert page.locator('#trial-prompt').text_content() == (PELICANS/'prompts'/(r['group']+'.txt')).read_text()
        raw = (PELICANS/'raw'/(key+'.txt')).read_bytes()
        assert page.locator('#trial-text pre').text_content().encode() == raw
        links = page.locator('#trial-files a').all()
        assert len(links) == 1 + int(r['valid'])
        if page.locator('#trial-picture img').count():
            page.wait_for_selector('#save-image:enabled')
        for link in links:
            with page.expect_download() as event:
                link.click(delay=75)
            ext = Path(event.value.suggested_filename).suffix
            assert event.value.suggested_filename == 'pelican-' + key + ext
            assert ext in ('.txt', '.' + r['fmt'].lower())
            expected = raw if ext == '.txt' else (PELICANS/'decoded'/(key+ext)).read_bytes()
            assert event.value.path().read_bytes() == expected
        page.keyboard.press('Escape')
    page.locator('#pelican-space summary').click()
    assert page.locator('#pelican-space img').is_visible()
    raw = (PELICANS/'raw/pbm384_2.txt').read_text()
    assert page.locator('#pelican-space code').text_content() == raw[10638:10663]


def widths(page):
    for w in [320, 360, 375, 390, 414, 461, 600, 740, 741, 768, 900, 901, 1024, 1280, 1440, 1920]:
        page.set_viewport_size({'width': w, 'height': 860})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), w
        assert page.locator('h1').evaluate("""h =>
            Math.round(h.offsetHeight / parseFloat(getComputedStyle(h).lineHeight))""") == 2, w
        assert page.evaluate("""() => [...document.querySelectorAll('.encoded,th,td')].every(el =>
          el.scrollWidth <= el.clientWidth + 1)"""), w
        assert page.evaluate("""() => [...document.images].every(el =>
          Math.abs(el.width - el.height) <= 1 && el.width > 0)"""), w


def copy_python(page):
    page.set_viewport_size({'width': 461, 'height': 768})
    button = page.locator('#copy-python')
    code = page.locator('#python code').text_content()
    button.tap()
    assert button.inner_text().strip() == 'Copied!'
    page.evaluate("document.body.appendChild(document.createElement('textarea')).focus()")
    page.keyboard.press('ControlOrMeta+v')
    assert page.locator('textarea').input_value() == code
    page.evaluate("document.querySelector('textarea').remove()")
    page.evaluate("""Object.defineProperty(navigator, 'clipboard', {
        value: {writeText: async value => { window.copied = value; }}
    })""")
    button.press('Enter')
    assert page.evaluate('window.copied') == code


def test():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        calls, errors = [], []
        for javascript in (True, False):
            page = browser.new_page(offline=True, java_script_enabled=javascript, has_touch=True)
            page.on('pageerror', lambda err: errors.append(str(err)))
            page.on('request', lambda r: calls.append(r.url[:64]))
            page.set_default_timeout(5000)
            page.set_content(HTML)
            images(page)
            if javascript:
                controls(page)
                downloads(page)
                pixel_pair(page)
                scenes(page)
                pelicans(page)
                widths(page)
                copy_python(page)
            else:
                assert page.locator('.scale-control').is_hidden()
                assert page.locator('#copy-python').is_hidden()
                assert page.locator('.actual img').is_visible()
                assert page.locator('#decoded').is_hidden()
                assert page.locator('[data-trial]:disabled').count() == 51
                assert page.locator('.inspect-hint:visible').count() == 0
            page.close()
        browser.close()
        assert not errors and not calls, (errors, calls)
    print('OK: 16 viewport widths, 24 scene records, 21 pelican records, downloads, archive images, canvas pixels, camera, touch, JS off, no network.')


if __name__ == '__main__':
    test()
