"""Build a self-contained reading edition from the frozen Native64 archive."""
import argparse
import base64
import csv
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from string import Template
from urllib.parse import urljoin, urlsplit

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXP = ROOT / 'experiments'
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_pelican import COUNTS, ROOT as PELICANS, verify_pelicans

STUDIES = ('phase_01','phase_02','extension','png1024','coast512','coast_scale','coast_p6','p6_search',
           'scenes384','scenes192')
# Capture qualifications from the two incident logs. All measurements use the first copy.
NOTES = {
    ('phase_02','192-010-2'): 'row byte count misstated in prompt',
    ('extension','003-3'): 'two transcriptions differ, first retained',
    ('p6_search','014-2'): 'one excerpt differs from transcript',
    ('scenes384','018-1'): 'Long repeats made the original length uncertain.',
    ('scenes192','018-3'): 'The source length is unknown. A copying error is possible.',
    ('scenes192','019-3'): 'The coordinator may have copied an extra A. The source length is uncertain.',
    ('scenes192','021-1'): 'The coordinator copied an extra E at position 81. The original was never scored.',
    ('scenes192','021-3'): 'Both decoders opened the file. One extra byte was retained.',
}


def digest(buf):
    return hashlib.sha256(buf).hexdigest()


def verify():
    for file in [*ROOT.glob('*.freeze'), *ROOT.glob('*.sha256')]:
        for line in file.read_text().splitlines():
            expected, name = line.split(maxsplit=1)
            assert digest((ROOT / name).read_bytes()) == expected, name


def archive():
    """Validate joins to raw and decoded records, including all failed submissions."""
    for study in STUDIES:
        root = EXP / study
        m = json.loads((root / 'manifest.json').read_bytes())
        trials = m['attempts']
        for a in trials:
            k = a['id']
            v = a['validation'] or {}
            assert a['model'] == 'gpt-6.3-astra' and a['reasoning_effort'] == 'xhigh'
            assert a['status'] == 'UNVERIFIED'
            assert a['fork_turns'] == 'none'
            path = root / 'raw' / (k+'.txt')
            assert path.exists() == bool(v)
            a['prompt'] = (root / a['prompt_file']).read_bytes().decode()
            a['raw'] = None
            if v:
                raw = path.read_bytes()
                a['raw'] = raw.decode()
                assert digest(raw) == a['response_sha256']
                assert len(a['raw']) == v['characters']
                if v['decode_success']:
                    src, = (root / 'decoded').glob(k+'.*')
                    assert base64.b64decode(raw, validate=True) == src.read_bytes()
                    if v['decoder_success']:
                        with Image.open(src) as orig, Image.open(root / 'previews' / (k+'.png')) as prev:
                            assert orig.size == prev.size and orig.convert('RGB').tobytes() == prev.convert('RGB').tobytes()
            yield (study,k),a


def measurement(key, a):
    study,k = key
    v = a['validation'] or {}
    fmt = 'PBM' if study.startswith(('phase','scenes')) else 'PPM' if study in ('coast_p6','p6_search') else 'PNG'
    side = a.get('size') or {'phase_01':48,'coast512':512,'png1024':1024}.get(study)
    if study=='extension':
        fmt = {'001':'PBM','002':'PBM','003':'PPM'}.get(a['task'],'PNG')
    assert side and (not v.get('decoder_success') or v['dimensions'] == [side, side]), k
    note = NOTES.get(key, '')
    if study.startswith('scenes') and not v:
        note = a['note']
    return dict(study=study, id=k, side_px=side, format=fmt, reply=int(bool(v)),
                characters=v.get('characters'),base64_decoded=v.get('decode_success'),
                decoded_bytes=v.get('decoded_bytes'),pillow_readable=v.get('decoder_success'),
                strict_file=v.get('full_format'),semantic_pass=a.get('semantic_success') if v else None,
                audit=a['status'],note=note,transcript_sha256=a.get('response_sha256'))


def csv_data(trials):
    rows = [measurement(k,a) for k,a in trials.items()]
    assert len(rows)==129 and sum(r['reply'] for r in rows)==123
    assert len({a['agent'] for a in trials.values()}) == len(rows)
    assert [sum(bool(r[col]) for r in rows) for col in
            ['base64_decoded','pillow_readable','strict_file','semantic_pass']] == [84,68,64,59]
    for study, n in zip(STUDIES,[28,17,5,0,0,0,5,4,1,4], strict=True):
        assert sum(bool(r['strict_file']) for r in rows if r['study']==study)==n
    with (HERE/'measurements.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out = csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    return rows


def coast_png_counts(rows):
    counts = []
    for side in (24, 512, 1024):
        group = [r for r in rows if r['format'] == 'PNG' and r['side_px'] == side
                 and r['study'] in ('extension', 'png1024')]
        steps = ['reply', 'base64_decoded', 'pillow_readable', 'strict_file']
        counts.append((f'Coast {side:,}', [len(group)] + [sum(bool(r[k]) for r in group) for k in steps]))
    assert [c for _, c in counts] == [[3,3,3,1,1], [3,3,3,0,0], [3,3,2,2,0]]
    result = []
    for title, values in counts:
        cells = ''.join(f'<td>{n}</td>' for n in values)
        result.append(f'<tr><th scope="row">{title}</th>{cells}</tr>')
    return ''.join(result)


def uri(path,mime):
    return 'data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode('ascii')


def picture(study,k,alt):
    # Only archived, native-size previews enter the page. CSS handles magnification.
    path = (PELICANS if study == 'pelican' else EXP/study) / 'previews' / (k+'.png')
    with Image.open(path) as im:
        side = im.width
    return (f'<img src="{uri(path,"image/png")}" alt="{html.escape(alt)}" '
            f'data-id="{study}/{k}" width="{side}" height="{side}">')


def demo(a):
    raw = a['raw']
    header=raw[:12]
    assert len(raw)==396 and len(base64.b64decode(header))==9
    rows=[raw[j:j+8] for j in range(12,len(raw),8)]
    assert ''.join(rows)==raw[12:] and len(rows)==48
    blocks=[]
    for i,r in enumerate(rows,1):
        blocks.append(f'<span data-row="{i}" class="encoded"><i>{i:02d}</i>{r}</span>')
    return header, ''.join(blocks), rows[15]


def coast(trials):
    items=[]
    for name,code in [('coast_p6','011'),('coast_p6','012'),('p6_search','017'),
                      ('p6_search','015'),('p6_search','014'),('coast_p6','013')]:
        a=[trials[name,code+'-'+str(j)] for j in (1,2,3)]
        number=a[0]['size']
        characters=a[0]['validation']['expected_characters']
        counts=[sum(int(bool(fn(r))) for r in a) for fn in (
            lambda r:r['validation']['full_format'],lambda r:r['semantic_success'])]
        marks=[]
        for r in a:
            state,alt=('full','All nine') if r['semantic_success'] else (
                ('some','Missing detail') if r['validation']['full_format'] else ('none','Invalid file'))
            marks.append(f'<span class="dot {state}" role="img" aria-label="{alt}"></span>')
        items.append(f'<tr><th scope="row">{number} × {number}</th><td>{characters:,}</td>'
                     f'<td><div class="dots">{"".join(marks)}</div></td>'
                     f'<td>{counts[0]}/3</td><td>{counts[1]}/3</td></tr>')
    return ''.join(items)


def pixel_comparison(rows):
    """Read the two examples and both full denominators from the archive."""
    pair = []
    for fmt, study, key in [('PBM', 'phase_02', '384-007-3'), ('PPM', 'p6_search', '015-3')]:
        group = [r for r in rows if r['format'] == fmt]
        size = max(r['side_px'] for r in group if r['strict_file'])
        at_size = [r for r in group if r['side_px'] == size and r['study'] == study]
        sample, = [r for r in at_size if r['id'] == key and r['strict_file']]
        count = sum(bool(r['strict_file']) for r in at_size)
        pair.append((size, sample['characters'], f'{count}/{len(at_size)} · {count/len(at_size):.0%}'))
    (bw, left, valid_bw), (rgb, right, valid_rgb) = pair
    assert (bw, rgb) == (384, 60)
    metrics = [
        ('Resolution', f'{bw} × {bw}', f'{rgb} × {rgb}'),
        ('Pixels', f'{bw**2:,}', f'{rgb**2:,}'),
        ('Base64 characters', f'{left:,}', f'{right:,}'),
        ('Valid in this test', valid_bw, valid_rgb),
    ]
    body = ''.join(f'<tr><th scope="row">{key}</th><td>{a}</td><td>{b}</td></tr>'
                   for key, a, b in metrics)
    return dict(sideRatio=f'{bw/rgb:g}', areaRatio=f'{bw**2/rgb**2:.2f}',
                textRatio=f'{left/right:.2f}', gridCell=f'{100*rgb/bw:g}', pairRows=body)


SCENE_MARKS = {
    'pass': ('✓', 'Valid file'),
    'fail': ('×', 'Base64 failed'),
    'extra': ('+1', 'Extra byte'),
    'absent': ('–', 'No reply'),
}


def scene_record(key, trial, config):
    task = config['tasks'][trial['task']]
    spec = config['spec']
    v = trial['validation'] or {}
    assert task['prompt'] == trial['prompt'] and trial['size'] == spec['width']
    detail = trial['note'] or NOTES.get(key, '')
    if not v:
        state = 'absent'
    elif v['decoder_success']:
        state = 'pass' if v['full_format'] else 'extra'
        assert v['decoded_bytes'] == spec['bytes'] + int(state == 'extra')
        assert set(trial['features']) == set(task['features'])
        assert v['second_decoder_' + str(trial['size'])]
    else:
        state = 'fail'
        assert not v['decode_success']
        bad = re.search('[^A-Za-z0-9+/=]', trial['raw'])
        if bad:
            first = f'U+{ord(bad[0]):04X}'
            detail = (f'The first character outside the Base64 alphabet is {first} '
                      f'at position {bad.start()+1:,}. The earlier excerpts also contain invalid characters.')
        else:
            delta = v['characters'] - spec['characters']
            direction = 'shorter' if delta < 0 else 'longer'
            unit = 'character' if abs(delta) == 1 else 'characters'
            detail = (f'Invalid padding. The saved text is {abs(delta):,} {unit} {direction} '
                      f'than requested. {detail}')
    assert detail
    return dict(title=task['title'], state=state, verdict=SCENE_MARKS[state][1], note=detail,
                expected=spec['characters'], characters=v.get('characters'), bytes=v.get('decoded_bytes'),
                features=trial['features'], semantic_pass=trial['semantic_success'] if v else None)


def scenes(trials, payloads):
    """Use the same first-copy records for the printed figures and the interactive reader."""
    configs = {name: json.loads((EXP/name/'manifest.json').read_bytes())['config']
               for name in ('scenes192', 'scenes384')}
    small, large = configs.values()
    assert small['tasks'].keys() == large['tasks'].keys()
    items = {}
    for row in payloads:
        key = row['study'], row['id']
        if key[0] in configs:
            row['scene'] = items[key] = scene_record(key, trials[key], configs[key[0]])
    assert len(items) == 24
    table = []
    for task, prompt in small['tasks'].items():
        other = large['tasks'][task]
        assert prompt['features'] == other['features']
        assert re.sub(r'\d+', '#', prompt['prompt']) == re.sub(r'\d+', '#', other['prompt'])
        title = {'019':'Village', '020':'Sunset'}.get(task, prompt['title'])
        cells = []
        for study, config in configs.items():
            marks = []
            for i in (1, 2, 3):
                k = f'{task}-{i}'
                item = items[study,k]
                state = item['state']
                glyph, label = SCENE_MARKS[state]
                desc = f"{item['title']}, {config['spec']['width']} pixels, attempt {i}, {label}"
                marks.append(f'<button type="button" disabled data-trial="{study}/{k}" '
                             f'aria-label="{desc}" aria-haspopup="dialog">'
                             f'<span class="mark {state}">{glyph}</span></button>')
            cells.append(f'<td><div class="marks">{"".join(marks)}</div></td>')
        table.append(f'<tr><th scope="row">{title}</th>{"".join(cells)}</tr>')

    totals = []
    for label, passed, expected in [
        ('Readable', lambda r: r['bytes'] is not None, [5,1]),
        ('Valid files', lambda r: r['state'] == 'pass', [4,1]),
        ('All details', lambda r: r['semantic_pass'], [4,0]),
    ]:
        counts = [sum(bool(passed(r)) for (s,_),r in items.items() if s == name) for name in configs]
        assert counts == expected
        totals.append(f'<tr><th scope="row">{label}</th><td>{counts[0]}/12</td><td>{counts[1]}/12</td></tr>')

    def print_image(study, k, name, alt):
        r = items[study,k]
        features = r['features']
        score = f'{sum(features.values())}/{len(features)}'
        label = f'{name}, {score} details, {r["verdict"]}'
        return (f'<button type="button" class="scene-print" disabled data-trial="{study}/{k}" '
                f'aria-haspopup="dialog" aria-label="{label}. {alt}">'
                f'{picture(study,k,alt)}<span>{name} <small>{score}</small></span></button>')

    prints = [
        print_image('scenes192','018-1','London','A horse draws a carriage past pedestrians under a distant clock tower.'),
        print_image('scenes192','019-2','Mountain village','Steps climb from a bridge through a torii gate toward a shrine.'),
        print_image('scenes192','020-1','Coast I','A black sun sets between a striped lighthouse and a sailboat.'),
        print_image('scenes192','020-2','Coast II','Rays surround a white sun, with two tiny boats near the horizon.'),
    ]
    castles = [
        print_image('scenes192','021-3','192 × 192','A crescent moon above a castle surrounded by conifers.'),
        print_image('scenes384','021-1','384 × 384','A long drawbridge spans the moat. A few trees frame the foreground.'),
    ]
    legend = ''.join(f'<span><i class="mark {state}" aria-hidden="true">{glyph}</i>{label}</span>'
                     for state,(glyph,label) in SCENE_MARKS.items())
    return dict(scenePrints=''.join(prints), castles=''.join(castles), sceneTrials=''.join(table),
                sceneTotals=''.join(totals), sceneLegend=legend)


def pelican_fields():
    """Keep the follow-up download and its scoring separate from the 129 records."""
    records, preview_rows, extra, table = [], [], [], []
    attempts = verify_pelicans()
    brief, = {r['prompt'].split('Target image: ')[1].split(' File:')[0] for r in attempts}
    for group in COUNTS:
        group_rows = [r for r in attempts if r['group'] == group]
        marks = []
        for r in group_rows:
            key = r['key']
            fmt, n, raw = r['fmt'], r['n'], r['transcript']
            state = 'pass' if r['valid'] else 'fail'
            note = ''
            if r['valid']:
                verdict = 'Valid file'
                note = ('The wing stops short of the handlebars. We counted the bird as riding.'
                        if not r['review']['wing_to_bar'] else
                        'The reviewer identified the bill and pouch, bicycle frame, two wheels and riding pose.')
                preview_rows.append(dict(study='pelican', id=key, characters=r['chars'],
                                         format=fmt, strict_file=True, pillow_readable=True))
                if fmt == 'PPM' and n < 72:
                    extra.append(picture('pelican', key, f'Pelican riding a bicycle, {n} pixels, attempt {r["slot"]}'))
            elif r['bytes'] is not None:
                verdict = 'Invalid header'
                assert key == 'ppm54_1' and base64.b64decode(raw)[12] == 8
                note = 'The file has the right byte count. Its header ends with 0x08 where it needs a line feed (0x0A).'
            else:
                verdict = 'Base64 failed'
                bad = re.search('[^A-Za-z0-9+/=]', raw)
                note = (f'The first character outside the Base64 alphabet is U+{ord(bad[0]):04X} '
                        f'at position {bad.start()+1:,}.')
                if r['whitespace_only']:
                    count = raw.count(' ')
                    label = 'one space' if count == 1 else f'{count} spaces'
                    note += f' Ignoring {label} yields a valid file. We scored the original as a failure.'
            scene = dict(title='Pelican', format=fmt, side=n, state=state, verdict=verdict,
                         note=note, characters=r['chars'], expected=r['expected_chars'], bytes=r['bytes'])
            records.append(dict(study='pelican', id=key, prompt=r['prompt'], transcript=raw,
                                audit=r['tool_use'], prompt_sha256=r['prompt_sha256'],
                                transcript_sha256=r['raw_sha256'], scene=scene, review=r['review']))
            label = f'{fmt} {n}, attempt {r["slot"]}, {verdict}'
            marks.append(f'<button type="button" data-trial="pelican/{key}" disabled '
                         f'aria-label="{label}" aria-haspopup="dialog">'
                         f'<span class="mark {state}">{SCENE_MARKS[state][0]}</span></button>')
        first = group_rows[0]
        table.append(f'<tr><th scope="row">{first["fmt"]} {first["n"]}</th>'
                     f'<td>{first["expected_chars"]:,}</td><td><div class="marks">{"".join(marks)}</div></td>'
                     f'<td>{sum(r["valid"] for r in group_rows)}/3</td></tr>')
    reply = next(r['transcript'] for r in attempts if r['key'] == 'pbm384_2')
    bundle = json.dumps(records, ensure_ascii=False, indent=2).encode()
    fields = dict(pelicanBrief=html.escape(brief), pelicanRows=''.join(table),
                  otherPelicans=''.join(extra), beforeSpace=reply[10638:10650],
                  afterSpace=reply[10651:10663],
                  spacePreview=uri(PELICANS/'diagnostics/pbm384_2-whitespace.png', 'image/png'),
                  pelicanRecords='data:application/json;base64,' + base64.b64encode(bundle).decode())
    return fields, preview_rows


def share_fields(rows, article_url):
    if article_url:
        address = urlsplit(article_url)
        if (address.scheme != 'https' or not address.hostname or address.username is not None
                or address.query or address.fragment):
            raise ValueError('Provide an HTTPS article URL without credentials, query or fragment')
    # Only the article has a social card. The offline copy embeds that same PNG.
    source = json.loads((HERE/'posts.json').read_text())
    results = {r['study']+'/'+r['id']:r for r in rows}
    items = {}
    for key, (name, title, post) in source.items():
        assert re.fullmatch(r'[a-z0-9-]+', name)
        assert 0 < len(post) <= 250 and not re.search(r'https?://|file:|www\.', post)
        item = dict(name=name, title=title, post=post)
        if key != 'article':
            r = results[key]
            assert r['pillow_readable']
            item.update(chars=r['characters'], format=r['format'], valid=r['strict_file'])
        items[key] = item
    assert len({s['name'] for s in items.values()}) == len(items)
    return dict(
        shareData=json.dumps(items, ensure_ascii=False).replace('<', r'\u003c'),
        cover=uri(HERE/'og.png','image/png'),
        ogImage=html.escape(urljoin(article_url, 'og.png')),
        canonical=f'<link rel="canonical" href="{html.escape(article_url)}">\n' if article_url else '',
        ogUrl=f'<meta property="og:url" content="{html.escape(article_url)}">' if article_url else '',
        ogTitle=html.escape(items['article']['title']),
        ogDescription=html.escape(items['article']['post']),
        shareScript=(HERE/'share.js').read_text())


def build(article_url=''):
    verify()
    trials = dict(archive())
    circles = [trials['phase_01', f'001-{i}']['raw'] for i in (1, 2, 3)]
    assert circles[0] == circles[2] != circles[1]
    assert len({trials['phase_01', f'010-{i}']['raw'] for i in (1, 2, 3)}) == 3
    observations = csv_data(trials)
    header, rows, line16 = demo(trials['phase_01','008-2'])
    camera_prompt = trials['phase_01','008-2']['prompt']
    coast_prompt = trials['p6_search','015-3']['prompt']
    def target(prompt):
        return html.escape(prompt.split('Target image:')[1].split('File specification:')[0].strip())
    payloads = []
    for (study, key), trial in trials.items():
        assert digest(trial['prompt'].encode()) == trial['prompt_sha256']
        payloads.append(dict(study=study, id=key, prompt=trial['prompt'],
                             prompt_sha256=trial['prompt_sha256'], audit=trial['status'],
                             transcript=trial['raw'] if trial['validation'] else None,
                             transcript_sha256=trial.get('response_sha256')))
    scene_fields = scenes(trials, payloads)
    bundle = json.dumps(payloads, ensure_ascii=False, indent=2).encode()
    fields=dict(mitLicense=html.escape((ROOT/'LICENSE').read_text()),
                records='data:application/json;base64,' + base64.b64encode(bundle).decode(),
                prompt=html.escape(camera_prompt), target=target(camera_prompt),
                londonTarget=target(trials['scenes192','018-1']['prompt']),
                castleTarget=target(trials['scenes384','021-1']['prompt']),
                colorPrompt=html.escape(coast_prompt), coastTarget=target(coast_prompt),
                style=(HERE/'style.css').read_text(), interaction=(HERE/'article.js').read_text(),
                first=trials['p6_search','015-3']['raw'][:16],
                header=header, rows=rows, line16=line16, table=coast(trials),
                pngCounts=coast_png_counts(observations),
                camera=uri(EXP/'phase_01/raw/008-2.txt','text/plain'),
                sunset=uri(EXP/'p6_search/raw/015-3.txt','text/plain'),
                ppm=uri(EXP/'p6_search/decoded/015-3.ppm','image/x-portable-pixmap'),
                png=uri(EXP/'extension/decoded/004-1.png','image/png'),
                csv=uri(HERE/'measurements.csv','text/csv'))
    page=(HERE/'article.html.in').read_text()
    page=re.sub(r'\[\[([a-z0-9_]+)/([a-z0-9_-]+)\|([^\]]+)\]\]',lambda m:picture(*m.groups()),page)
    assert '[[' not in page
    fields.update(pixel_comparison(observations))
    fields.update(scene_fields)
    follow_up, pelican_images = pelican_fields()
    fields.update(follow_up)
    fields.update(share_fields(observations + pelican_images, article_url))
    page=Template(page).substitute(fields)
    keys = set(re.findall(r'<img [^>]*data-id="([^"]+)"',page))
    assert keys | {'article'} == json.loads(fields['shareData']).keys()
    (HERE/'index.html').write_text(page)
    print('Verified all frozen checksums, 129 original records, 68 original previews and 21 pelican attempts. Built',len(page.encode()),'bytes.')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--article-url', default='', help='Optional HTTPS address for article metadata only')
    build(parser.parse_args().article_url)
