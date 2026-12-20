"""Recortes de cobertura terrestre ESA y elevación Terrarium para las capitales."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from threading import get_ident
from urllib.request import urlopen

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling

N = 336
root = Path("results")
sizes = [
    10,
    13,
    11,
    26,
    14,
    15,
    13,
    20,
    9,
    14,
    17,
    18,
    21,
    19,
    38,
    18,
    14,
    13,
    11,
    19,
    14,
    12,
    21,
    12,
    17,
]


def cover(lat, lon):
    out = np.zeros((N, N), np.uint8)
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        GDAL_HTTP_TIMEOUT=60,
        GDAL_HTTP_MAX_RETRY=2,
        GDAL_NUM_THREADS="1",
    ):
        for y in np.unique(np.floor(lat / 3) * 3):
            for x in np.unique(np.floor(lon / 3) * 3):
                tile = f"S{int(-y):02}W{int(-x):03}"
                url = (
                    "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
                    f"ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
                )
                a = np.flatnonzero(np.floor(lon / 3) * 3 == x)
                b = np.flatnonzero(np.floor(lat / 3) * 3 == y)
                with rasterio.open(url) as f:
                    dx, dy = (lon[1] - lon[0]) / 2, (lat[0] - lat[1]) / 2
                    win = f.window(
                        max(x, lon[a[0]] - dx),
                        max(y, lat[b[-1]] - dy),
                        min(x + 3, lon[a[-1]] + dx),
                        min(y + 3, lat[b[0]] + dy),
                    )
                    out[np.ix_(b, a)] = f.read(
                        1, window=win, out_shape=(len(b), len(a)), resampling=Resampling.nearest
                    )
    return out


def surface(lat, lon):
    u = (lon + 180) / 360 * 2048
    v = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) * 1024
    u0, v0 = int(u.min()), int(v.min())

    def tile(x, y):
        p = root / f"urban-{x}-{y}.png"
        if not p.exists():
            with urlopen(
                f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/11/{x}/{y}.png", timeout=40
            ) as r:
                buf = r.read()
                Image.open(BytesIO(buf)).verify()
                # Dos recortes contiguos pueden solicitar la misma tesela a la vez.
                tmp = p.with_suffix(f".{get_ident()}.tmp")
                tmp.write_bytes(buf)
                tmp.replace(p)
        return np.asarray(Image.open(p).convert("RGB"), np.int32)

    rgb = np.vstack(
        [
            np.hstack([tile(i, j) for i in range(u0, int(u.max()) + 1)])
            for j in range(v0, int(v.max()) + 1)
        ]
    )
    z = np.maximum(0, rgb[:, :, 0] * 256 + rgb[:, :, 1] - 32768).astype("f")
    box = ((u.min() - u0) * 256, (v.min() - v0) * 256, (u.max() - u0) * 256, (v.max() - v0) * 256)
    return np.asarray(Image.fromarray(z).resize((N, N), Image.Resampling.BILINEAR, box=box)).astype(
        "int16"
    )


def build(item):
    i, (lat, lon) = item
    p = root / f"urban{i}.npz"
    if p.exists():
        return
    d = np.linspace(-0.5, 0.5, N) * sizes[i] / 111.195
    y, x = lat - d, lon + d / np.cos(np.radians(lat))
    try:
        mask = cover(y, x)
        z = surface(y, x)
        print(i, (mask == 50).sum(), z.min(), z.max(), flush=True)
        assert (mask == 50).sum() > 40
        np.savez_compressed(p, land=mask, height=z)
    except (OSError, ValueError, AssertionError, rasterio.errors.RasterioError) as error:
        print(i, error, flush=True)


if __name__ == "__main__":
    sites = np.load("visor/peru.npz")["sites"][:25]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(build, enumerate(sites)))
    data = [np.load(root / f"urban{i}.npz") for i in range(25)]
    np.savez_compressed(
        "visor/cities.npz",
        sites=sites,
        sizes=sizes,
        land=[d["land"] for d in data],
        height=[d["height"] for d in data],
    )
