"""A small residual network over the same descriptors, trained with JAX, served with NumPy.

Trees and smooth networks make different mistakes, so their average is usually better than
either. Training needs JAX; :func:`predict` needs only NumPy, which keeps the hosted worker small.

    python -m anisometric_atlas.network e_form 0
"""

from __future__ import annotations

import numpy as np

WIDTH = 384
BLOCKS = 3


def prepare(x: np.ndarray, state: dict | None = None) -> tuple[np.ndarray, dict]:
    """Median fill with missing flags, then a bounded robust scale. ``state`` comes from fit rows only."""
    if state is None:
        median = np.nanmedian(x, axis=0)
        median = np.where(np.isfinite(median), median, 0.0)
        filled = np.where(np.isnan(x), median, x)
        spread = filled.std(axis=0)
        flags = np.flatnonzero(np.isnan(x).any(axis=0))
        state = {"median": median, "mean": filled.mean(axis=0), "scale": np.where(spread > 1e-8, spread, 1.0), "flags": flags}
    missing = np.isnan(x)
    z = (np.where(missing, state["median"], x) - state["mean"]) / state["scale"]
    return np.column_stack([np.clip(z, -8, 8), missing[:, state["flags"]].astype(float)]).astype(np.float32), state


def forward(p: dict, z, xp=np):
    def silu(v):
        return v / (1 + xp.exp(-xp.clip(v, -30, 30)))

    h = silu(z @ p["in_w"] + p["in_b"])
    for i in range(BLOCKS):
        h = h + silu(silu(h @ p[f"a{i}_w"] + p[f"a{i}_b"]) @ p[f"b{i}_w"] + p[f"b{i}_b"])
    return (h @ p["out_w"] + p["out_b"])[:, 0]


def predict(model: dict, x: np.ndarray) -> np.ndarray:
    z, _ = prepare(x, model)
    return forward(model, z) * float(model["y_scale"]) + float(model["y_mean"])


def train(x: np.ndarray, y: np.ndarray, seed: int, epochs: int = 40, batch: int = 512, rate: float = 1.5e-3, decay: float = 0.02,
          dropout: float = 0.1) -> dict:
    import jax
    import jax.numpy as jnp

    z, state = prepare(x)
    mean, scale = float(np.mean(y)), float(np.std(y))
    t = jnp.asarray((y - mean) / scale, jnp.float32)
    z = jnp.asarray(z)
    rng = np.random.default_rng(seed)

    def weight(a, b, gain=1.0):
        return jnp.asarray(rng.normal(0, gain / np.sqrt(a), (a, b)), jnp.float32)

    p = {"in_w": weight(z.shape[1], WIDTH), "in_b": jnp.zeros(WIDTH), "out_w": weight(WIDTH, 1, 0.1), "out_b": jnp.zeros(1)}
    for i in range(BLOCKS):
        p |= {f"a{i}_w": weight(WIDTH, WIDTH), f"a{i}_b": jnp.zeros(WIDTH), f"b{i}_w": weight(WIDTH, WIDTH, 0.3), f"b{i}_b": jnp.zeros(WIDTH)}
    steps = epochs * (len(y) // batch)

    def loss(p, xb, yb, key):
        keep = jax.random.bernoulli(key, 1 - dropout, xb.shape)
        return jnp.mean(jnp.abs(forward(p, xb * keep / (1 - dropout), jnp) - yb))

    @jax.jit
    def epoch(carry, order, key):
        def step(carry, item):
            p, m, v, average, n = carry
            idx, k = item
            g = jax.grad(loss)(p, z[idx], t[idx], k)
            n = n + 1
            lr = rate * jnp.minimum(1.0, n / 200) * 0.5 * (1 + jnp.cos(jnp.pi * jnp.minimum(n / steps, 1.0)))
            m = jax.tree.map(lambda a, b: 0.9 * a + 0.1 * b, m, g)
            v = jax.tree.map(lambda a, b: 0.999 * a + 0.001 * b * b, v, g)
            p = jax.tree.map(lambda w, a, b: w - lr * ((a / (1 - 0.9 ** n)) / (jnp.sqrt(b / (1 - 0.999 ** n)) + 1e-8) + (decay * w if w.ndim == 2 else 0.0)), p, m, v)
            average = jax.tree.map(lambda a, w: 0.998 * a + 0.002 * w, average, p)
            return (p, m, v, average, n), 0.0
        return jax.lax.scan(step, carry, (order, jax.random.split(key, len(order))))[0]

    zeros = jax.tree.map(jnp.zeros_like, p)
    carry = (p, zeros, zeros, p, jnp.zeros((), jnp.float32))
    key = jax.random.key(seed)
    for _ in range(epochs):
        key, sub = jax.random.split(key)
        order = rng.permutation(len(y))[: (len(y) // batch) * batch].reshape(-1, batch)
        carry = epoch(carry, jnp.asarray(order), sub)
    return state | {k: np.asarray(v) for k, v in carry[3].items()} | {"y_mean": mean, "y_scale": scale}


def main(names: list[str], epochs: int) -> None:
    import json
    import time
    from pathlib import Path

    import pandas as pd

    local = Path(__file__).resolve().parents[2] / "results/atlas/local"
    mp = pd.read_pickle(local / "mp.pkl")
    x = np.load(next(local.glob("features_mp_*.npy")))
    folds = mp.chemical_system.map(json.loads((local / "folds.json").read_text())).to_numpy()
    columns = {"e_form": "e_form", "pbe_gap": "pbe_gap", "log_bulk_modulus": "bulk_modulus", "log_shear_modulus": "shear_modulus"}
    for name in names:
        y = mp[columns[name]].to_numpy(float)
        y = np.log10(y) if name.startswith("log_") else y
        known = np.isfinite(y)
        members = np.full((len(y), 5), np.nan, np.float32)
        small = known.sum() < 10000
        for k in range(5):
            start = time.time()
            fit = known & (folds != k)
            model = train(x[fit], y[fit], 20261230 + k, epochs=epochs * 4 if small else epochs, batch=128 if small else 512, dropout=0.2 if small else 0.1)
            np.savez_compressed(local / f"net_{name}_{k}.npz", **{a: np.asarray(b, np.float32) if np.asarray(b).dtype.kind == "f" else b for a, b in model.items()})
            members[:, k] = predict(model, x)
            test = known & (folds == k)
            print(name, "net fold", k, "MAE", round(float(np.abs(members[test, k] - y[test]).mean()), 4), round(time.time() - start), "s", flush=True)
        np.save(local / f"net_{name}_members.npy", members)


if __name__ == "__main__":
    import sys

    main(sys.argv[2:], int(sys.argv[1]))
