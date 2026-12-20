"""Transformer WebGL. Dos cabezas independientes, una consulta en el último paso.

Los modelos horario y mensual se entrenan por separado. Las fechas de corte
se fijan antes de muestrear ventanas, sin usar objetivos de validación.
"""

from functools import lru_cache

import numpy as np


def features(history, phase, elevation, cycle):
    angle = (phase[:, None] + np.arange(-11, 1)) * (2 * np.pi / cycle)
    x = np.stack(
        np.broadcast_arrays(
            (history - 18) / 12,
            history - history[:, -1:],
            np.sin(angle),
            np.cos(angle),
            np.arange(-11, 1) / 11,
            elevation[:, None] / 4000,
            np.diff(history, prepend=history[:, :1]),
            1.0,
        ),
        axis=-1,
    )
    return (x / np.sqrt(np.mean(x**2, axis=-1, keepdims=True) + 1e-5)).astype("f")


def network(x, params, target=None):
    """Atención escalada de dos cabezas de dimensión 4 y capa densa residual."""
    q, k, v, proj, w, b, out = params
    n = len(x)
    last = x[:, -1]
    query = (last @ q).reshape(n, 1, 2, 4)
    keys = (x @ k).reshape(n, 12, 2, 4)
    values = (x @ v).reshape(n, 12, 2, 4)
    scores = (keys * query).sum(-1) * 0.5
    att = np.exp(scores - scores.max(1, keepdims=True))
    att /= att.sum(1, keepdims=True)
    context = (att[..., None] * values).sum(1).reshape(n, 8)
    h = last + context @ proj
    hidden = np.tanh(h @ w + b)
    result = (h + hidden) @ out
    if target is None:
        return result, att.transpose(0, 2, 1)
    dy = (result - target) * (2 / n)
    dh = dy[:, None] * out
    dz = dh * (1 - hidden**2)
    dh = dh + dz @ w.T
    dc = (dh @ proj.T).reshape(n, 1, 2, 4)
    da = (values * dc).sum(-1)
    ds = (da - (da * att).sum(1, keepdims=True)) * att * 0.5
    dq = (ds[..., None] * keys).sum(1).reshape(n, 8)
    dk = ds[..., None] * query
    dv = att[..., None] * dc
    inputs = x.reshape(-1, 8).T
    return [
        last.T @ dq,
        inputs @ dk.reshape(-1, 8),
        inputs @ dv.reshape(-1, 8),
        context.T @ dh,
        h.T @ dz,
        dz.sum(0),
        (h + hidden).T @ dy,
    ]


class Temporal:
    steps = 360

    def __init__(self, series, elevation, *, monthly=False, hour=0):
        self.series = np.asarray(series)
        self.monthly = monthly
        self.elevation = np.asarray(elevation)
        count, points = self.series.shape
        self.phase = 0 if monthly else hour - count + 1
        # El índice de corte es el primer objetivo que no vio el optimizador.
        self.cutoff = 20 * 12 if monthly else count - 24
        self.samples = (self.cutoff - 12) * points
        self.rng = np.random.default_rng(58 if monthly else 20)
        self.params = [self.rng.normal(0, 0.22, (8, 8)).astype("f") for _ in range(5)]
        self.params += [np.zeros(8, "f"), self.rng.normal(0, 0.08, 8).astype("f")]
        self.train()
        self.infer = lru_cache(maxsize=32)(self._infer)
        # Validación con ventanas consecutivas y la información previa a cada objetivo.
        self.validation = np.stack([self.infer(i)[0] for i in range(count - 13, count - 1)])
        self.actual = self.series[-12:]
        self.baseline = self.series[-24:-12] if monthly else self.series[-13:-1]

    def window(self, end, sites):
        values = self.series[end[:, None] + np.arange(-11, 1), sites[:, None]]
        x = features(values, end + self.phase, self.elevation[sites], 12 if self.monthly else 24)
        # En clima se corrige el mismo mes del año anterior. En tiempo, la última hora.
        return x, values[:, 0 if self.monthly else -1]

    def train(self):
        moments = [np.zeros_like(p) for p in self.params]
        variance = [np.zeros_like(p) for p in self.params]
        for step in range(1, self.steps + 1):
            end = self.rng.integers(11, self.cutoff - 1, 128)
            sites = self.rng.integers(self.series.shape[1], size=128)
            x, base = self.window(end, sites)
            target = (self.series[end + 1, sites] - base).astype("f")
            grads = network(x, self.params, target)
            for p, m, s, g in zip(self.params, moments, variance, grads):
                m[:] = 0.9 * m + 0.1 * g
                s[:] = 0.999 * s + 0.001 * g * g
                p -= 0.007 * (m / (1 - 0.9**step)) / (np.sqrt(s / (1 - 0.999**step)) + 1e-7)

    def _infer(self, end):
        if not 11 <= end < len(self.series):
            raise ValueError("Ventana incompleta")
        sites = np.arange(len(self.elevation))
        x, base = self.window(np.full(len(sites), end), sites)
        change, weights = network(x, self.params)
        return base + change, weights

    def trace(self, end, weights, offset):
        """Mismos pesos espaciales que el mapa, también para los pesos de atención."""
        forecast, heads = self.infer(end)
        inputs = self.series[end - 11 : end + 1] @ weights + offset
        predicted = self.validation @ weights + offset
        observed = self.actual @ weights + offset
        baseline = self.baseline @ weights + offset
        return dict(
            history=inputs,
            heads=np.einsum("n,nhk->hk", weights, heads),
            prediction=float(forecast @ weights + offset),
            observed=float(self.series[end + 1] @ weights + offset)
            if end + 1 < len(self.series)
            else None,
            training=end + 1 < self.cutoff,
            predictions=predicted,
            actual=observed,
            mae=float(np.abs(predicted - observed).mean()),
            base=float(np.abs(baseline - observed).mean()),
            globalMae=float(np.abs(self.validation - self.actual).mean()),
            parameters=sum(p.size for p in self.params),
            samples=self.samples,
            steps=self.steps,
            points=len(self.elevation),
        )
