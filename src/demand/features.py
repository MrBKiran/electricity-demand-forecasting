"""Everything known at the forecast origin (midnight) about each of the next 24 hours."""
import numpy as np
import pandas as pd

from .load import transition_days

HOURS = 24
COLUMNS = ["horizon", "weekday", "lag_24", "lag_168", "mean_24", "mean_168", "same_hour_mean_7d"]


def build(kw, origins):
    """24 rows per origin. The last reading used is the hour starting one hour before the origin."""
    # hours touched by a clock change are not normal readings, so they are not used as inputs
    usable = kw.mask(kw.index.normalize().isin(transition_days(kw.index)))
    parts = []
    for origin in pd.DatetimeIndex(origins):
        past = usable.loc[:origin - pd.Timedelta(hours=1)]
        target = pd.date_range(origin, periods=HOURS, freq="h")
        week = past.reindex(pd.date_range(end=origin - pd.Timedelta(hours=1), periods=168, freq="h"))
        grid = week.to_numpy().reshape(7, HOURS)
        known = np.isfinite(grid).any(axis=0)
        same_hour = np.full(HOURS, np.nan)
        same_hour[known] = np.nanmean(grid[:, known], axis=0)
        latest = target - pd.Timedelta(hours=24)
        assert latest.max() < origin, "a feature would use a reading from after the origin"
        parts.append(pd.DataFrame({
            "origin": origin, "target": target, "horizon": range(1, HOURS + 1), "weekday": target.day_of_week,
            "lag_24": past.reindex(latest).to_numpy(),
            "lag_168": past.reindex(target - pd.Timedelta(hours=168)).to_numpy(),
            "mean_24": week.iloc[-24:].mean(), "mean_168": week.mean(), "same_hour_mean_7d": same_hour,
            "latest_input": latest}))
    return pd.concat(parts, ignore_index=True)


def with_actual(table, kw):
    return table.assign(actual=kw.reindex(table["target"]).to_numpy())
