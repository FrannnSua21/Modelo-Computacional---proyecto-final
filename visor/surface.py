"""Geometría de la vista nacional, de un departamento o del entorno de una capital."""

import numpy as np

from .weather import ROOT


class Surface:
    def __init__(self, t, scope, city):
        self.scope = scope
        self.city = city
        if scope == "city":
            self.urban(t, city)
            return
        self.ids = np.arange(len(t.xyz)) if scope == "country" else np.flatnonzero(t.region == city)
        ids = self.ids
        self.xyz = t.xyz[ids].copy()
        self.light = t.light[ids]
        self.altitude = t.height[ids]
        self.cover = np.zeros(len(ids))
        self.border = t.border[ids]
        self.region = t.region[ids]
        self.sites = t.xyz[t.site_ids].copy()
        # Colocar también las islas y localidades costeras en su coordenada exacta.
        if t.places:
            self.sites[:, 0] = (t.sites[:, 1] + 75) * 0.985
            self.sites[:, 1] = 9.4 + t.sites[:, 0]
        if scope == "country":
            self.faces = t.faces
            self.visible = np.ones(len(t.sites), bool)
        else:
            self.visible = t.region[t.site_ids] == city
            index = np.full(len(t.xyz), -1, "i")
            index[ids] = np.arange(len(ids))
            triangles = index[t.faces]
            self.faces = triangles[(triangles >= 0).all(1)]
            # Se escala la región de forma independiente para no perder el encuadre.
            lo, hi = self.xyz.min(0), self.xyz.max(0)
            factor = 13 / max(hi[:2] - lo[:2])
            for points in (self.xyz, self.sites):
                points[:, :2] = (points[:, :2] - (lo[:2] + hi[:2]) * 0.5) * factor
                points[:, 2] = (points[:, 2] - lo[2]) * min(2.0, factor)
        self.sources = np.arange(len(ids))

    def urban(self, t, city):
        if city < 25:
            with np.load(ROOT / "cities.npz") as f:
                assert np.allclose(t.sites[city], f["sites"][city])
                z = f["height"][city].astype(float)
                cover = f["land"][city]
                self.km = f["sizes"][city]
        else:
            code = t.places[city]["code"]
            with np.load(ROOT / "localities.npz") as f:
                z = f[code + "height"].astype(float)
                cover = f[code + "land"]
                self.km = f[code + "size"].item()
        n = len(z)
        y, x = np.mgrid[0:n, 0:n]
        self.altitude = z.ravel()
        self.cover = cover.ravel()
        # Altura relativa al punto más bajo. El color de las construcciones es uniforme.
        zz = (z - z.min()) * min(0.002, 2.0 / max(1, np.ptp(z)))
        self.xyz = (
            np.stack([(x / (n - 1) - 0.5) * 14, (0.5 - y / (n - 1)) * 14, zz], axis=-1)
            .reshape(-1, 3)
            .astype("f")
        )
        a = np.arange(n * n, dtype="i").reshape(n, n)[:-1, :-1].ravel()
        self.faces = (a[:, None] + np.array([0, n, 1, 1, n, n + 1], "i")).reshape(-1, 3)
        self.sites = np.zeros((len(t.sites), 3), "f")
        self.sites[city, 2] = zz[n // 2, n // 2]
        self.visible = np.arange(len(t.sites)) == city
        self.region = np.full(n * n, t.places[city]["region"] if t.places else city)
        self.border = np.zeros(n * n)
        dy, dx = np.gradient(z, 1000 * self.km / n)
        self.light = np.clip((1 + 0.65 * (dx + dy)) / np.sqrt(1 + dx**2 + dy**2), 0.52, 1.24).ravel()
        self.sources = np.flatnonzero(self.cover == 50)

    def values(self, v):
        if self.scope == "city":
            return np.full(len(self.xyz), v.delta[self.city] if v.layer == 1 else v.values[self.city])
        return (v.change_field if v.layer == 1 else v.field)[self.ids]
