"""Genera el catálogo WebGL, la muestra horaria y los recortes de relieve adicionales."""

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np

from visor.weather import ROOT, update

CATALOG = (
    "https://raw.githubusercontent.com/MichaelSuarez0/ubigeos_peru/main/"
    "databases/municipalidades_centros_poblados_2025.csv"
)
cache = Path("results")


def prepare():
    cache.mkdir(exist_ok=True)
    path = cache / "ineicap.csv"
    if not path.exists():
        urlretrieve(CATALOG, path)
    with path.open(encoding="utf-8-sig") as src:
        rows = [
            r for r in csv.DictReader(src) if r["ubigeo"].endswith("01") or r["departamento"] == "Puno"
        ]
    rows.sort(
        key=lambda r: (not r["ubigeo"].endswith("0101"), not r["ubigeo"].endswith("01"), r["ubigeo"])
    )
    places = [
        dict(
            code=r["ubigeo"],
            region=int(r["ubigeo"][:2]) - 1,
            name=r["capital_legal"],
            district=r["distrito"],
            province=r["provincia"],
            kind=r["categoría"],
            lat=round(float(r["latitud"]), 5),
            lon=round(float(r["longitud"]), 5),
        )
        for r in rows
    ]
    assert len({p["code"] for p in places}) == 293
    assert [p["region"] for p in places[:25]] == list(range(25))
    # Se mantienen los centros de los recortes originales de las 25 capitales.
    old = np.load(ROOT / "peru.npz")["sites"]
    for p, (y, x) in zip(places[:25], old):
        p.update(lat=y, lon=x)
    points = np.array([[p["lat"], p["lon"]] for p in places])
    grid = old[25:]
    separated = ((grid[:, None] - points) ** 2).sum(2).min(1) > 0.32**2
    sites = np.concatenate((points, grid[separated]))
    assert len(np.unique(sites, axis=0)) == len(sites)
    print(len(places), "localidades,", len(sites), "consultas", flush=True)
    (ROOT / "places.json").write_text(
        json.dumps(dict(places=places, sites=sites.tolist()), ensure_ascii=False, indent=1),
        encoding="utf8",
    )
    return places, sites


def crop(place):
    from scripts import build_cities as tiles
    import rasterio

    path = cache / ("local-" + place["code"] + ".npz")
    if path.exists():
        return
    km = 15 if place["name"] == "Juliaca" else (9 if place["kind"] == "Ciudad" else 5)
    d = np.linspace(-0.5, 0.5, tiles.N) * km / 111.195
    y, x = place["lat"] - d, place["lon"] + d / np.cos(np.radians(place["lat"]))
    try:
        z = tiles.surface(y, x)
        mask = tiles.cover(y, x)
        if not mask.any():
            raise ValueError("Sin cobertura")
        np.savez_compressed(path, land=mask, height=z, size=km)
        print(place["code"], place["name"], (mask == 50).sum(), flush=True)
    except (OSError, ValueError, rasterio.errors.RasterioError) as error:
        print("Error", place["code"], error, flush=True)


def build(places):
    from scripts import build_cities as tiles

    tiles.N = 192
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(crop, places[25:]))
    # Una entrada por código evita descomprimir el país para abrir una localidad.
    result = {}
    for p in places[25:]:
        with np.load(cache / ("local-" + p["code"] + ".npz")) as data:
            for k, v in data.items():
                result[p["code"] + k] = v
    np.savez_compressed(ROOT / "localities.npz", **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--terrain", action="store_true")
    opts = parser.parse_args()
    places, sites = prepare()
    if opts.sample:
        print(update(sites, ROOT / "web_sample.json")["fetched"])
    if opts.terrain:
        build(places)
