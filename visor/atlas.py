"""Selección espacial y temporal compartida entre vistas."""

import numpy as np

from .climate import Climate, aggregate
from .surface import Surface
from .terrain import CITIES, REGIONS


class AtlasData:
    def setup_data(self):
        self.page = "live"
        self.scope = "country"
        self.effect = 1
        self.national = False
        self.climate = None
        self.report = None
        self.surface = Surface(self.terrain, self.scope, self.city)
        self.renderer.attach(self.surface)

    def prepare(self):
        t = self.terrain
        if self.climate is None or not np.array_equal(self.previous_elev, self.elev):
            self.climate = Climate(t, self.elev)
            self.previous_elev = np.array(self.elev)
        self.area_weights, self.area_offset = aggregate(t, t.near, t.weights, np.asarray(self.elev))
        self.area_history = self.area_weights @ self.hist[:, -26:] + self.area_offset[:, None]

    @property
    def historical(self):
        return self.page == "history"

    @property
    def last(self):
        return len(self.climate.years) - 1 if self.historical else 24

    def open_page(self, page):
        self.page = page
        self.ranking = self.playing = False
        self.reference = None
        self.layer = 0
        self.national = self.historical and self.scope == "country"
        self.set_frame(self.last + int(page == "model"))

    def open_scope(self, scope):
        self.scope = scope
        self.national = self.historical and scope == "country"
        self.site = self.city
        self.hit = self.reference = None
        self.ranking = self.focus = self.show_sites = False
        if self.surface.scope != scope or (scope != "country" and self.surface.city != self.city):
            self.surface = Surface(self.terrain, scope, self.city)
            self.renderer.attach(self.surface)
        self.reset_view()
        self.update_layer()

    def select_site(self, j, drill=False):
        self.site = int(j)
        self.hit = None
        self.city = int(j if j < 25 else self.terrain.region[self.terrain.site_ids[j]])
        self.ranking = self.national = False
        if self.reference is None and j < 25 and (drill or self.scope != "country"):
            self.open_scope("city" if drill else self.scope)
        elif self.zoom > 1.4:
            self.center_selection()
        self.dirty = True

    def selection(self, location=None):
        t = self.terrain
        c = self.climate
        hit, site = (self.hit, self.site) if location is None else location
        pred = None
        if location is None and (self.scope == "region" or self.national):
            i = 25 if self.national else self.city
            label = "Perú" if i == 25 else REGIONS[i]
            area = "nacional" if i == 25 else "regional"
            values = c.areas[:, i] if self.historical else self.area_history[i]
            if not self.historical and self.forecast is not None:
                pred = self.area_weights[i] @ self.forecast + self.area_offset[i]
            return label, "Media " + area + " estimada", None, None, None, values, pred
        if hit is None:
            name = CITIES[site] if site < 25 else f"Punto {site + 1:03}"
            lat, lon = t.sites[site]
            elev = self.elev[site]
            series = c.sites[:, site] if self.historical else self.hist[site, -26:]
            if not self.historical and self.forecast is not None:
                pred = self.forecast[site]
            source = "NASA POWER · estimación" if self.historical else "Open-Meteo"
        else:
            name = REGIONS[t.region[hit]]
            lat, lon = t.coords[hit]
            elev = t.height[hit]
            series = c.series(hit) if self.historical else t.series(hit, self.hist[:, -26:], self.elev)
            if not self.historical and self.forecast is not None:
                pred = t.series(hit, self.forecast, self.elev)
            source = "Estimación local"
        if not self.historical and self.index == 25:
            source = "Transformer +1 h" if hit is None else "Estimación local  /  Transformer +1 h"
        return name, source, lat, lon, elev, series, pred

    def reading(self, selection):
        series, pred = selection[-2:]
        if self.historical:
            return series[self.index]
        return pred if self.index == 25 else series[self.index + 1]

    def set_frame(self, i):
        if self.historical:
            c = self.climate
            self.index = int(np.clip(i, 0, self.last))
            self.values = c.sites[self.index]
            self.delta = self.values - c.site_normal
            self.field = c.field(self.index)
            self.change_field = c.field(self.index, anomaly=True)
        else:
            self.index = int(np.clip(i, 0, 24 + (self.forecast is not None)))
            self.values = self.forecast if self.index == 25 else self.hist[:, self.index - 25]
            self.delta = self.values - self.hist[:, self.index - 26]
            self.field = self.terrain.field(self.values, self.elev)
            self.change_field = (self.delta[self.terrain.near] * self.terrain.weights).sum(1)
        self.update_layer()
        self.dirty = True

    def update_layer(self):
        self.renderer.update(self)

    def animate(self, dt):
        if self.playing and not self.help:
            self.set_frame(0 if self.index >= self.last else self.index + 1)

    def month_step(self, step):
        year = self.climate.years[self.index]
        self.climate.choose((self.climate.month + step) % 14)
        self.set_frame(np.abs(self.climate.years - year).argmin())
