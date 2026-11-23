"""Tau energy-scale shift points of the embedded sample and their sample names.

Shared by the shape producer, the estimations, the sync step and the driver. Pure Python on purpose, so the driver
can use it outside the ROOT environment.
"""


def es_points(down: float, up: float, step: float) -> list[float]:
    """Shifted ES values in %, from `up` down to `down` in `step`s, without the nominal 0.0 (it is the sample EMB)."""
    n = int((up - down) / step + 1e-9)
    return [v for v in (round(up - i * step, 2) for i in range(n + 1)) if v != 0.0]


def es_sample_name(value: float) -> str:
    """-2.0 -> 'embminus2p0', 12.5 -> 'emb12p5', 0.0 -> 'EMB' (nominal)."""
    value = round(value, 2)
    if value == 0.0:
        return "EMB"
    return "emb" + ("minus" if value < 0 else "") + str(abs(value)).replace(".", "p")


def es_value_string(value: float) -> str:
    """Value as used in synced process names: -2.0 -> '-2.0' (EMB_<cat>_-2.0)."""
    return f"{value:.1f}"


if __name__ == "__main__":  # self-check against the numpy formula used so far
    import numpy as np

    for down, up, step in [(-20.0, 20.0, 1.0), (-20.0, 20.0, 0.1), (-8.0, 8.0, 0.2), (0.0, 0.0, 1.0), (-2.5, 2.5, 0.1), (-19.9, 19.9, 0.2)]:
        old = [x for x in np.arange(up, down - step, -step).round(2).tolist() if x != 0.0 and x >= down]
        assert es_points(down, up, step) == old, (down, up, step)
        for v in old:
            old_name = "emb" + str(round(v, 2)).replace("-", "minus").replace(".", "p")
            assert es_sample_name(v) == old_name, (v, old_name)
    assert es_sample_name(0.0) == "EMB"
    print("es_shifts: ok")
