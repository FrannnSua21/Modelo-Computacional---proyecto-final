"""Descarga regional reproducible de medias mensuales de temperatura a 2 m."""

import json
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np


def build():
    end = date.today().year
    rows = {}
    for west, east in [(-82, -74), (-74.5, -67)]:
        for south, north in [(-10, 0), (-19, -10)]:
            path = Path(f"results/power_{west}_{south}_{end}_{date.today().month}.json")
            if not path.exists():
                q = urlencode(
                    {
                        "parameters": "T2M",
                        "community": "AG",
                        "longitude-min": west,
                        "longitude-max": east,
                        "latitude-min": south,
                        "latitude-max": north,
                        "start": 1981,
                        "end": end,
                        "format": "JSON",
                    }
                )
                with urlopen(
                    "https://power.larc.nasa.gov/api/temporal/monthly/regional?" + q, timeout=120
                ) as r:
                    payload = r.read()
                    json.loads(payload)
                    path.write_bytes(payload)
            data = json.loads(path.read_bytes())
            assert data["header"]["sources"] == ["MERRA2"] and data["parameters"]["T2M"]["units"] == "C"
            for f in data["features"]:
                lon, lat, z = f["geometry"]["coordinates"]
                rows[lat, lon] = (z, f["properties"]["parameter"]["T2M"])
    lats, lons = [np.unique(axis) for axis in zip(*rows)]
    assert np.allclose(np.diff(lats), 0.5) and np.allclose(np.diff(lons), 0.625)
    grid = [rows[lat, lon] for lat in lats for lon in lons]
    keys = [f"{year}{month:02}" for year in range(1981, end + 1) for month in range(1, 13)]
    t = np.array([[row.get(k, -999.0) for k in keys] for _, row in grid]).T
    valid = np.all((t > -70) & (t < 55), axis=1)
    stop = np.flatnonzero(valid)[-1] + 1
    assert valid[:stop].all(), "Faltan meses internos"
    shape = (len(lats), len(lons))
    z = np.array([v for v, _ in grid]).reshape(shape)
    assert (z >= -10).all()
    print(keys[0], keys[stop - 1], shape, t[:stop].min(), t[:stop].max())
    np.savez_compressed(
        "visor/climate.npz",
        lats=lats,
        lons=lons,
        elevation=z,
        months=np.array(keys[:stop]),
        centi=np.rint(t[:stop].reshape(stop, *shape) * 100).astype("int16"),
    )


if __name__ == "__main__":
    build()
