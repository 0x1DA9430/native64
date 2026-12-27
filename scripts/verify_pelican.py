"""Replay the separate pelican follow-up, preserving the original study totals."""
import json
from pathlib import Path

from PIL import Image

from verify import decode, file_valid, open_image, require, sha


ROOT = Path(__file__).resolve().parents[1] / 'followups' / 'pelican'
COUNTS = {'pbm192': 0, 'pbm288': 1, 'pbm384': 0, 'ppm54': 2,
          'ppm60': 2, 'ppm72': 3, 'ppm96': 1}


def inspect(raw, fmt, n):
    data, canonical = decode(raw)
    pic = open_image(data, fmt) if data is not None else None
    valid = bool(canonical and file_valid(data, fmt, n) and pic and
                 pic.size == (n, n) and pic.mode == ('1' if fmt == 'PBM' else 'RGB'))
    return data, pic, canonical, valid


def verify_pelicans():
    rows = json.loads((ROOT / 'manifest.json').read_bytes())
    keys = [f'{group}_{i}' for group in COUNTS for i in (1, 2, 3)]
    require([r['key'] for r in rows] == keys, 'Pelican inventory')
    files = set()
    for r in rows:
        key = r['key']
        group, slot = key.split('_')
        fmt, n = group[:3].upper(), int(group[3:])
        require((group, int(slot), fmt, n) == (r['group'], r['slot'], r['fmt'], r['n']), key)
        require(r['tool_use'] == 'UNVERIFIED', key)
        prompt = ROOT / 'prompts' / (group + '.txt')
        reply = ROOT / 'raw' / (key + '.txt')
        files.update((prompt, reply))
        raw = reply.read_bytes()
        require(sha(prompt.read_bytes()) == r['prompt_sha256'] and sha(raw) == r['raw_sha256'], key)
        data, pic, canonical, valid = inspect(raw, fmt, n)
        header = (f'P4\n{n} {n}\n' if fmt == 'PBM' else f'P6\n{n} {n}\n255\n').encode()
        size = len(header) + n * ((n + 7) // 8 if fmt == 'PBM' else n * 3)
        require((size, 4 * ((size + 2) // 3)) == (r['expected_bytes'], r['expected_chars']), key)
        require(len(raw.decode()) == r['chars'] and canonical == r['canonical'], key)
        require((data is not None and data.startswith(header)) == r['header'], key)
        require(bool(pic) == r['readable'] and valid == r['valid'], key)
        if data is not None:
            path = ROOT / 'decoded' / (key + '.' + fmt.lower())
            files.add(path)
            require(path.read_bytes() == data and len(data) == r['bytes'] and sha(data) == r['file_sha256'], key)
        else:
            require(r['bytes'] is None and r['file_sha256'] is None, key)
        if pic:
            path = ROOT / 'previews' / (key + '.png')
            files.add(path)
            with Image.open(path) as png:
                require(pic.size == png.size and pic.mode == png.mode and pic.tobytes() == png.tobytes(), key)
        if valid:
            review = r['review']
            require(all(review[k] for k in ('pelican', 'bicycle', 'riding')) and r['match'] is True, key)
            if fmt == 'PPM':
                require(len(set(pic.get_flattened_data())) == r['distinct_rgb'], key)
            else:
                lines = [pic.crop((20, y, n-20, y+1)).tobytes() for y in range(n)]
                pairs = sum(a == b for a, b in zip(lines[::2], lines[1::2]))
                require(pairs == r['equal_inner_row_pairs'] == 144, key)
        else:
            require(r['review'] is None and r['match'] is None, key)
        # Explore sensitivity only after scoring the original string.
        compact = raw.translate(None, b' \t\r\n')
        r['whitespace_only'] = bool(not valid and raw != compact and inspect(compact, fmt, n)[3])
        if key == 'pbm384_2':
            require(raw.count(b' ') == 1 and raw[10650] == 32, key)
            diagnostic = inspect(compact, fmt, n)[1]
            with Image.open(ROOT / 'diagnostics' / 'pbm384_2-whitespace.png') as png:
                require(diagnostic.mode == png.mode and diagnostic.size == png.size and
                        diagnostic.tobytes() == png.tobytes(), key)
        r['prompt'], r['transcript'] = prompt.read_text(), raw.decode()
    actual = {p for folder in ('prompts', 'raw', 'decoded', 'previews')
              for p in (ROOT / folder).iterdir() if p.is_file()}
    require(actual == files, 'Pelican files')
    for group, total in COUNTS.items():
        require(sum(r['valid'] for r in rows if r['group'] == group) == total, group)
    require([r['key'] for r in rows if r['whitespace_only']] ==
            ['pbm192_1', 'pbm192_3', 'pbm384_2', 'pbm384_3', 'ppm60_3'], 'Whitespace diagnostic')
    return rows


if __name__ == '__main__':
    verify_pelicans()
    print('Pelican follow-up verified. 21 replies, 9 valid files, 5 additional whitespace-only diagnostics.')
