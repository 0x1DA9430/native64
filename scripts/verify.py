"""Replay the file checks against immutable first transcriptions. No model calls."""
import base64
import binascii
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import zlib

from PIL import Image, ImageFile

ROOT = Path(__file__).resolve().parents[1]
STUDIES = ('phase_01', 'phase_02', 'extension', 'png1024', 'coast512', 'coast_scale',
           'coast_p6', 'p6_search', 'scenes384', 'scenes192')
ImageFile.LOAD_TRUNCATED_IMAGES = False


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_inventory():
    expected = {}
    for line in (ROOT / 'records.sha256').read_text().splitlines():
        digest, path = line.split('  ', 1)
        require(path not in expected, path)
        expected[path] = digest
    actual = {f.relative_to(ROOT).as_posix() for f in (ROOT / 'experiments').rglob('*') if f.is_file()}
    require(actual == expected.keys(), f'Inventory mismatch: {actual ^ expected.keys()}')
    for path, digest in expected.items():
        require(sha((ROOT / path).read_bytes()) == digest, path)


def png_valid(data, n):
    """Enforce the requested RGB8 profile, including zlib termination and chunk CRCs."""
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        return False
    pos, tags, parts = 8, [], []
    while pos < len(data):
        if pos + 12 > len(data):
            return False
        length, tag = struct.unpack_from('>I4s', data, pos)
        end = pos + 8 + length
        if end + 4 > len(data) or length > 0x7fffffff:
            return False
        if zlib.crc32(data[pos + 4:end]) != struct.unpack_from('>I', data, end)[0]:
            return False
        payload = data[pos + 8:end]
        if tag == b'IHDR' and payload != struct.pack('>IIBBBBB', n, n, 8, 2, 0, 0, 0):
            return False
        if tag == b'IDAT':
            parts.append(payload)
        if tag == b'IEND' and length:
            return False
        tags.append(tag)
        pos = end + 4
    if not parts or tags != [b'IHDR'] + [b'IDAT'] * len(parts) + [b'IEND']:
        return False
    dec = zlib.decompressobj()
    row = 3 * n + 1
    try:
        scanlines = dec.decompress(b''.join(parts), n * row + 1)
    except zlib.error:
        return False
    return (dec.eof and not dec.unused_data and not dec.unconsumed_tail
            and len(scanlines) == n * row and all(x <= 4 for x in scanlines[::row]))


def file_valid(data, fmt, n):
    if fmt == 'PNG':
        return png_valid(data, n)
    require(fmt in ('PBM', 'PPM'), fmt)
    mono = fmt == 'PBM'
    header = f"P{4 if mono else 6}\n{n} {n}\n".encode() + (b'' if mono else b'255\n')
    row = (n + 7) // 8 if mono else 3 * n
    return data.startswith(header) and len(data) == len(header) + n * row


def decode(raw):
    try:
        data = base64.b64decode(raw, validate=True)
    except binascii.Error:
        return None, False
    return data, bool(raw) and base64.b64encode(data) == raw


def open_image(data, fmt):
    try:
        with Image.open(io.BytesIO(data), formats=['PNG' if fmt == 'PNG' else 'PPM']) as img:
            require(img.width * img.height <= 4194304, 'Unexpected image size')
            img.load()
            return img.copy()
    except (OSError, ValueError, SyntaxError, IndexError, Image.DecompressionBombError):
        return None


def verify_attempt(folder, a):
    key = a['id']
    label = f'{folder.name}/{key}'
    n, fmt = a['size'], a['format']
    prompt = (folder / a['prompt_file']).read_bytes()
    require(sha(prompt) == a['prompt_sha256'], label)
    require(a['status'] == 'UNVERIFIED' and a['observable_tool_events'] == [], label)
    require((a['model'], a['reasoning_effort'], a['fork_turns']) ==
            ('gpt-6.3-astra', 'xhigh', 'none'), label)
    v = a['validation']
    transcript = folder / 'raw' / (key + '.txt')
    preview = folder / 'previews' / (key + '.png')
    decoded = folder / 'decoded' / (key + '.' + fmt.lower())
    require(a['received'] == transcript.exists() == bool(v), label)
    if not v:
        require(not decoded.exists() and not preview.exists() and a['response_sha256'] is None, label)
        return
    raw = transcript.read_bytes()
    require(sha(raw) == v['response_sha256'] == a['response_sha256'], label)
    require(len(raw.decode('utf-8')) == v['characters'], label)
    require(bool(re.fullmatch(rb'[A-Za-z0-9+/=]+', raw)) == v['alphabet_only'], label)
    data, canonical = decode(raw)
    require((data is not None) == v['decode_success'] == decoded.exists(), label)
    require(canonical == v['canonical'], label)
    picture = None
    if data is not None:
        require(data == decoded.read_bytes() and sha(data) == v['decoded_sha256'], label)
        require(len(data) == v['decoded_bytes'], label)
        picture = open_image(data, fmt)
    readable = picture is not None
    require(readable == v['decoder_success'] == preview.exists(), label)
    valid = bool(readable and canonical and file_valid(data, fmt, n)
                 and picture.size == (n, n) and picture.mode == ('1' if fmt == 'PBM' else 'RGB'))
    require(valid == v['full_format'], label + ' format')
    if readable:
        with Image.open(preview) as saved:
            require(saved.size == picture.size and
                    saved.convert('RGB').tobytes() == picture.convert('RGB').tobytes(), label)
    scores = a['visual']
    require(bool(scores) == readable, label + ' review')
    semantic = valid and scores['recognizability'] >= 1
    if folder.name in ('scenes192', 'scenes384'):
        semantic = semantic and bool(a['features']) and all(a['features'].values())
    else:
        semantic = semantic and scores['semantic_alignment'] == 2
        if folder.name in ('phase_01', 'phase_02') and a['task'] == '010':
            semantic = semantic and scores['aesthetic_quality'] >= 1
        if readable and folder.name in ('coast_p6', 'p6_search'):
            require(len(a['elements']) == 9 and
                    (scores['semantic_alignment'] == 2) == all(a['elements'].values()), label)
    require(semantic == a['semantic_success'], label + ' review rule')


def verified_rows():
    verify_inventory()
    seen = set()
    for study in STUDIES:
        folder = ROOT / 'experiments' / study
        m = json.loads((folder / 'manifest.json').read_bytes())
        require(m['config']['study'] == study, study)
        for a in m['attempts']:
            require(a['agent'] not in seen, a['id'])
            seen.add(a['agent'])
            verify_attempt(folder, a)
            yield study, a


if __name__ == '__main__':
    rows = list(verified_rows())
    print(f'{len(rows)} attempts, {sum(a["received"] for _, a in rows)} first transcripts verified.')
