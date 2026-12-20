"""Interfaz del atlas. El mapa y los paneles se actualizan por separado."""

from datetime import timedelta

import numpy as np
import pyglet
from pyglet import shapes

from .render import PALETTES, TICKS
from .terrain import CITIES, REGIONS, distance_km

INK = (255, 254, 250)
PANEL = (255, 254, 250)
RAISED = (241, 238, 231)
EDGE = (216, 211, 201)
DULL = (99, 95, 91)
TEXT = (44, 39, 40)
RED = (159, 36, 45)
BLUE = (54, 86, 151)
GOLD = (173, 86, 15)
WHITE = (255, 255, 255)
MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def stamp(date):
    return f"{date.day:02} {MONTHS[date.month - 1]} {date.year}"


class Canvas:
    def __init__(self):
        self.batch = pyglet.graphics.Batch()
        self.items = []
        self.layers = [pyglet.graphics.Group(order=i) for i in range(10)]
        self.actions = []

    def shape(self, cls, *args, c=TEXT, z=1, **kwargs):
        obj = cls(*args, **kwargs, color=c, group=self.layers[z], batch=self.batch)
        self.items.append(obj)
        return obj

    def box(self, x, y, w, h, c=RAISED, r=0, z=1):
        if r:
            self.shape(shapes.RoundedRectangle, x, y, w, h, r, segments=5, c=c, z=z)
        else:
            self.shape(shapes.Rectangle, x, y, w, h, c=c, z=z)

    def dot(self, x, y, r, c, z=3):
        self.shape(shapes.Circle, x, y, r, segments=24, c=c, z=z)

    def line(self, x, y, u, v, c=EDGE, size=1, z=2):
        self.shape(shapes.Line, x, y, u, v, thickness=size, c=c, z=z)

    def text(self, x, y, msg, size=10, c=TEXT, align="left", bold=False, z=5, serif=False):
        obj = pyglet.text.Label(
            str(msg),
            x=round(x),
            y=round(y),
            font_name="Cambria" if serif else "Segoe UI",
            font_size=size,
            weight="bold" if bold else "normal",
            color=(*c, 255),
            anchor_x=align,
            anchor_y="center",
            batch=self.batch,
            group=self.layers[z],
        )
        self.items.append(obj)
        return obj.content_width

    def action(self, x, y, w, h, cmd):
        self.actions.append((x, y, w, h, cmd))

    def click(self, x, y):
        for a, b, w, h, cmd in reversed(self.actions):
            if a <= x < a + w and b <= y < b + h:
                return cmd
        return None

    def button(self, x, y, w, h, label, cmd, selected=False, size=10):
        self.box(x, y, w, h, RED if selected else INK, 4, 2)
        self.text(x + w / 2, y + h / 2 + 1, label, size, INK if selected else TEXT, "center", True)
        self.action(x, y, w, h, cmd)


class MapLabels(Canvas):
    def __init__(self, v):
        super().__init__()
        w, h = v.map_width, v.height
        for lon, lat, label in [
            (-81, -12, "P A C Í F I C O"),
            (-78.4, -1.6, "ECUADOR"),
            (-67.7, -9, "BRASIL"),
            (-67, -16, "BOLIVIA"),
            (-71, -1.8, "COLOMBIA"),
        ]:
            x, y = v.project_xy((lon + 75) * 0.985, lat + 9.4)
            if v.scope == "country" and 140 < x < w - 100 and 176 < y < h - 137 and v.zoom < 2.5:
                self.text(x, y, label, 10, (111, 109, 106), "center", z=0)
        # El orden de prioridad mantiene visible el punto seleccionado.
        self.markers = []
        if v.reference is not None:
            a, b = v.selection_xy(v.reference)
            x, y = v.selection_xy()
            if 0 < a < w and 90 < b < h - 69 and 0 < x < w and 90 < y < h - 69:
                self.line(a, b, x, y, INK, 3, 0)
                self.line(a, b, x, y, GOLD, 1.4, 0)
                self.dot(a, b, 8, INK, 6)
                self.dot(a, b, 5, GOLD, 7)
        selected = v.site if v.hit is None else None
        if v.show_sites:
            for j, (x, y, _) in enumerate(v.points):
                if v.surface.visible[j] and 65 < x < w - 16 and 110 < y < h - 75:
                    self.markers.append((x, y, j))
                    self.dot(x, y, 4, INK, 1)
                    self.dot(x, y, 2.5, TEXT, 2)
        elif v.labels:
            used = []
            priority = [
                v.city,
                14,
                7,
                3,
                15,
                19,
                12,
                24,
                20,
                5,
                16,
                13,
                9,
                11,
                23,
                22,
                21,
                2,
                1,
                0,
                4,
                17,
                18,
                8,
                10,
                6,
            ]
            for j in dict.fromkeys(priority):
                if len(used) >= max(7, int(h / 78)) and v.zoom < 1.5:
                    break
                if not v.surface.visible[j]:
                    continue
                x, y, _ = v.points[j]
                if not (64 < x < w - 12 and 110 < y < h - 75):
                    continue
                value = (f"{v.values[j]:.0f}°", f"{v.delta[j]:+.1f}°", f"{v.elev[j]:.0f} m")[v.layer]
                msg = f"{CITIES[j]}   {value}"
                length = round(len(msg) * 6.65) + 14
                left = v.scope == "city" or j in (14, 12, 19, 13, 23, 1, 3, 10, 6, 22)
                u = x - length - 13 if left else x + 13
                if not 62 < u < w - length - 7:
                    u = x + 13 if left else x - length - 13
                if not 62 < u < w - length - 7 or any(
                    abs(y - b) < 30 and a < u + length + 18 and u < a + l + 18 for a, b, l in used
                ):
                    continue
                if u < 300 and y < 190 or y > h - 144 or (u < 106 and h - 480 < y < h - 310):
                    continue
                used.append((u, y, length))
                active = j == selected and not v.national
                fill = RED if active else (255, 254, 250, 244)
                self.line(x, y, u + length / 2, y, RED if active else TEXT, 2, 1)
                self.dot(x, y, 5, WHITE, 2)
                self.dot(x, y, 3, RED if active else TEXT, 3)
                self.box(u, y - 12, length, 24, fill, 6, 2)
                self.text(u + length / 2, y + 1, msg, 9, INK if active else TEXT, "center", True)
                self.action(u, y - 12, length, 24, ("city", j))
                self.action(x - 7, y - 7, 14, 14, ("city", j))
        if v.scope == "city" and v.city == 20 and v.layer != 2 and v.labels:
            n = int(np.sqrt(len(v.surface.xyz)))
            k = int(n * 0.51) * n + int(n * 0.69)
            u, b = v.origin + v.surface.xyz[k] @ v.matrix[:, :2]
            if v.surface.cover[k] == 80 and 90 < u < w - 90 and 130 < b < h - 140:
                self.text(u, b, "Lago Titicaca", 12, (52, 78, 107), "center", serif=True)
        x, y = v.selection_xy()
        if not v.national and 12 < x < w - 12 and 100 < y < h - 74:
            self.shape(shapes.Arc, x, y, 9, thickness=2, c=INK, z=6)
            self.shape(shapes.Arc, x, y, 8, thickness=1.6, c=RED, z=7)
            self.dot(x, y, 3, INK, 8)
            self.dot(x, y, 2, TEXT, 9)
        # Rosa orientada con la cámara.
        x, y = w - 46, h - 177
        self.dot(x, y, 24, (*INK, 222))
        unit = np.array([-np.sin(v.angle), np.cos(v.angle) * np.cos(v.pitch)])
        unit /= np.linalg.norm(unit)
        tip = unit * 17
        side = np.array([unit[1], -unit[0]]) * 5
        for sign, color in ((1, RED), (-1, DULL)):
            self.shape(
                shapes.Triangle,
                x + tip[0] * sign,
                y + tip[1] * sign,
                x + side[0],
                y + side[1],
                x - side[0],
                y - side[1],
                c=color,
                z=4,
            )
        self.text(x + unit[0] * 33, y + unit[1] * 33, "N", 9, TEXT, "center", True)
        self.action(x - 25, y - 25, 50, 50, "reset")
        self.text(w - 24, 116, f"{v.zoom:.1f}×", 10, TEXT, "right", True)


class Dashboard(Canvas):
    def __init__(self, v):
        super().__init__()
        w, h = v.width, v.height
        m = v.map_width
        self.box(0, h - 70, w, 70, INK)
        self.line(0, h - 70, w, h - 70)
        for x in (24, 45):
            self.box(x, h - 46, 10, 22, RED, z=3)
        self.text(70, h - 34, "Perú", 21, RED, bold=True, serif=True)
        self.text(142, h - 35, "Atlas térmico", 14, TEXT, serif=True)
        x = max(271, (w - 423) / 2)
        for page, name, width in [
            ("live", "Tiempo actual", 135),
            ("history", "Historia", 109),
            ("model", "Transformer", 128),
        ]:
            active = v.page == page
            self.text(x + width / 2, h - 34, name, 12, RED if active else DULL, "center", active)
            if active:
                self.box(x + 12, h - 69, width - 24, 3, RED, z=3)
            self.action(x, h - 69, width, 69, ("page", page))
            x += width
        if v.historical:
            self.text(w - 65, h - 35, "NASA POWER    /    MERRA-2", 10, DULL, "right")
        else:
            self.dot(w - 247, h - 35, 4, RED if v.busy else GOLD)
            self.text(w - 236, h - 34, v.status, 10, DULL)
            self.text(w - 99, h - 34, "Actualizar", 10, RED, "center", True)
            self.action(w - 148, h - 58, 95, 46, "refresh")
        self.button(w - 46, h - 51, 32, 32, "?", "help", True, 12)
        self.map_tools(v)
        self.legend(v)
        self.timeline(v)
        if not v.compact:
            self.box(m, 0, w - m, h - 70, PANEL)
            self.line(m, 0, m, h - 70)
            dx = (w - m - 30) / 3
            for j, (scope, title) in enumerate(
                [("country", "Perú"), ("region", "Región"), ("city", "Ciudad")]
            ):
                x = m + 15 + dx * j
                active = v.scope == scope
                self.box(x, h - 120, dx - 3, 32, RED if active else RAISED, 3, 2)
                self.text(x + dx * 0.5, h - 103, title, 10, WHITE if active else TEXT, "center", True)
                self.action(x, h - 120, dx - 3, 32, ("scope", scope))
            if v.ranking:
                self.ranking(v)
            elif v.page == "model":
                self.model(v)
            else:
                self.detail(v)
        else:
            data = v.selection()
            self.box(m - 290, 107, 210, 65, INK, 4)
            self.text(m - 275, 151, data[0], 12, RED, bold=True)
            self.text(m - 275, 124, f"{v.reading(data):.1f} °C", 14, TEXT, bold=True)
        if v.help == "method":
            self.method(v)
        elif v.help:
            self.guide(v)

    def map_tools(self, v):
        h, m = v.height, v.map_width
        self.box(17, h - 124, 310, 37, INK, 5)
        for j, title in enumerate(
            ("Temperatura", "Anomalía" if v.historical else "Cambio 1 h", "Altitud")
        ):
            self.button(20 + 102 * j, h - 121, 100, 31, title, ("layer", j), v.layer == j, 10)
        title = ("Sin efecto", "Llamas", "Humo")[v.effect] if v.layer == 0 else "Ver calor"
        self.button(338, h - 124, 103, 37, title, "effect", False, 10)
        self.button(
            451,
            h - 124,
            108,
            37,
            "Capitales" if not v.ranking else "Volver",
            "rank" if not v.ranking else "detail",
            v.ranking,
        )
        self.button(m - 61, h - 124, 44, 37, "‹" if v.compact else "›", "panel", False, 17)
        for j, (cmd, msg) in enumerate(
            [("plus", "+"), ("minus", "−"), ("reset", "R"), ("flat", "3D" if v.pitch < 0.02 else "2D")]
        ):
            self.button(18, h - 182 - j * 41, 37, 37, msg, cmd, False, 16 if j < 2 else 10)
        if v.scope == "country":
            self.button(18, h - 359, 80, 31, "Puntos", "sites", v.show_sites, 9)
            self.button(18, h - 394, 80, 31, "Límites", "borders", v.boundaries, 9)
            self.button(18, h - 429, 80, 31, "Curvas", "contours", v.contours, 9)
            self.button(
                18,
                h - 464,
                80,
                31,
                "Comparar" if v.reference is None else "Quitar ref.",
                "compare",
                v.reference is not None,
                9,
            )
        else:
            self.button(18, h - 354, 84, 33, "‹  Perú", ("scope", "country"), False, 10)
            self.button(
                18,
                h - 392,
                84,
                33,
                "Región" if v.scope == "city" else "Ciudad",
                ("scope", "region" if v.scope == "city" else "city"),
                False,
                10,
            )

    def legend(self, v):
        self.box(18, 108, 263, 75, (*INK, 247), 4)
        title = (
            "Temperatura a 2 m   ·   °C",
            "Frente a 1991–2020   ·   °C" if v.historical else "Cambio en 1 h   ·   °C",
            "Altitud   ·   km",
        )[v.layer]
        self.text(33, 165, title, 10, TEXT, bold=True)
        palette = PALETTES[v.layer]
        for i in range(60):
            a, b = palette[i // 10 : i // 10 + 2]
            color = tuple(round(u + (t - u) * (i % 10) / 10) for u, t in zip(a, b))
            self.box(34 + 3.85 * i, 141, 3.95, 8, color, z=2)
        for j, tick in enumerate(TICKS[v.layer]):
            self.text(34 + j * 38.5, 126, str(tick // 1000 if v.layer == 2 else tick), 9, DULL, "center")

    def timeline(self, v):
        m = v.map_width
        self.box(0, 0, m, 90, INK)
        self.box(0, 89, m, 1, EDGE)
        if v.page == "model":
            width = (m - 32) / 3
            for j, (title, sub) in enumerate(
                [
                    ("01   Entrada", "12 horas por punto"),
                    ("02   Atención", "1 cabeza · 8 rasgos"),
                    ("03   Pronóstico", "Cambio para la hora siguiente"),
                ]
            ):
                self.text(22 + width * j, 57, title, 12, RED, bold=True)
                self.text(22 + width * j, 30, sub, 9 if m < 810 else 11, DULL)
            self.action(0, 0, m, 90, "method")
            return
        self.dot(42, 45, 21, RED)
        if v.playing:
            for x in (35, 45):
                self.box(x, 37, 5, 16, WHITE, z=4)
        else:
            self.shape(shapes.Triangle, 37, 36, 37, 54, 51, 45, c=WHITE, z=4)
        self.action(18, 21, 48, 48, "play")
        if v.historical:
            c = v.climate
            self.text(81, 59, c.years[v.index], 18, TEXT, bold=True, serif=True)
            self.text(81, 31, c.caption, 10, DULL)
            title = "NASA POWER   /   " + c.periods[v.index]
        else:
            t = v.date + timedelta(hours=v.index - 24)
            self.text(81, 57, t.strftime("%H:%M") + "  PET", 13, TEXT, bold=True)
            self.text(81, 31, stamp(t), 10, DULL)
            title = "ÚLTIMAS 24 HORAS" if v.index != 25 else "PRONÓSTICO   /   TRANSFORMER"
        x, step = v.track()
        self.text(x, 68, title, 9, DULL, bold=True)
        self.line(x, 44, x + v.last * step, 44, EDGE, 3)
        self.line(x, 44, x + min(v.last, v.index) * step, 44, RED, 3)
        for j in range(v.last + 1):
            u = x + j * step
            self.dot(u, 44, 2, RED if j <= v.index else DULL)
            if v.historical:
                if j in (0, v.last) or (c.years[j] % 10 == 0 and j > 5 and v.last - j > 5):
                    self.text(u, 21, c.years[j], 9, DULL, "center")
            elif j % 6 == 0:
                self.text(u, 21, ("0 h" if j == 24 else f"{j - 24} h"), 9, DULL, "center")
        if v.index <= v.last:
            u = x + v.index * step
            self.dot(u, 44, 8, WHITE, 4)
            self.dot(u, 44, 6, RED, 5)
        title = "Último" if v.historical else ("+1 h" if v.forecast is not None else "...")
        self.box(m - 80, 26, 64, 38, RAISED, 4)
        self.text(m - 48, 45, title, 10, RED, "center", True)
        self.action(m - 80, 26, 64, 38, "next")

    def title(self, v, x, y, w, name):
        self.text(x, y, name, 19 if len(name) < 14 else 15, TEXT, bold=True, serif=True)
        for j, cmd in enumerate(("prevCity", "nextCity")):
            a = x + w - 65 + j * 35
            self.box(a, y - 15, 30, 30, RAISED, 3, 2)
            self.text(a + 15, y + 1, "‹›"[j], 15, RED, "center", True)
            self.action(a, y - 15, 30, 30, cmd)

    def chart(self, x, y, w, h, series, labels, position=None, other=None, normal=None):
        lower, upper = series.min(), series.max()
        if other is not None:
            lower, upper = min(lower, other.min()), max(upper, other.max())
        dx = w / (len(series) - 1)

        def levels(s):
            return y + 4 + (h - 8) * (s - lower) / max(0.01, upper - lower)

        for i in range(3):
            self.line(x, y + h * i / 2, x + w, y + h * i / 2)
        if normal is not None:
            self.line(x, levels(normal), x + w, levels(normal), DULL, 1.3, 3)
        for row, c in ((series, RED), (other, BLUE)):
            if row is None:
                continue
            z = levels(row)
            for j in range(len(row) - 1):
                a, b = x + dx * j, x + dx * (j + 1)
                if c == RED and other is None:
                    for triangle in [(a, y, a, z[j], b, z[j + 1]), (a, y, b, y, b, z[j + 1])]:
                        self.shape(shapes.Triangle, *triangle, c=(229, 176, 139, 94), z=3)
                self.line(a, z[j], b, z[j + 1], c, 2.1, 4)
            if position is not None and position < len(row):
                u = x + position * dx
                self.line(u, y, u, y + h, DULL, 1, 4)
                self.dot(u, z[position], 4, c, 5)
        for j, label in labels:
            self.text(x + j * dx, y - 15, label, 9, DULL, "center")

    def detail(self, v):
        x, w, h = v.map_width + 22, v.width - v.map_width - 44, v.height
        y = h - 153
        data = v.selection()
        msg, source, lat, lon, alt, series, pred = data
        self.title(v, x, y, w, msg)
        self.text(x, y - 28, source, 10, DULL)
        temp = v.reading(data)
        if v.historical:
            c = v.climate
            normal = series[c.baseline].mean()
            change = temp - normal
            sub = "vs. 1991–2020"
        else:
            normal = None
            change = temp - series[v.index]
            sub = "en una hora"
        self.text(
            x - 1, y - 72, f"{temp:.1f} °C", 28 if abs(temp) < 100 else 25, TEXT, bold=True, serif=True
        )
        self.text(x + w, y - 64, f"{change:+.2f} °C", 13, RED if change > 0 else BLUE, "right", True)
        self.text(x + w, y - 86, sub, 9, DULL, "right")
        if alt is not None:
            self.text(x, y - 111, f"{abs(lat):.3f}° S    {abs(lon):.3f}° O", 10, DULL)
            self.text(x + w, y - 111, f"{alt:,.0f} m".replace(",", " "), 10, TEXT, "right", True)
        else:
            self.text(x, y - 111, "Promedio ponderado por superficie", 10, DULL)
        top = y - 149
        self.line(x, top + 14, x + w, top + 14)
        title = "Evolución histórica" if v.historical else "Últimas 24 horas"
        self.text(x, top - 6, title, 12, TEXT, bold=True)
        ref = v.selection(v.reference) if v.reference else None
        if ref:
            self.text(x + w, top - 6, f"{distance_km((lat, lon), ref[2:4]):.1f} km", 10, DULL, "right")
        elif v.historical:
            self.text(x + w, top - 6, f"{c.years[0]} – {c.years[-1]}", 10, DULL, "right")
        else:
            self.text(x + w, top - 6, "°C", 10, DULL, "right")
        height = np.clip((h - 615) * 0.55, 48, 165)
        bottom = top - 32 - height
        if v.historical:
            labels = [(j, c.years[j]) for j in (0, v.last // 3, 2 * v.last // 3, v.last)]
            other = ref[-2] if ref else None
        else:
            series = series[1:]
            labels = [(j, (v.date + timedelta(hours=j - 24)).strftime("%Hh")) for j in range(0, 25, 6)]
            other = ref[-2][1:] if ref else None
        self.chart(x, bottom, w, height, series, labels, v.index, other, normal)
        self.action(x - 4, bottom - 4, w + 8, height + 8, "chart")
        if ref:
            reading = v.reading(ref)
            self.text(x, bottom - 42, f"{ref[0]}   {reading:.1f}°", 10, BLUE, bold=True)
            self.text(x + w, bottom - 42, f"Δ  {temp - reading:+.1f}°", 11, RED, "right", True)
        else:
            self.text(x, bottom - 42, f"Mín.  {series.min():.1f}°", 11, BLUE, bold=True)
            self.text(x + w, bottom - 42, f"Máx.  {series.max():.1f}°", 11, RED, "right", True)
        y = bottom - 61
        self.box(x - 3, y - 93, w + 6, 93, RAISED, 4)
        if v.historical:
            self.text(x + 10, y - 18, "PERIODO DE COMPARACIÓN", 9, DULL, bold=True)
            self.text(x + 10, y - 45, c.caption, 13, TEXT, bold=True)
            for j in (0, 1):
                self.button(x + w - 78 + j * 36, y - 58, 30, 29, "‹›"[j], ("month", 2 * j - 1), size=14)
            self.text(x + 10, y - 75, f"Media 1991–2020     {normal:.2f} °C", 10, DULL)
        else:
            self.text(x + 10, y - 19, "TRANSFORMER    /    +1 H", 9, RED, bold=True)
            if pred is not None:
                self.text(x + 10, y - 49, f"{pred:.1f} °C", 17, TEXT, bold=True, serif=True)
                self.text(
                    x + w - 10,
                    y - 49,
                    (v.date + timedelta(hours=1)).strftime("%H:%M PET"),
                    10,
                    TEXT,
                    "right",
                )
                self.text(
                    x + 10,
                    y - 75,
                    f"MAE 12 h   {v.mae:.2f}°     /     Persistencia   {v.base:.2f}°",
                    9,
                    DULL,
                )
            else:
                self.text(x + 10, y - 54, "Calculando…" if v.busy else "Sin predicción")
            self.action(x - 4, y - 91, w + 8, 91, ("page", "model"))
        y -= 118
        if v.scope == "city":
            self.text(x, y, "Entorno urbano", 12, TEXT, bold=True)
            self.text(x, y - 25, f"Recorte de {v.surface.km} km por lado · ESA WorldCover 2021", 9, DULL)
            self.text(x, y - 47, "Un valor térmico para la zona edificada.", 10, DULL)
        else:
            field = v.field if v.national else v.field[v.terrain.region == v.city]
            self.text(x, y, "Perú" if v.national else REGIONS[v.city], 12, TEXT, bold=True)
            self.text(x, y - 26, "Rango estimado", 10, DULL)
            self.text(
                x + w, y - 26, f"{field.min():.1f}°  a  {field.max():.1f}°", 11, TEXT, "right", True
            )
            if not v.national and y > 103:
                self.text(x, y - 53, "Capital", 10, DULL)
                self.text(
                    x + w,
                    y - 53,
                    f"{CITIES[v.city]}   {v.values[v.city]:.1f} °C",
                    10,
                    RED,
                    "right",
                    True,
                )
                self.action(x, y - 65, w, 24, ("scope", "city"))
        if y > 152 and v.historical:
            slope = np.polyfit(c.years, series, 1)[0] * 10
            self.text(x, y - 90, "Tendencia lineal", 10, DULL)
            self.text(
                x + w, y - 90, f"{slope:+.2f} °C / década", 11, RED if slope > 0 else BLUE, "right", True
            )
        elif y > 152:
            self.box(x, y - 113, w, 34, RAISED, 4, 2)
            self.text(x + w / 2, y - 96, "Ver las 25 capitales", 10, RED, "center", True)
            self.action(x, y - 113, w, 34, "rank")
        if y > 91:
            note = "NASA POWER  ·  MERRA-2" if v.historical else "Open-Meteo"
            self.text(x, 20, note + "   /   AWS Terrain Tiles", 9, DULL)

    def model(self, v):
        x, w, h = v.map_width + 22, v.width - v.map_width - 44, v.height
        j = v.city
        self.title(v, x, h - 152, w, CITIES[j])
        self.text(x, h - 181, "Transformer   /   capital", 10, DULL)
        self.text(x + w, h - 181, "Ver método", 10, RED, "right", True)
        self.action(x + w - 99, h - 197, 99, 32, "method")
        if v.report is None:
            self.text(x, h - 239, "Entrenando en CPU…" if v.busy else "Modelo no disponible", 13, RED)
            return
        report = v.report
        self.text(x, h - 224, f"{v.forecast[j]:.1f} °C", 25, TEXT, bold=True, serif=True)
        self.text(
            x + w,
            h - 223,
            (v.date + timedelta(hours=1)).strftime("%d/%m  %H:%M PET"),
            10,
            RED,
            "right",
            True,
        )
        self.text(x, h - 261, "Validación de las últimas 12 horas", 11, TEXT, bold=True)
        self.text(x, h - 287, "Modelo", 10, RED, bold=True)
        self.text(x + 90, h - 287, "Open-Meteo", 10, BLUE, bold=True)
        height = min(128, max(59, (h - 560) * 0.5))
        y = h - 310 - height
        actual = v.hist[j, -12:]
        predicted = report["predictions"][j]
        labels = [(k, (v.date + timedelta(hours=k - 11)).strftime("%Hh")) for k in [0, 4, 8, 11]]
        self.chart(x, y, w, height, predicted, labels, other=actual)
        self.text(x, y - 42, "Error medio en la capital", 10, DULL)
        self.text(x + w, y - 42, f"{np.abs(predicted - actual).mean():.2f} °C", 11, TEXT, "right", True)
        self.text(x, y - 76, "Atención por hora de entrada", 11, TEXT, bold=True)
        att = report["attention"][j]
        peak = int(att.argmax())
        for i, value in enumerate(att):
            self.box(
                x + w * i / 12,
                y - 142,
                w / 12 - 3,
                47 * value / att.max(),
                RED if i == peak else (195, 166, 145),
                1,
                2,
            )
        self.text(x, y - 159, "−11 h", 9, DULL)
        self.text(x + w, y - 159, "0 h", 9, DULL, "right")
        self.text(x, y - 180, f"Mayor peso  {att[peak]:.1%}   ·   hace {11 - peak} h", 10, RED)
        self.line(x, y - 198, x + w, y - 198)
        self.text(x, y - 219, "MAE global   /   181 puntos", 10, TEXT, bold=True)
        self.text(x, y - 245, f"Red  {v.mae:.2f} °C      Persistencia  {v.base:.2f} °C", 10, DULL)
        self.text(
            x, y - 272, f"{report['samples']} ventanas   ·   {report['parameters']} parámetros", 10, DULL
        )
        if y > 330:
            self.text(x, y - 300, "300 pasos de Adam   ·   Entrenamiento local", 9, DULL)
            self.text(x, y - 322, "Los pesos indican atención, no causalidad.", 9, DULL)

    def ranking(self, v):
        x, w, h = v.map_width + 22, v.width - v.map_width - 44, v.height
        for j, (label, cmd, selected) in enumerate(
            [("Más calor", "hot", not v.cold), ("Más frío", "cold", v.cold), ("CSV", "export", False)]
        ):
            self.box(x + j * 100, h - 169, 91, 31, RAISED, 3)
            self.button(x + j * 100, h - 169, 91, 31, label, cmd, selected, 9)
        self.text(x, h - 192, "CAPITAL", 9, DULL, bold=True)
        self.text(x + w - 81, h - 192, "°C", 9, DULL, "right", True)
        self.text(x + w, h - 192, "vs. 91–20" if v.historical else "Δ 1 h", 9, DULL, "right", True)
        step = (h - 225) / 25
        for n, i in enumerate(np.argsort(v.values[:25] * (1 if v.cold else -1))):
            y = h - 211 - (n + 0.5) * step
            if i == v.city:
                self.box(x - 7, y - step / 2, w + 14, step, RAISED, 3, 2)
            self.text(x, y, CITIES[i], 10, RED if i == v.city else TEXT)
            self.text(x + w - 81, y, f"{v.values[i]:.1f}°", 10, TEXT, "right", True)
            d = v.delta[i]
            self.text(x + w, y, f"{d:+.1f}°", 10, RED if d > 0 else BLUE, "right")
            self.action(x - 7, y - step / 2, w + 14, step, ("city", int(i)))

    def guide(self, v):
        self.box(0, 0, v.width, v.height, (58, 44, 36, 105), z=6)
        x, y = v.width / 2 - 305, v.height / 2 + 300
        self.box(x, y - 600, 610, 600, PANEL, 6, 7)
        self.text(x + 27, y - 36, "Explorar el atlas", 19, RED, bold=True, z=8, serif=True)
        self.text(x + 580, y - 36, "Cerrar   ×", 11, TEXT, "right", z=8)
        rows = [
            ("Clic en nombre / terreno", "Abrir ciudad / región. Retroceso vuelve a Perú."),
            ("Arrastrar / botón derecho", "Girar e inclinar / desplazar"),
            ("Rueda / R", "Zoom / restablecer cámara"),
            ("1    2    3", "Temperatura, cambio o anomalía, altitud"),
            ("V   /   P   /   L   /   C", "Efecto térmico, puntos, etiquetas y curvas"),
            ("Espacio / flechas", "Reproducir / avanzar por horas o años"),
            ("Tab   /   F11", "Ocultar panel / pantalla completa"),
            ("B   /   F   /   A", "Comparar, resaltar y actualizar"),
            ("S   /   E", "Guardar captura PNG / exportar CSV"),
        ]
        for j, (a, b) in enumerate(rows):
            self.text(x + 27, y - 86 - 34 * j, a, 10, DULL, z=8)
            self.text(x + 240, y - 86 - 34 * j, b, 10, TEXT, z=8)
        for j, msg in enumerate(
            [
                "Las llamas y el humo representan calor, no incendios ni contaminación.",
                "Tiempo actual usa 181 puntos de Open-Meteo e interpolación por altitud.",
                "Historia usa NASA POWER. Elige 12 meses o el mismo mes de cada año.",
                "La red estima +1 h con 12 horas de entrada. La validación es de un paso.",
                "El relieve tiene exageración vertical. La ciudad incluye su entorno inmediato.",
                "Cartografía    ESA WorldCover 2021 / AWS Terrain Tiles / peru-geojson",
            ]
        ):
            self.text(x + 27, y - 403 - j * 31, msg, 10, RED if not j else DULL, z=8)

    def method(self, v):
        self.box(0, 0, v.width, v.height, (58, 44, 36, 105), z=6)
        x, y = v.width / 2 - 334, v.height / 2 + 300
        self.box(x, y - 600, 668, 600, PANEL, 6, 7)
        self.text(x + 28, y - 38, "Cómo se estima la próxima hora", 19, RED, bold=True, z=8, serif=True)
        self.text(x + 636, y - 37, "Cerrar   ×", 11, TEXT, "right", z=8)
        blocks = [
            (
                "01   Preparación de los datos",
                "Cada ejemplo corresponde a un punto y a sus 12 horas anteriores.",
                "La red recibe temperatura, diferencia con la última lectura, cambio horario,",
                "hora en seno y coseno, posición temporal, altitud y una constante.",
            ),
            (
                "02   Atención temporal",
                "La última hora consulta a las 12 entradas mediante una cabeza de atención.",
                "La red combina los valores según sus pesos y aplica un bloque residual.",
                "Las barras muestran esos pesos en la capital elegida para el pronóstico actual.",
            ),
            (
                "03   Ajuste y pronóstico",
                "Se entrenan 272 parámetros por 300 pasos de Adam en CPU, con lotes de 128.",
                "La red minimiza el error cuadrático al estimar el cambio en una hora.",
                "Se suma ese cambio a la última temperatura de cada uno de los 181 puntos.",
            ),
            (
                "04   Evaluación",
                "Las 12 últimas horas se reservan para validar predicciones de un paso.",
                "El MAE es el promedio de los errores absolutos frente a Open-Meteo.",
                "La persistencia repite el dato anterior. Historia usa NASA POWER por separado.",
            ),
        ]
        for i, (title, *rows) in enumerate(blocks):
            top = y - 98 - i * 125
            self.text(x + 28, top, title, 12, RED, bold=True, z=8)
            for k, line in enumerate(rows):
                self.text(x + 28, top - 28 - 23 * k, line, 10, TEXT, z=8)
