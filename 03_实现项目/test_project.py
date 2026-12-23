import unittest
from dataclasses import replace
from math import log2
from codec import cache, encode, decode, HEADER
from model import joint, evaluate, sample, SCENES, histogram, fold
from main import run


class ProjectTests(unittest.TestCase):
    def test_bound(self):
        for p in (0, .1, .2, .4, .5):
            base, mi, best = evaluate(joint('uniform', p))
            value = 1+sum(q*log2(q) for q in (p, 1-p) if q)
            self.assertAlmostEqual(base, 3)
            self.assertAlmostEqual(max(mi.values()), value)
            self.assertEqual(len(best), 70 if p == 0 else 256 if p == .5 else 6)
            for m in range(256):
                self.assertAlmostEqual(mi[m], mi[255-m])

    def test_exact_models(self):
        for scene,m in zip(SCENES, (240,170,254,232)):
            matrix = joint(scene)
            self.assertAlmostEqual(sum(map(sum,matrix)), 1)
            self.assertIn(m, evaluate(matrix)[2])

    def test_cache_budget(self):
        self.assertEqual(len(cache(bytes(8192), 240).data), 1024)
        self.assertEqual(cache(bytes(range(8)), 240).data, b'\x0f')
        self.assertEqual(HEADER.size, 77)

    def test_all_masks(self):
        old, new = sample(joint('shared'), 113, 4)
        counts = histogram(old, new)
        for m in range(256):
            f = [k+1 for row in fold(counts, m) for k in row]
            frame = encode(cache(old, m), new, f)
            self.assertEqual(decode(cache(old, m), frame), new)

    def test_skew_and_boundaries(self):
        for n in [1, 7, 8, 9, 4097]:
            c = cache(bytes(n), 240)
            for y in (bytes(n), bytes([7])*n):
                self.assertEqual(decode(c, encode(c, y, ([990000]+[1]*7)*2)), y)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            cache(b'', 0)
        with self.assertRaises(ValueError):
            cache(b'\x08', 240)
        c = cache(bytes(32), 240)
        frame = encode(c, bytes(32), [90]+[1]*14+[90])
        for bad in (frame[:-1], frame[:40], frame+b'0', frame[:9]+b'0000'+frame[13:]):
            with self.assertRaises(ValueError):
                decode(c, bad)
        with self.assertRaises(ValueError):
            decode(replace(c, mask=170), frame)
        with self.assertRaises(ValueError):
            decode(replace(c, data=bytes([255])*4), frame)

    def test_no_test_leakage(self):
        a, b = [run('sparse', 1000, n, 51) for n in (31, 300)]
        self.assertEqual(a['chosen'], b['chosen'])
        self.assertEqual(a['ranking'], b['ranking'])


if __name__ == '__main__':
    unittest.main()
