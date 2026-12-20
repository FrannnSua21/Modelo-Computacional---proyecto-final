"""Servidor del visor WebGL. Sólo expone el atlas en la interfaz de bucle local."""

import argparse
import gzip
import json
import threading
import time
import webbrowser
from datetime import datetime
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import numpy as np

from . import weather
from .climate import Climate, aggregate
from .surface import Surface
from .terrain import REGIONS, Terrain
from .temporal import Temporal

WEB = weather.ROOT / "web"
CACHE = weather.ROOT / "web_latest.json"
STATIC = {
    "index.html": "text/html",
    "style.css": "text/css",
    "app.js": "text/javascript",
    "map.js": "text/javascript",
    "camera.js": "text/javascript",
    "clouds.js": "text/javascript",
    "network.js": "text/javascript",
    "logo.svg": "image/svg+xml",
}


def encode(data):
    return json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False, default=lambda a: a.tolist()
    ).encode()


def pack(metadata, *arrays):
    head = encode(metadata)
    head += b" " * (-len(head) % 4)
    return len(head).to_bytes(4, "little") + head + b"".join(a.tobytes() for a in arrays)


def geometry(t, scope, city):
    s = Surface(t, scope, city)
    flags = np.where(s.cover == 50, 1, np.where(s.cover == 80, -1, 0))
    vertices = np.column_stack((s.xyz, s.altitude, s.light, s.border, flags, s.region)).astype("<f4")
    # Aristas expuestas para las paredes laterales de la malla.
    edges = np.vstack([s.faces[:, pair] for pair in ([0, 1], [1, 2], [2, 0])]).astype(np.int64)
    _, ix, n = np.unique(
        edges.min(1) * len(vertices) + edges.max(1), return_index=True, return_counts=True
    )
    edges = edges[ix[n == 1]]
    ids = s.ids if scope != "city" else np.empty(0)
    info = {
        "vertices": len(vertices),
        "indices": s.faces.size,
        "edges": edges.size,
        "sites": s.sites,
        "visible": s.visible,
        "km": getattr(s, "km", None),
    }
    return pack(info, vertices, s.faces.astype("<u4"), edges.astype("<u4"), ids.astype("<u4"))


class Atlas:
    def __init__(self, offline):
        self.offline = offline
        self.terrain = t = Terrain(json.loads((weather.ROOT / "places.json").read_bytes()))
        self.lock = threading.RLock()
        self.busy = False
        self.source = "Copia local"
        self.attempt = 0
        self.version = 0
        for path in (CACHE, weather.ROOT / "web_sample.json"):
            try:
                data = json.loads(path.read_bytes())
                weather.validate(data, t.sites)
                self.load(data)
                break
            except (OSError, ValueError, TypeError, KeyError, IndexError):
                if path.name == "web_sample.json":
                    raise
        climate = self.climate
        self.monthly = Temporal(climate.raw, climate.z, monthly=True)
        self.month_normals = climate.raw[120:480].reshape(30, 12, -1).mean(0)
        self.mesh = lru_cache(maxsize=4)(self._mesh)
        self.grid = lru_cache(maxsize=12)(self._grid)
        self.projection = lru_cache(maxsize=6)(self._projection)
        self.context = gzip.compress(np.load(weather.ROOT / "context.npz")["texture"].tobytes(), 1)

    def load(self, data):
        t = self.terrain
        end = weather.validate(data, t.sites)
        hist = np.asarray(data["temp"])[:, : end + 1]
        elev = np.asarray(data["elevation"])
        date = datetime.fromisoformat(data["fetched"])
        model = Temporal(hist.T, elev, hour=date.hour)
        readings = hist[:, -26:].T
        matrix, offset = aggregate(t, t.near, t.weights, elev)
        climate = Climate(t, elev)
        with self.lock:
            self.date = date
            self.elev = elev
            self.live = readings
            self.areas = readings @ matrix.T + offset
            self.matrix, self.offset = matrix, offset
            self.hourly = model
            self.climate = climate
            self.version += 1

    def refresh(self, force=False):
        with self.lock:
            if (
                self.offline
                or self.busy
                or time.monotonic() - self.attempt < 60
                or (not force and self.date == weather.current_hour())
            ):
                return
            self.busy = True
            self.attempt = time.monotonic()

        def worker():
            try:
                self.load(weather.update(self.terrain.sites, CACHE))
                self.source = "Actualizado"
            except (
                OSError,
                ValueError,
                RuntimeError,
                KeyError,
                IndexError,
                TypeError,
                ArithmeticError,
            ) as exc:
                print("Se mantiene la última descarga válida.", exc, flush=True)
                self.source = "Copia local"
            finally:
                self.busy = False

        threading.Thread(target=worker, daemon=True).start()

    def _mesh(self, scope, city):
        return gzip.compress(geometry(self.terrain, scope, city), 1)

    def choose(self, period):
        if period != -1 and self.climate.month != period:
            self.climate.choose(period)

    def series(self, period):
        with self.lock:
            self.choose(period)
            c = self.climate
            result = {
                "version": self.version,
                "source": self.source,
                "date": self.date.isoformat(),
                "cities": [p["name"] for p in self.terrain.places],
                "places": self.terrain.places,
                "regions": REGIONS,
                "coords": self.terrain.sites,
                "elev": self.elev,
                "live": self.live,
                "liveAreas": self.areas,
                "siteRegions": self.terrain.region[self.terrain.site_ids],
                "period": period,
                "values": self.live[1:] if period == -1 else c.sites.round(5),
                "areas": self.areas[1:] if period == -1 else c.areas.round(5),
            }
            if period != -1:
                result.update(
                    years=c.years,
                    periods=c.periods,
                    caption=c.caption,
                    climateEnd=len(c.months) - 1,
                    frames=c.frames,
                    normal=c.site_normal,
                    areaNormal=c.area_normal,
                )
            return encode(result)

    def _grid(self, version, period, i):
        t = self.terrain
        if period == -1:
            if not 0 <= i <= 24:
                raise ValueError
            temp = t.field(self.live[i + 1], self.elev)
            delta = ((self.live[i + 1] - self.live[i])[t.near] * t.weights).sum(1)
        else:
            self.choose(period)
            if not 0 <= i < len(self.climate.years):
                raise ValueError
            temp = self.climate.field(i)
            delta = self.climate.field(i, anomaly=True)
        return gzip.compress(np.rint(np.column_stack((temp, delta)) * 100).astype("<i2").tobytes(), 1)

    def grid_for(self, period, i):
        with self.lock:
            return self.grid(self.version, period, i)

    def model_frame(self, period, i):
        if period == -1:
            if not 0 <= i <= 24:
                raise ValueError
            return self.hourly, len(self.hourly.series) - 25 + i
        self.choose(period)
        if not 0 <= i < len(self.climate.frames):
            raise ValueError
        return self.monthly, int(self.climate.frames[i])

    def trace(self, period, i, scope, j):
        with self.lock:
            model, end = self.model_frame(period, i)
            if end < 11:
                return encode(dict(missing=11 - end))
            c = self.climate
            if scope == "city":
                weights = np.zeros(len(model.elevation))
                if model.monthly:
                    ix, w, off = c.points
                    weights[ix[j]] = w[j]
                    offset = off[j]
                else:
                    weights[j], offset = 1, 0
            else:
                k = 25 if scope == "country" else j
                weights, offset = (
                    (c.matrix[k], c.correction[k])
                    if model.monthly
                    else (self.matrix[k], self.offset[k])
                )
            return encode(model.trace(end, weights, offset))

    def _projection(self, version, period, i):
        model, end = self.model_frame(period, i)
        field, _ = model.infer(end)
        t, c = self.terrain, self.climate
        if model.monthly:
            delta = field - self.month_normals[(end + 1) % 12]
            ix, w, off = c.points
            meta = dict(
                values=(field[ix] * w).sum(1) + off,
                areas=c.matrix @ field + c.correction,
                diffs=(delta[ix] * w).sum(1),
                areaDiffs=c.matrix @ delta,
            )
            temp = (field[c.ix] * c.w).sum(1) + c.offset
            change = (delta[c.ix] * c.w).sum(1)
        else:
            delta = field - model.series[end]
            meta = dict(
                values=field,
                areas=self.matrix @ field + self.offset,
                diffs=delta,
                areaDiffs=self.matrix @ delta,
            )
            temp = t.field(field, self.elev)
            change = (delta[t.near] * t.weights).sum(1)
        return gzip.compress(
            pack(meta, np.rint(np.column_stack((temp, change)) * 100).astype("<i2")), 1
        )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, mime="application/octet-stream", compressed=False):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'",
        )
        if compressed:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host:
            return self.send_error(403)
        url = urlsplit(self.path)
        name = url.path[1:] or "index.html"
        q = parse_qs(url.query)
        atlas = self.server.atlas
        try:
            if name in STATIC:
                return self.reply((WEB / name).read_bytes(), STATIC[name] + "; charset=utf-8")
            if name == "status":
                atlas.refresh()
                return self.reply(
                    encode(
                        {
                            "version": atlas.version,
                            "busy": atlas.busy,
                            "source": atlas.source,
                            "offline": atlas.offline,
                        }
                    ),
                    "application/json",
                )
            if name == "context":
                return self.reply(atlas.context, compressed=True)
            if name in ("mesh", "trace"):
                scope = q["scope"][0]
                city = int(q["city"][0])
                if scope not in ("country", "city", "region") or city not in range(
                    len(atlas.terrain.places) if scope == "city" else 25
                ):
                    raise ValueError
                if name == "mesh":
                    return self.reply(
                        atlas.mesh(scope, 0 if scope == "country" else city), compressed=True
                    )
            if name in ("series", "grid", "trace", "projection"):
                period = int(q["period"][0])
                if period not in range(-1, 15):
                    raise ValueError
                if name == "series":
                    return self.reply(gzip.compress(atlas.series(period), 1), "application/json", True)
                i = int(q["i"][0])
                if name == "trace":
                    return self.reply(atlas.trace(period, i, scope, city), "application/json")
                if name == "projection":
                    with atlas.lock:
                        result = atlas.projection(atlas.version, period, i)
                    return self.reply(result, compressed=True)
                return self.reply(atlas.grid_for(period, i), compressed=True)
            self.send_error(404)
        except (KeyError, IndexError, ValueError):
            self.send_error(400)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def do_POST(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (
            self.path != "/refresh"
            or self.headers.get("Origin") != "http://" + host
            or self.headers.get("Host") != host
        ):
            return self.send_error(403)
        self.server.atlas.refresh(force=True)
        self.reply(b"{}", "application/json")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    print("Preparando relieve y Transformer…", flush=True)
    atlas = Atlas(args.offline or args.test)
    if args.test:
        for k in STATIC:
            assert (WEB / k).is_file()
        for scope in ["country", "region", "city"]:
            assert atlas.mesh(scope, 20)
        assert atlas.mesh("city", 176)
        for p in [-1, 0, 1, 13, 14]:
            series = json.loads(atlas.series(p))
            i = len(series["values"]) - 1
            assert atlas.grid_for(p, i)
            assert atlas.trace(p, i, "city", 176)
            assert atlas.projection(atlas.version, p, i)
        print("Atlas WebGL listo")
        return
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.atlas = atlas
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Atlas de Perú   {url}   (Ctrl+C para cerrar)", flush=True)
        if not args.no_browser:
            webbrowser.open_new_tab(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
