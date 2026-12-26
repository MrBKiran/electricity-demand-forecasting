"""Read the quarter-hour meter table and turn it into hourly average kW."""
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd


def hourly_from_quarters(q):
    """Average four quarter-hour kW values per hour.

    The file labels each reading with the END of its interval (the first is 00:15 and the last is
    00:00), so 00:15 to 01:00 belong to the hour starting 00:00. An hour without four readings is missing.
    """
    hour = (q.index - pd.Timedelta(minutes=15)).floor("h")
    g = q.groupby(hour)
    out = g.mean().where(g.count() == 4)
    out.index.name = "hour"
    return out.reindex(pd.date_range(out.index[0], out.index[-1], freq="h", name="hour"))


def energy_kwh(quarter_kw):
    """Energy over consecutive quarter hours: power times a quarter of an hour."""
    return float(np.sum(quarter_kw)) / 4


def read_quarters(handle, chunksize=20_000):
    """Yield the semicolon-separated, decimal-comma table in chunks to limit memory."""
    for chunk in pd.read_csv(handle, sep=";", decimal=",", index_col=0, chunksize=chunksize):
        chunk.index = pd.to_datetime(chunk.index)
        yield chunk.astype("float32")


def load(path):
    """Hourly kW for every client, cached as Parquet beside the zip."""
    path = Path(path)
    cache = path.with_name("hourly.parquet")
    if cache.exists():
        return pd.read_parquet(cache)
    with zipfile.ZipFile(path) as z, z.open("LD2011_2014.txt") as f:
        quarters = pd.concat(read_quarters(f))
    hourly = hourly_from_quarters(quarters).astype("float32")
    hourly.to_parquet(cache)
    return hourly


def transition_days(index):
    """Last Sundays of March and October, when the source file has adjusted hours."""
    days = pd.DatetimeIndex(index.normalize().unique())
    last_week = days.day > 24
    return days[(days.day_of_week == 6) & last_week & days.month.isin([3, 10])]


def choose_clients(hourly, start, end, n=10):
    """Clients with no zero or missing hours in [start, end) and the steadiest yearly level.

    Only the fitting period is examined, so later behaviour cannot influence the choice.
    """
    past = hourly.loc[start:pd.Timestamp(end) - pd.Timedelta(hours=1)]
    past = past[~past.index.normalize().isin(transition_days(past.index))]
    active = past.loc[:, (past > 0).all()]
    yearly = active.groupby(active.index.year).mean()
    drift = (yearly.max() - yearly.min()) / yearly.mean()
    if len(drift) < n:
        raise ValueError(f"Only {len(drift)} clients are active throughout the period")
    return sorted(drift.sort_values(kind="stable").index[:n])


def group_total(hourly, clients):
    """Summed kW of the chosen clients. A missing client makes the hour missing."""
    return hourly[clients].astype(float).sum(axis=1, skipna=False).rename("kw")
