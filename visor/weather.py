import itertools
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np

ROOT = Path(__file__).resolve().parent
LIMA = timezone(timedelta(hours=-5))
CACHE = ROOT / "latest.json"


def current_hour():
    return datetime.now(LIMA).replace(tzinfo=None, minute=0, second=0, microsecond=0)


def download(sites):
    rows = []
    for batch in np.array_split(sites, (len(sites) + 39) // 40):
        query = urlencode(
            {
                "latitude": ",".join(map(str, batch[:, 0])),
                "longitude": ",".join(map(str, batch[:, 1])),
                "hourly": "temperature_2m",
                "past_days": 4,
                "forecast_days": 2,
                "timezone": "America/Lima",
            }
        )
        with urlopen("https://api.open-meteo.com/v1/forecast?" + query, timeout=35) as response:
            rows.extend(json.load(response))
    times = rows[0]["hourly"]["time"]
    if len(rows) != len(sites) or any(
        r["hourly"]["time"] != times
        or r["utc_offset_seconds"] != -18000
        or r["hourly_units"]["temperature_2m"] != "°C"
        for r in rows
    ):
        raise ValueError("Respuesta incompleta")
    return {
        "sites": sites.tolist(),
        "time": times,
        "temp": [r["hourly"]["temperature_2m"] for r in rows],
        "elevation": [r["elevation"] for r in rows],
        "fetched": current_hour().isoformat(),
    }


def validate(data, sites):
    t = np.array(data["temp"], float)
    dates = [datetime.fromisoformat(d) for d in data["time"]]
    if (
        data["sites"] != sites.tolist()
        or t.shape != (len(sites), len(dates))
        or not np.all((t > -90) & (t < 65))
        or not np.isfinite(np.array(data["elevation"], float)).all()
        or any(b - a != timedelta(hours=1) for a, b in itertools.pairwise(dates))
        or datetime.fromisoformat(data["fetched"]) not in dates[72:]
    ):
        raise ValueError("Serie meteorológica inválida")
    return dates.index(datetime.fromisoformat(data["fetched"]))


def update(sites, path=CACHE):
    data = download(sites)
    validate(data, sites)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, separators=(",", ":")), encoding="utf8")
    tmp.replace(path)
    return data


if __name__ == "__main__":
    print(update(np.load(ROOT / "peru.npz")["sites"], ROOT / "sample.json")["fetched"])
