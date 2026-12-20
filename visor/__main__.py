"""Atlas térmico de Perú. Ejecutar con python -m visor."""

import csv
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from queue import SimpleQueue
from threading import Thread

import numpy as np
import pyglet
from pyglet import gl
from pyglet.window import key, mouse

from . import weather
from .atlas import AtlasData
from .render import Renderer
from .terrain import CITIES, REGIONS, Terrain
from .transformer import predict
from .ui import INK, RED, Canvas, Dashboard, MapLabels

SMOKE = "--test" in sys.argv


class Viewer(AtlasData, pyglet.window.Window):
    def __init__(self):
        super().__init__(
            1440,
            840,
            "Perú  /  Atlas térmico 3D",
            resizable=True,
            visible=False,
            config=gl.Config(double_buffer=True, depth_size=24, major_version=3, minor_version=3),
        )
        self.set_minimum_size(980, 690)
        self.terrain = Terrain()
        self.renderer = Renderer()
        self.city = self.site = 20
        self.setup_data()
        self.hit = None
        self.reference = None
        self.layer = 0
        self.index = 24
        self.show_sites = self.focus = self.contours = self.compact = False
        self.labels = self.boundaries = True
        self.ranking = self.cold = self.playing = self.help = False
        self.press = None
        self.last_click = None
        self.capture = False
        self.notice = None
        self.tooltip = None
        self.pointer = None
        self.pending = SimpleQueue()
        self.busy = False
        self.forecast = None
        self.reset_view()
        for path in [weather.CACHE, weather.ROOT / "sample.json"]:
            try:
                self.load(json.loads(path.read_bytes()))
                break
            except (OSError, ValueError, KeyError, TypeError, IndexError):
                if path.name == "sample.json":
                    raise
        self.refresh()
        pyglet.clock.schedule_interval(self.tick, 0.5)
        pyglet.clock.schedule_interval(self.inspect, 0.105)
        pyglet.clock.schedule_interval(self.animate, 0.85)
        if not SMOKE:
            self.set_visible(True)
            self.maximize()

    def load(self, data):
        end = weather.validate(data, self.terrain.sites)
        self.date = datetime.fromisoformat(data["fetched"])
        self.hist = np.array(data["temp"])[:, : end + 1]
        self.elev = data["elevation"]
        self.forecast = None
        self.report = None
        self.prepare()
        self.set_frame(self.index)

    def refresh(self, force=False):
        if self.busy:
            return
        self.busy = True
        request = (
            not SMOKE and "--offline" not in sys.argv and (force or self.date != weather.current_hour())
        )
        self.status = "Actualizando..." if request else "Copia local"
        self.dirty = True

        def work():
            downloaded = False
            try:
                if request:
                    data = weather.update(self.terrain.sites)
                    downloaded = True
                    self.pending.put(data)
                    end = weather.validate(data, self.terrain.sites)
                    hist = np.array(data["temp"])[:, : end + 1]
                    date = datetime.fromisoformat(data["fetched"])
                    elev = data["elevation"]
                else:
                    hist, date, elev = self.hist, self.date, self.elev
            except (
                OSError,
                ValueError,
                KeyError,
                TypeError,
                IndexError,
                RuntimeError,
                ArithmeticError,
            ) as exc:
                print("Se conserva la copia local:", exc)
                hist, date, elev = self.hist, self.date, self.elev
            try:
                self.pending.put((predict(hist, date.hour, elev, diagnostics=True), downloaded))
            except (
                OSError,
                ValueError,
                KeyError,
                TypeError,
                IndexError,
                RuntimeError,
                ArithmeticError,
            ) as exc:
                self.pending.put(exc)

        Thread(target=work, daemon=True).start()

    def tick(self, dt):
        while not self.pending.empty():
            result = self.pending.get()
            if isinstance(result, dict):
                self.load(result)
                continue
            self.busy = False
            self.last_attempt = weather.current_hour()
            self.status = "Copia local"
            if isinstance(result, Exception):
                print(result)
                self.status = "Error del modelo"
            else:
                (self.forecast, self.mae, self.base, self.report), downloaded = result
                if self.page == "model":
                    self.set_frame(25)
                if downloaded and self.date == self.last_attempt:
                    self.status = "Al día"
            self.dirty = True
        if not self.busy and weather.current_hour() != self.last_attempt:
            self.refresh()

    @property
    def map_width(self):
        return self.width if self.compact else self.width - int(np.clip(self.width * 0.246, 336, 412))

    def reset_view(self):
        self.angle, self.pitch, self.zoom = (
            (0.15, 0.68, 1.0) if self.scope == "country" else (0.0, 0.53, 1.0)
        )
        self.pan = np.zeros(2)
        self.dirty = True

    def center(self):
        return np.array([self.map_width * 0.50, self.height * 0.5 - 21])

    def project(self):
        w, h = self.get_size()
        a, b = self.angle, self.pitch
        c, s = np.cos(a), np.sin(a)
        right = np.array([c, -s, 0])
        up = np.array([s * np.cos(b), c * np.cos(b), np.sin(b)])
        depth = -np.cross(right, up) / 24
        self.map_scale = (
            min((self.map_width - 117) / 15.1, (h - 274) / (17.2 * np.cos(b) + 0.85)) * self.zoom
        )
        self.origin = self.center() + self.pan
        if self.scope != "country":
            points = self.surface.xyz
            xx = points @ right.astype("f")
            yy = points @ up.astype("f")
            self.map_scale = min((self.map_width - 163) / np.ptp(xx), (h - 285) / np.ptp(yy)) * self.zoom
            self.origin -= np.array([xx.max() + xx.min(), yy.max() + yy.min()]) * 0.5 * self.map_scale
        center = self.origin
        self.axes = (
            right * self.map_scale * 2 / w,
            up * self.map_scale * 2 / h,
            depth,
            center * 2 / [w, h] - 1,
        )
        self.matrix = np.stack([right * self.map_scale, up * self.map_scale, depth]).astype("f").T
        self.points = self.surface.sites @ self.matrix
        self.points[:, :2] += center
        self.map_labels = MapLabels(self)
        self.projected = None
        self.pointer = self.tooltip = None
        self.moving = False

    def project_xy(self, x, y):
        return self.center() + self.pan + np.array([x, y, 0]) @ self.matrix[:, :2]

    def selection_xy(self, location=None):
        hit, site = (self.hit, self.site) if location is None else location
        if hit is None:
            return self.points[site, :2]
        return self.center() + self.pan + self.terrain.xyz[hit] @ self.matrix[:, :2]

    def zoom_at(self, x, y, ratio):
        new = np.clip(self.zoom * ratio, 0.55, 14)
        self.pan += (np.array([x, y]) - self.center() - self.pan) * (1 - new / self.zoom)
        self.zoom = new
        self.moving = True

    def center_selection(self):
        self.zoom = 3.1
        self.pan[:] = 0
        self.project()
        self.pan = self.center() - self.selection_xy()
        self.moving = True

    def pick(self, x, y):
        if self.scope == "city":
            return None
        if self.show_sites:
            nearest = min(
                self.map_labels.markers, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2, default=None
            )
            if nearest and np.hypot(nearest[0] - x, nearest[1] - y) < 9:
                return None, nearest[2]
        if self.projected is None:
            self.projected = self.surface.xyz @ self.matrix
        pts = self.projected
        u, v = np.array([x, y]) - self.origin
        d = (pts[:, 0] - u) ** 2 + (pts[:, 1] - v) ** 2
        if d.min() < max(28, (self.map_scale / 52) ** 2):
            near = np.flatnonzero(d <= d.min() + max(2, (self.map_scale / 64) ** 2))
            return self.surface.ids[near[pts[near, 2].argmin()]], None
        return None

    def inspect(self, dt):
        if not self.pointer or self.press or self.help:
            return
        x, y = self.pointer
        self.pointer = None
        loc = self.pick(x, y)
        if loc is None:
            self.tooltip = None
            return
        data = self.selection(loc)
        name, source, _, _, alt, _, _ = data
        reading = self.reading(data)
        x = x + 18 if x + 232 < self.map_width else x - 232
        y = y - 95 if y > 190 else y + 18
        tip = self.tooltip = Canvas()
        tip.box(x, y, 214, 78, (*INK, 244), 9)
        tip.text(x + 12, y + 61, name, 10, RED, bold=True)
        tip.text(x + 12, y + 38, f"{reading:.1f} °C    /    {alt:.0f} m", 12, bold=True)
        tip.text(x + 12, y + 15, source, 8)

    def select_map(self, x, y):
        loc = self.pick(x, y)
        if loc is not None:
            hit, site = loc
            if hit is None:
                self.select_site(site)
                return True
            self.hit = hit
            self.city = int(self.terrain.region[self.hit])
            self.national = False
            if self.scope == "country" and self.reference is None:
                self.open_scope("region")
            else:
                self.hit = hit if self.scope == "country" else None
            self.ranking = False
            self.dirty = True
            return True
        return False

    def track(self):
        return 218, (self.map_width - 325) / self.last

    def scrub(self, x, cmd):
        self.playing = False
        if cmd == "chart":
            start = self.map_width + 22
            step = (self.width - start - 22) / self.last
        else:
            start, step = self.track()
        self.set_frame(np.clip(round((x - start) / step), 0, self.last))

    def notify(self, msg):
        self.notice = Canvas()
        self.notice.box(20, 195, 385, 42, INK, 8)
        self.notice.text(32, 216, msg, 10, RED)
        self.until = time.monotonic() + 4

    def output(self, suffix):
        path = Path("results") / datetime.now().strftime(f"atlas_%Y%m%d_%H%M%S_%f.{suffix}")
        path.parent.mkdir(exist_ok=True)
        return path

    def export(self):
        path = self.output("csv")
        stamp = self.date + timedelta(hours=self.index - 24)
        source = "Transformer +1 h" if self.index == 25 else "Open-Meteo"
        if self.historical:
            with path.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(
                    ["periodo", "fuente", "Perú °C"] + [r + " (región)" for r in REGIONS] + CITIES
                )
                for i, period in enumerate(self.climate.periods):
                    writer.writerow(
                        [
                            period,
                            "NASA POWER MERRA-2 ajustado",
                            round(self.climate.areas[i, -1], 3),
                            *self.climate.areas[i, :25].round(3),
                            *self.climate.sites[i, :25].round(3),
                        ]
                    )
            self.notify(f"Guardado en {path}")
            return path
        with path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(
                [
                    "hora_peru",
                    "fuente",
                    "punto",
                    "region",
                    "latitud",
                    "longitud",
                    "altitud_m",
                    "temperatura_C",
                    "cambio_1h_C",
                ]
            )
            for j, (lat, lon) in enumerate(self.terrain.sites):
                region = j if j < 25 else self.terrain.region[self.terrain.site_ids[j]]
                writer.writerow(
                    [
                        stamp.isoformat(),
                        source,
                        CITIES[j] if j < 25 else j + 1,
                        REGIONS[region],
                        lat,
                        lon,
                        self.elev[j],
                        round(self.values[j], 2),
                        round(self.delta[j], 2),
                    ]
                )
        self.notify(f"Guardado en {path}")
        return path

    def on_draw(self):
        self.clear()
        if self.dirty or self.moving:
            self.project()
        if self.dirty:
            self.dashboard = Dashboard(self)
            self.dirty = False
        self.renderer.draw(self)
        self.map_labels.batch.draw()
        self.dashboard.batch.draw()
        if self.tooltip:
            self.tooltip.batch.draw()
        if self.capture:
            path = self.output("png")
            pyglet.image.get_buffer_manager().get_color_buffer().save(str(path))
            self.capture = False
            self.notify(f"Guardado en {path}")
        if self.notice and time.monotonic() < self.until:
            self.notice.batch.draw()

    def on_resize(self, width, height):
        super().on_resize(width, height)
        self.dirty = True

    def command(self, cmd):
        if isinstance(cmd, tuple):
            name, i = cmd
            if name == "layer":
                self.layer = i
                self.update_layer()
            elif name == "city":
                self.select_site(i, drill=True)
            elif name == "page":
                self.open_page(i)
            elif name == "scope":
                self.open_scope(i)
            elif name == "month":
                self.month_step(i)
        elif cmd in ("focus", "contours", "labels", "help"):
            setattr(self, cmd, not getattr(self, cmd))
        elif cmd == "method":
            self.help = "method"
        elif cmd == "effect":
            if self.layer == 0:
                self.effect = (self.effect + 1) % 3
            else:
                self.effect = self.effect or 1
            self.layer = 0
            self.update_layer()
        elif cmd == "compare":
            if self.scope != "country" or self.national:
                self.open_scope("country")
                self.national = False
            if self.reference is None:
                self.reference = (self.hit, self.site)
                self.ranking = self.compact = False
                self.notify("Selecciona otro lugar para comparar las dos curvas")
            else:
                self.reference = None
        elif cmd == "sites":
            self.show_sites = not self.show_sites
        elif cmd == "borders":
            self.boundaries = not self.boundaries
        elif cmd == "panel":
            self.compact = not self.compact
        elif cmd == "play":
            self.playing = not self.playing
        elif cmd in ("rank", "detail"):
            self.ranking = cmd == "rank"
            self.compact = False
        elif cmd in ("hot", "cold"):
            self.cold = cmd == "cold"
        elif cmd == "export":
            self.export()
        elif cmd == "capture":
            self.capture = True
        elif cmd == "reset":
            self.reset_view()
        elif cmd == "flat":
            self.pitch = 0.73 if self.pitch < 0.02 else 0.0
            self.angle = 0.0
            self.pan[:] = 0
            self.zoom = 1.0
        elif cmd in ("plus", "minus"):
            self.zoom_at(*self.center(), 1.25 if cmd == "plus" else 0.8)
        elif cmd in ("prevCity", "nextCity"):
            self.select_site((self.city + (1 if cmd == "nextCity" else -1)) % 25)
        elif cmd == "next":
            self.playing = False
            if self.historical:
                self.set_frame(self.last)
            elif self.forecast is not None:
                self.set_frame(25)
        elif cmd == "refresh":
            self.refresh(force=True)
        self.dirty = True

    def target(self, x, y):
        if self.help:
            return "help"
        if self.page != "model" and 200 <= x <= self.map_width - 90 and 4 <= y <= 63:
            return "timeline"
        cmd = self.dashboard.click(x, y)
        if cmd:
            return cmd
        if 90 < y < self.height - 69 and x < self.map_width:
            return self.map_labels.click(x, y) or "map"
        return None

    def on_mouse_press(self, x, y, button, modifiers):
        self.pointer = self.tooltip = None
        if not hasattr(self, "dashboard"):
            return
        cmd = self.target(x, y)
        self.press = (x, y, cmd)
        if cmd in ("chart", "timeline"):
            self.scrub(x, cmd)

    def on_mouse_release(self, x, y, button, modifiers):
        if not self.press:
            return
        a, b, cmd = self.press
        self.press = None
        if np.hypot(x - a, y - b) > 5 or cmd in (None, "timeline", "chart"):
            return
        if cmd == "map":
            if not self.select_map(x, y):
                return
        else:
            self.command(cmd)
        if cmd == "map" or isinstance(cmd, tuple) and cmd[0] == "city":
            now = time.monotonic()
            if self.last_click and self.scope == "country":
                t, u, v = self.last_click
                if now - t < 0.45 and np.hypot(x - u, y - v) < 8:
                    self.center_selection()
            self.last_click = now, x, y

    def on_mouse_motion(self, x, y, dx, dy):
        if hasattr(self, "dashboard"):
            cmd = self.target(x, y)
            if cmd == "map" and not (x < 282 and y < 184):
                self.pointer = (x, y)
            else:
                self.pointer = self.tooltip = None
            cursor = self.CURSOR_HAND if cmd and cmd != "map" else self.CURSOR_DEFAULT
            if cursor != getattr(self, "cursor_name", None):
                self.cursor_name = cursor
                self.set_mouse_cursor(self.get_system_mouse_cursor(cursor))

    def on_mouse_leave(self, x, y):
        self.pointer = self.tooltip = None

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if not self.press:
            return
        cmd = self.press[2]
        if cmd in ("chart", "timeline"):
            self.scrub(x, cmd)
        elif (
            cmd == "map"
            or isinstance(cmd, tuple)
            and cmd[0] == "city"
            and self.press[0] < self.map_width
        ):
            if buttons & mouse.RIGHT:
                self.pan += [dx, dy]
            else:
                self.angle += dx * 0.008
                self.pitch = np.clip(self.pitch + dy * 0.008, 0, 1.26)
            self.moving = True

    def on_mouse_scroll(self, x, y, sx, sy):
        if self.help:
            return
        if x >= self.map_width:
            self.select_site((self.city - int(sy)) % 25)
        else:
            self.zoom_at(x, y, 1.15**sy)

    def on_key_press(self, k, modifiers):
        if self.help:
            self.command("help")
            return
        commands = {
            key.R: "reset",
            key.F: "focus",
            key.P: "sites",
            key.A: "refresh",
            key.L: "labels",
            key.C: "contours",
            key.TAB: "panel",
            key.SPACE: "play",
            key.H: "help",
            key.B: "compare",
            key.S: "capture",
            key.E: "export",
            key._1: ("layer", 0),
            key._2: ("layer", 1),
            key._3: ("layer", 2),
        }
        if k == key.BACKSPACE:
            self.open_scope("country")
            return
        if k == key.V:
            self.command("effect")
            return
        if self.page == "model" and k in (key.LEFT, key.RIGHT, key.SPACE):
            self.open_page("live")
        if k in commands:
            self.command(commands[k])
        elif k in (key.LEFT, key.RIGHT):
            self.playing = False
            self.set_frame(self.index + (1 if k == key.RIGHT else -1))
        elif k == key.F11:
            self.set_fullscreen(not self.fullscreen)
        elif k == key.ESCAPE:
            if self.fullscreen:
                self.set_fullscreen(False)
            else:
                self.close()


def smoke(v):
    deadline = time.monotonic() + 45
    while v.busy and time.monotonic() < deadline:
        time.sleep(0.05)
        v.tick(0)
    assert v.forecast is not None

    def save(name):
        v.on_draw()
        pyglet.image.get_buffer_manager().get_color_buffer().save(f"results/{name}.png")

    save("preview")
    v.command("effect")
    save("humo")
    v.command("effect")
    v.command("effect")
    v.command(("city", 20))
    assert v.scope == "city" and v.city == 20
    save("puno")
    v.command(("page", "history"))
    save("puno_historia")
    v.command(("scope", "region"))
    assert v.surface.region.min() == v.surface.region.max() == 20
    save("puno_region")
    v.command(("scope", "country"))
    v.command(("layer", 1))
    save("historia")
    v.month_step(1)
    v.set_frame(0)
    assert v.climate.years[v.index] == 1981
    v.command("play")
    v.animate(0.85)
    assert v.index == 1
    v.command(("page", "model"))
    save("transformer")
    v.command("method")
    save("metodo")
    v.command("help")
    v.command(("page", "live"))
    v.command("compare")
    v.select_site(14)
    v.notice = None
    save("comparacion")
    v.command("compare")
    v.on_mouse_motion(30, 40, 1, 1)
    v.set_frame(25)
    v.on_key_press(key.P, 0)
    v.on_draw()
    x, y, _ = next(m for m in v.map_labels.markers if m[2] == 20)
    v.on_mouse_press(x, y, mouse.LEFT, 0)
    v.on_mouse_release(x, y, mouse.LEFT, 0)
    assert v.site == 20
    v.on_key_press(key.P, 0)
    v.command(("layer", 2))
    v.command("contours")
    v.command("rank")
    save("relieve")
    v.command("detail")
    v.command(("layer", 1))
    v.command("flat")
    v.set_frame(15)
    v.on_draw()
    v.pointer = v.points[7, :2].tolist()
    v.inspect(0)
    assert v.tooltip is not None
    v.tooltip = None
    save("cambio")
    v.command("help")
    v.on_draw()
    v.command("help")
    v.command("panel")
    v.command("play")
    v.animate(0.85)
    assert v.index == 16
    v.on_draw()
    v.close()


if __name__ == "__main__":
    viewer = Viewer()
    if SMOKE:
        smoke(viewer)
    else:
        pyglet.app.run(interval=1 / 30)
