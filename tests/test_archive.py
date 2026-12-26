"""Use archived examples for regressions. No generated or repaired image fixtures."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from verify import ROOT, decode, file_valid, open_image, verified_rows
from summarize import counts


def read(path):
    return (ROOT/'experiments'/path).read_bytes()


class ValidationTests(unittest.TestCase):
    def test_canonical_camera(self):
        text = read('phase_01/raw/008-2.txt')
        data, canonical = decode(text)
        self.assertTrue(canonical)
        self.assertEqual(len(text), 396)
        self.assertEqual(len(data), 297)
        self.assertTrue(file_valid(data, 'PBM', 48))

    def test_whitespace_and_lookalikes(self):
        for path in ['scenes192/raw/018-2.txt', 'scenes384/raw/019-3.txt']:
            self.assertEqual(decode(read(path)), (None, False))

    def test_openable_is_insufficient(self):
        for path, fmt, side in [('scenes192/decoded/021-3.pbm', 'PBM', 192),
                                ('p6_search/decoded/015-2.ppm', 'PPM', 60),
                                ('png1024/decoded/006-2.png', 'PNG', 1024)]:
            data = read(path)
            self.assertIsNotNone(open_image(data, fmt))
            self.assertFalse(file_valid(data, fmt, side))

    def test_png_control(self):
        self.assertTrue(file_valid(read('extension/decoded/004-1.png'), 'PNG', 24))

    def test_inventory(self):
        rows = [a for _,a in verified_rows()]
        self.assertEqual(counts(rows), [129,123,84,68,64,59])
        self.assertEqual(len({r['prompt_sha256'] for r in rows}), 44)
        self.assertEqual(sum(not r['received'] for r in rows), 6)


if __name__ == '__main__':
    unittest.main()
