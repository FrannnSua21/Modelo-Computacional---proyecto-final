"""Transformer temporal de una cabeza. Sólo se necesita la salida del último token."""

import numpy as np


def tokens(series, end, hour, elevation):
    # end es la última hora disponible, inclusive.
    history = series[:, end - 11 : end + 1]
    phase = (hour + np.arange(-11, 1)) * np.pi / 12
    features = np.stack(
        np.broadcast_arrays(
            (history - 18) / 12,
            history - history[:, -1:],
            np.sin(phase),
            np.cos(phase),
            np.arange(-11, 1) / 11,
            np.asarray(elevation)[:, None] / 4000,
            np.diff(history, prepend=history[:, :1]),
            1.0,
        ),
        axis=-1,
    )
    return (features / np.sqrt(np.mean(features**2, axis=-1, keepdims=True) + 1e-5)).astype("f")


def forward(x, params, target=None, *, attention=False):
    q, k, v, w, b, out = params
    last = x[:, -1]
    query = last @ q
    keys = x @ k
    values = x @ v
    scores = (keys * query[:, None]).sum(-1) / np.sqrt(8.0)
    a = np.exp(scores - scores.max(1, keepdims=True))
    a /= a.sum(1, keepdims=True)
    if attention:
        return a
    h = last + (a[:, :, None] * values).sum(1)
    hidden = np.tanh(h @ w + b)
    result = (h + hidden) @ out
    if target is None:
        return result
    # Retropropagación de la pérdida cuadrática por atención y bloque denso residual.
    dy = (result - target) * 2 / len(x)
    dh = dy[:, None] * out
    dz = dh * (1 - hidden**2)
    dv = dh + dz @ w.T
    da = (values * dv[:, None]).sum(-1)
    ds = a * (da - (da * a).sum(1, keepdims=True)) / np.sqrt(8.0)
    weighted = lambda att: (x * att[:, :, None]).sum(1)
    context = weighted(ds)
    return [
        last.T @ (context @ k),
        context.T @ query,
        weighted(a).T @ dv,
        h.T @ dz,
        dz.sum(0),
        (h + hidden).T @ dy,
    ]


def predict(t, hour, elevation, *, diagnostics=False):
    """Entrena con objetivos anteriores a la validación. Devuelve +1 h y MAE."""
    rng = np.random.default_rng(20)
    params = [rng.normal(0, 0.22, (8, 8)).astype("f") for _ in range(4)]
    params.extend([np.zeros(8, "f"), rng.normal(0, 0.08, 8).astype("f")])
    moments = [np.zeros_like(p) for p in params]
    variance = [np.zeros_like(p) for p in params]
    x = np.stack([tokens(t, i, hour + i - len(t.T) + 1, elevation) for i in range(11, t.shape[1])])
    y = np.diff(t[:, 11:], axis=1).T.astype("f")
    train = x[:-13].reshape(-1, 12, 8)
    target = y[:-12].reshape(-1)
    for step in range(1, 301):
        idx = rng.integers(len(train), size=128)
        grads = forward(train[idx], params, target[idx])
        for p, m, s, g in zip(params, moments, variance, grads):
            m[:] = 0.9 * m + 0.1 * g
            s[:] = 0.999 * s + 0.001 * g * g
            p -= 0.009 * (m / (1 - 0.9**step)) / (np.sqrt(s / (1 - 0.999**step)) + 1e-7)
    delta = forward(x[-13:].reshape(-1, 12, 8), params).reshape(13, -1)
    result = (t[:, -1] + delta[-1], np.abs(delta[:-1] - y[-12:]).mean(), np.abs(y[-12:]).mean())
    if diagnostics:
        report = {
            "attention": forward(x[-1], params, attention=True),
            "predictions": t[:, -13:-1] + delta[:-1].T,
            "samples": len(train),
            "parameters": sum(p.size for p in params),
        }
        return (*result, report)
    return result
