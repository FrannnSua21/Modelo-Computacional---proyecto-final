import numpy as np

from .weather import ROOT

REGIONS = [
    "Amazonas",
    "Áncash",
    "Apurímac",
    "Arequipa",
    "Ayacucho",
    "Cajamarca",
    "Callao",
    "Cusco",
    "Huancavelica",
    "Huánuco",
    "Ica",
    "Junín",
    "La Libertad",
    "Lambayeque",
    "Lima",
    "Loreto",
    "Madre de Dios",
    "Moquegua",
    "Pasco",
    "Piura",
    "Puno",
    "San Martín",
    "Tacna",
    "Tumbes",
    "Ucayali",
]
CITIES = [
    "Chachapoyas",
    "Huaraz",
    "Abancay",
    "Arequipa",
    "Ayacucho",
    "Cajamarca",
    "Callao",
    "Cusco",
    "Huancavelica",
    "Huánuco",
    "Ica",
    "Huancayo",
    "Trujillo",
    "Chiclayo",
    "Lima",
    "Iquitos",
    "Puerto Maldonado",
    "Moquegua",
    "Cerro de Pasco",
    "Piura",
    "Puno",
    "Moyobamba",
    "Tacna",
    "Tumbes",
    "Pucallpa",
]


def distance_km(a, b):
    """Distancia de círculo máximo entre dos coordenadas en grados."""
    lat1, lon1 = np.radians(a)
    lat2, lon2 = np.radians(b)
    q = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(np.clip(q, 0, 1)))


class Terrain:
    def __init__(self, catalog=None):
        with np.load(ROOT / "peru.npz") as data:
            grid, self.height, self.sites = (data[k] for k in ("regions", "height", "sites"))
        self.places = catalog["places"] if catalog else []
        if catalog:
            self.sites = np.array(catalog["sites"])
        y, x = np.nonzero(grid)
        self.region = grid[y, x] - 1
        self.coords = np.column_stack((-y / 45, x / 45 - 82))
        self.xyz = np.column_stack(((x / 45 - 7) * 0.985, 9.4 - y / 45, self.height / 6100)).astype(
            "f"
        )
        ids = np.full(grid.shape, -1, dtype="i")
        ids[y, x] = np.arange(len(x))
        a, b, c, d = ids[:-1, :-1], ids[1:, :-1], ids[:-1, 1:], ids[1:, 1:]
        faces = np.stack([a, b, c, c, b, d], axis=-1).reshape(-1, 3)
        self.faces = faces[(faces >= 0).all(1)]
        border = (grid != np.roll(grid, 1, 0)) | (grid != np.roll(grid, 1, 1))
        z = np.zeros_like(grid, dtype=float)
        z[y, x] = self.height
        dy, dx = np.gradient(z / 2450)
        light = (0.98 + 0.66 * (dx + dy)) / np.sqrt(1 + dx**2 + dy**2)
        self.light = np.clip(light[y, x], 0.45, 1.24)
        self.border = border[y, x].astype(float)
        # Vecinos geográficos precalculados por bloques para limitar el uso de memoria.
        neighbors = []
        distances = []
        for block in np.array_split(self.coords, 60):
            dist = (block[:, 0, None] - self.sites[:, 0]) ** 2 + (
                0.985 * (block[:, 1, None] - self.sites[:, 1])
            ) ** 2
            near = np.argpartition(dist, 5, axis=1)[:, :6]
            neighbors.append(near)
            distances.append(np.take_along_axis(dist, near, axis=1))
        self.near = np.vstack(neighbors)
        self.weights = 1 / np.maximum(np.vstack(distances), 1e-7)
        self.weights /= self.weights.sum(1, keepdims=True)
        self.site_ids = []
        for j, (lat, lon) in enumerate(self.sites):
            idx = ids[round(-lat * 45), round((lon + 82) * 45)]
            region = self.places[j]["region"] if j < len(self.places) else (j if j < 25 else None)
            if idx < 0 or (region is not None and self.region[idx] != region):
                candidates = (
                    np.flatnonzero(self.region == region) if region is not None else np.arange(len(x))
                )
                idx = candidates[np.argmin(((self.coords[candidates] - [lat, lon]) ** 2).sum(1))]
            self.site_ids.append(idx)
        self.capitals = self.site_ids[:25]

    def field(self, values, elevation):
        sea = values + 0.0065 * np.asarray(elevation)
        return (sea[self.near] * self.weights).sum(1) - 0.0065 * self.height

    def series(self, hit, history, elev):
        """Reutiliza la interpolación del mapa para una serie en un vértice."""
        near = self.near[hit]
        weights = self.weights[hit]
        correction = 0.0065 * (np.asarray(elev)[near] @ weights - self.height[hit])
        return weights @ history[near] + correction
