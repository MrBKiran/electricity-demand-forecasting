"""Score rolling day-ahead forecasts and build error bands from validation days."""
import numpy as np
import pandas as pd

from .load import transition_days


def errors(actual, predicted):
    ok = actual.notna() & predicted.notna()
    a, p = actual[ok], predicted[ok]
    total = a.abs().sum()
    return {"mae_kw": float((p - a).abs().mean()), "wape": float((p - a).abs().sum() / total) if total else None}


def peaks(table, method):
    """Per complete day: is the predicted peak hour within one hour, and how far off is its size?"""
    rows = []
    for _, day in table.groupby("origin"):
        if day["actual"].isna().any():
            continue
        a, p = day["actual"].to_numpy(), day[method].to_numpy()
        rows.append((abs(int(a.argmax()) - int(p.argmax())) <= 1, abs(a.max() - p.max())))
    hit, size = zip(*rows)
    return {"peak_hour_hit_rate": float(np.mean(hit)), "peak_size_mae_kw": float(np.mean(size)), "days": len(rows)}


def bands(table, method, low=0.1, high=0.9):
    """Residual quantiles for each horizon, from validation only."""
    residual = (table["actual"] - table[method]).groupby(table["horizon"])
    return pd.DataFrame({"low": residual.quantile(low), "high": residual.quantile(high)})


def add_band(table, method, band):
    return table.assign(low=table[method] + table["horizon"].map(band["low"]),
                        high=table[method] + table["horizon"].map(band["high"]))


def report(table, methods):
    """Errors overall and by slice for each method."""
    changed = table["origin"].isin(transition_days(pd.DatetimeIndex(table["origin"])))
    weekend = table["weekday"] >= 5
    slices = {"all days": slice(None), "without clock-change days": ~changed,
              "weekdays": ~weekend, "weekends": weekend}
    return {m: {**{k: errors(table.loc[s, "actual"], table.loc[s, m]) for k, s in slices.items()},
                "peak": peaks(table, m)} for m in methods}


def coverage(table):
    inside = table["actual"].between(table["low"], table["high"])
    return {"overall": float(inside.mean()),
            "by_horizon": {int(h): float(v) for h, v in inside.groupby(table["horizon"]).mean().items()}}
