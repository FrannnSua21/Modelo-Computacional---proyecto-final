"""Series climáticas y promedios espaciales. Sin consultas durante la visualización."""

from calendar import monthrange

import numpy as np

from .weather import ROOT

MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def aggregate(terrain, indices, weights, source_height):
    """Integra la interpolación una sola vez por región y para todo el país."""
    count = len(source_height)
    areas = np.cos(np.radians(terrain.coords[:, 0]))
    cells = terrain.region.astype(int)[:, None] * count + indices
    matrix = np.bincount(
        cells.ravel(), weights=(areas[:, None] * weights).ravel(), minlength=count * 25
    ).reshape(25, count)
    z = np.bincount(terrain.region, weights=areas * terrain.height)
    matrix = np.vstack([matrix, matrix.sum(0)])
    z = np.append(z, z.sum()) / matrix.sum(1)
    matrix /= matrix.sum(1, keepdims=True)
    return matrix, 0.0065 * (matrix @ source_height - z)


class Climate:
    """Medias MERRA-2 de NASA POWER. Interpolación bilineal y ajuste de altura."""

    def __init__(self, t, elev):
        with np.load(ROOT / "climate.npz") as data:
            self.months = data["months"]
            self.raw = data["centi"].reshape(len(self.months), -1) * 0.01
            self.z = data["elevation"].ravel()
            lats, lons = data["lats"], data["lons"]

        def lookup(coords, height):
            y = (coords[:, 0] - lats[0]) / 0.5
            x = (coords[:, 1] - lons[0]) / 0.625
            n = len(lons)
            r, c = y.astype(int), x.astype(int)
            if np.any((x < 0) | (y < 0) | (c >= n - 1) | (r >= len(lats) - 1)):
                raise ValueError("La malla sale de la cobertura de POWER")
            ix = (r * n + c)[:, None] + [0, 1, n, n + 1]
            a, b = x - c, y - r
            w = np.column_stack(((1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b))
            return ix, w, 0.0065 * ((self.z[ix] * w).sum(1) - height)

        self.ix, self.w, self.offset = lookup(t.coords, t.height)
        self.points = lookup(t.sites, elev)
        self.matrix, self.correction = aggregate(t, self.ix, self.w, self.z)
        self.days = np.array([monthrange(int(d[:4]), int(d[4:]))[1] for d in self.months])
        self.choose(0)

    def choose(self, month):
        self.month = month
        if month == 14:
            frames = np.arange(len(self.months))
            self.grid = self.raw
            self.caption = "Mes a mes"
        elif 1 <= month <= 12:
            frames = np.arange(month - 1, len(self.months), 12)
            self.grid = self.raw[frames]
            self.caption = MONTHS[month - 1].capitalize()
        else:
            # Cada año termina en el último mes común disponible. Ventanas no solapadas.
            frames = (
                np.arange(11, len(self.months), 12)
                if month == 13
                else np.arange(len(self.months) - 1, 10, -12)[::-1]
            )
            self.grid = np.stack(
                [
                    np.average(self.raw[i - 11 : i + 1], axis=0, weights=self.days[i - 11 : i + 1])
                    for i in frames
                ]
            )
            self.caption = (
                "Año natural" if month == 13 else "12 meses a " + MONTHS[int(self.months[-1][4:]) - 1]
            )
        self.frames = frames
        self.years = np.array([int(self.months[i][:4]) for i in frames])

        def label(i):
            return MONTHS[int(self.months[i][4:]) - 1] + " " + self.months[i][:4]

        self.periods = [
            label(i) if 1 <= month <= 12 or month == 14 else label(i - 11) + " – " + label(i)
            for i in frames
        ]
        self.baseline = (self.years >= 1991) & (self.years <= 2020)
        ix, w, z = self.points
        self.sites = (self.grid[:, ix] * w).sum(2) + z
        self.areas = self.grid @ self.matrix.T + self.correction

        def normals(series):
            ref = series[self.baseline]
            if month == 14:
                return ref.reshape(30, 12, -1).mean(0)
            return ref.mean(0)

        self.normal = normals(self.grid)
        self.site_normal = normals(self.sites)
        self.area_normal = normals(self.areas)

    def field(self, index, anomaly=False):
        g = self.grid[index]
        if anomaly:
            reference = self.normal[index % 12] if self.month == 14 else self.normal
            return ((g - reference)[self.ix] * self.w).sum(1)
        return (g[self.ix] * self.w).sum(1) + self.offset

    def series(self, vertex):
        return self.grid[:, self.ix[vertex]] @ self.w[vertex] + self.offset[vertex]
