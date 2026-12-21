"""Controles del catálogo, las proyecciones y el Transformer utilizado por WebGL."""

import gzip
import json
import unittest

import numpy as np

from visor.browser import Atlas
from visor.surface import Surface
from visor.temporal import network


class AtlasWebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = Atlas(True)

    def test_catalog(self):
        terrain = self.a.terrain
        self.assertEqual(len(terrain.sites), 395)
        self.assertEqual(len({p["code"] for p in terrain.places}), 293)
        puno = [p for p in terrain.places if p["region"] == 20]
        self.assertEqual(len(puno), 110)
        self.assertEqual(len({p["province"] for p in puno}), 13)
        for j, p in enumerate(terrain.places):
            self.assertEqual(terrain.region[terrain.site_ids[j]], p["region"])
            if j >= 25:
                s = Surface(terrain, "city", j)
                self.assertTrue(len(s.sources) > 0)
                self.assertEqual(s.region[0], p["region"])

    def test_projection_and_trace(self):
        a = self.a
        for p, i in [(-1, 0), (-1, 24), (14, 549), (13, 44)]:
            packet = gzip.decompress(a.projection(a.version, p, i))
            n = int.from_bytes(packet[:4], "little")
            meta = json.loads(packet[4 : 4 + n])
            self.assertEqual(len(packet) - 4 - n, 4 * len(a.terrain.xyz))
            for scope, j in [("city", 176), ("region", 20), ("country", 0)]:
                trace = json.loads(a.trace(p, i, scope, j))
                self.assertAlmostEqual(
                    trace["prediction"],
                    meta["values" if scope == "city" else "areas"][
                        25 if scope == "country" else j
                    ],
                )
                np.testing.assert_allclose(np.sum(trace["heads"], axis=1), 1, atol=1e-6)
                self.assertEqual(trace["parameters"], 336)
                self.assertAlmostEqual(
                    trace["mae"],
                    np.abs(np.subtract(trace["predictions"], trace["actual"])).mean(),
                )

    def test_calendar(self):
        a = self.a
        self.assertEqual(json.loads(a.trace(14, 0, "city", 20))["missing"], 11)
        self.assertTrue(json.loads(a.trace(14, 11, "city", 20))["training"])
        self.assertFalse(json.loads(a.trace(14, 239, "city", 20))["training"])
        for i in range(12):
            c = a.climate
            np.testing.assert_allclose(c.normal[i], c.raw[120 + i : 480 : 12].mean(0))
        self.assertEqual(a.hourly.cutoff, len(a.hourly.series) - 24)

    def test_two_head_gradient(self):
        rng = np.random.default_rng(1)
        x = rng.normal(size=(4, 12, 8))
        y = rng.normal(size=4)
        params = [p.astype(float) for p in self.a.hourly.params]
        for p, grad in zip(params, network(x, params, y)):
            d = rng.normal(size=p.shape)
            p += 1e-6 * d
            pos = np.mean((network(x, params)[0] - y) ** 2)
            p -= 2e-6 * d
            neg = np.mean((network(x, params)[0] - y) ** 2)
            p += 1e-6 * d
            self.assertAlmostEqual((pos - neg) / 2e-6, np.sum(d * grad), places=5)
