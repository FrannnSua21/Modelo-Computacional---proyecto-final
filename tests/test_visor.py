import json
import unittest

import numpy as np

from visor import weather
from visor.climate import Climate, aggregate
from visor.surface import Surface
from visor.terrain import Terrain, distance_km
from visor.transformer import forward, predict


class ViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((weather.ROOT / "sample.json").read_bytes())
        cls.terrain = Terrain()
        cls.climate = Climate(cls.terrain, cls.data["elevation"])

    def test_coverage(self):
        terrain = self.terrain
        self.assertEqual(len(terrain.sites), 181)
        self.assertEqual(set(terrain.region), set(range(25)))
        self.assertTrue((terrain.faces >= 0).all())
        self.assertLess(terrain.faces.max(), len(terrain.height))
        field = terrain.field(np.full(181, 20.0), np.zeros(181))
        np.testing.assert_allclose(field, 20 - 0.0065 * terrain.height)

    def test_cache(self):
        data = self.data
        end = weather.validate(data, self.terrain.sites)
        with self.assertRaises(ValueError):
            weather.validate(dict(data, temp=data["temp"][:-1]), self.terrain.sites)
        history = np.array(data["temp"])[:, : end + 1]
        values, mae, base, report = predict(
            history, int(data["fetched"][11:13]), data["elevation"], diagnostics=True
        )
        self.assertEqual(values.shape, (181,))
        self.assertTrue(np.isfinite(values).all())
        self.assertTrue(0 < mae < base)
        self.assertEqual(report["attention"].shape, (181, 12))
        np.testing.assert_allclose(report["attention"].sum(1), 1, atol=1e-6)
        self.assertAlmostEqual(np.abs(history[:, -12:] - report["predictions"]).mean(), mae, places=5)
        self.assertEqual(report["samples"], (history.shape[1] - 24) * 181)

    def test_monthly_history(self):
        c = self.climate
        self.assertEqual(c.months[0], "198101")
        self.assertGreaterEqual(c.months[-1], "202611")
        ids = [int(m[:4]) * 12 + int(m[4:]) for m in c.months]
        np.testing.assert_array_equal(np.diff(ids), 1)
        self.assertTrue(np.all((c.raw > -70) & (c.raw < 55)))
        for month in range(14):
            c.choose(month)
            self.assertEqual(c.baseline.sum(), 30)
            self.assertTrue(np.isfinite(c.areas).all())
            self.assertTrue(np.isfinite(c.sites).all())
            if 0 < month < 13:
                np.testing.assert_allclose(c.grid[0], c.raw[month - 1])
            elif month == 13:
                np.testing.assert_allclose(
                    c.grid[0], np.average(c.raw[:12], axis=0, weights=c.days[:12])
                )
            else:
                np.testing.assert_allclose(
                    c.grid[-1], np.average(c.raw[-12:], axis=0, weights=c.days[-12:])
                )

    def test_spatial_history(self):
        t, c = self.terrain, self.climate
        c.choose(0)
        field = c.field(-1)
        change = c.field(-1, True)
        for i in (20, 25):
            mask = t.region == i if i < 25 else np.ones(len(field), bool)
            weights = np.cos(np.radians(t.coords[mask, 0]))
            self.assertAlmostEqual(c.areas[-1, i], np.average(field[mask], weights=weights))
            self.assertAlmostEqual(
                c.areas[-1, i] - c.areas[c.baseline, i].mean(), np.average(change[mask], weights=weights)
            )
        self.assertAlmostEqual(c.series(t.capitals[20])[-1], field[t.capitals[20]])
        self.assertNotAlmostEqual(c.sites[-1, 20], c.areas[-1, 20])

    def test_live_aggregation(self):
        t = self.terrain
        elev = np.array(self.data["elevation"])
        raw = np.array(self.data["temp"])[:, 0]
        matrix, offset = aggregate(t, t.near, t.weights, elev)
        self.assertAlmostEqual(
            (matrix @ raw + offset)[-1],
            np.average(t.field(raw, elev), weights=np.cos(np.radians(t.coords[:, 0]))),
        )

    def test_geographic_scopes(self):
        for j in range(25):
            city = Surface(self.terrain, "city", j)
            self.assertTrue((city.cover[city.sources] == 50).all())
            self.assertGreater(len(city.sources), 40)
            self.assertEqual(city.visible.sum(), 1)
            area = Surface(self.terrain, "region", j)
            self.assertTrue((area.region == j).all())
            self.assertTrue(np.all((area.faces >= 0) & (area.faces < len(area.xyz))))
            self.assertGreater(len(area.faces), 0)

    def test_local_series_matches_both_map_layers(self):
        terrain = self.terrain
        t = np.array(self.data["temp"])[:, :3]
        elev = self.data["elevation"]
        field = terrain.field(t[:, 1], elev)
        delta = terrain.field(t[:, 1] - t[:, 0], elev) - terrain.field(np.zeros(181), elev)
        for hit in terrain.site_ids:
            local = terrain.series(hit, t, elev)
            self.assertAlmostEqual(local[1], field[hit])
            self.assertAlmostEqual(local[1] - local[0], delta[hit])

    def test_comparison_distance(self):
        a, b = self.terrain.sites[[7, 14]]
        self.assertEqual(distance_km(a, a), 0)
        self.assertAlmostEqual(distance_km(a, b), distance_km(b, a))
        self.assertTrue(550 < distance_km(a, b) < 600)

    def test_attention_gradients(self):
        rng = np.random.default_rng(0)
        x = rng.normal(size=(5, 12, 8))
        y = rng.normal(size=5)
        params = [rng.normal(0, 0.2, (8, 8)) for _ in range(4)] + [rng.normal(size=8) for _ in range(2)]
        grads = forward(x, params, y)
        for p, grad in zip(params, grads):
            direction = rng.normal(size=p.shape)
            step = 1e-6 * direction
            p += step
            hi = np.mean((forward(x, params) - y) ** 2)
            p -= 2 * step
            lo = np.mean((forward(x, params) - y) ** 2)
            p += step
            self.assertAlmostEqual((hi - lo) / 2e-6, np.sum(direction * grad), places=5)


if __name__ == "__main__":
    unittest.main()
