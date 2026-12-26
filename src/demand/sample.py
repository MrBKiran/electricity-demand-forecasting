"""Invented load curves for tests."""
import numpy as np
import pandas as pd


def make(start="2012-01-01", end="2015-01-01", clients=12, seed=0):
    """Hourly kW with a daily and weekly shape."""
    idx = pd.date_range(start, end, freq="h", inclusive="left", name="hour")
    rng = np.random.default_rng(seed)
    shape = 60 + 25 * np.sin((idx.hour - 8) / 24 * 2 * np.pi) - 12 * (idx.day_of_week >= 5)
    return pd.DataFrame({f"MT_{i:03d}": (i + 1) * shape + rng.normal(0, 3, len(idx)) for i in range(clients)}, index=idx)
