"""Fit on 2012-2013, choose and calibrate on January-June 2014, test on July-December 2014."""
import argparse
import json
import platform
from pathlib import Path

import pandas as pd

from . import backtest, features, forecast, load

FIT, VALID, TEST, END = map(pd.Timestamp, ("2012-01-01", "2014-01-01", "2014-07-01", "2015-01-01"))


def midnights(start, end):
    return pd.date_range(start, end, freq="D", inclusive="left")


def run(hourly, report=None, replay=None):
    clients = load.choose_clients(hourly, FIT, VALID)
    kw = load.group_total(hourly, clients)
    fit_table, valid, test = (features.with_actual(features.build(kw, midnights(a, b)), kw)
                              for a, b in ((FIT + pd.Timedelta(days=7), VALID), (VALID, TEST), (TEST, END)))
    model = forecast.fit(fit_table)
    valid, test = forecast.predict(model, valid), forecast.predict(model, test)
    val_report = backtest.report(valid, forecast.METHODS)
    chosen = min(forecast.METHODS, key=lambda m: val_report[m]["all days"]["mae_kw"])
    test = backtest.add_band(test, chosen, backtest.bands(valid, chosen))
    out = {"clients": clients, "fit_days": len(fit_table) // 24, "validation_days": len(valid) // 24,
           "test_days": len(test) // 24, "chosen": chosen, "validation": val_report,
           "test": backtest.report(test, forecast.METHODS),
           "band": {"target": 0.8, **backtest.coverage(test)},
           "device": f"CPU, Python {platform.python_version()}"}
    rows = test[["origin", "target", "horizon", "actual", *forecast.METHODS, "low", "high"]]
    if report:
        Path(report).parent.mkdir(parents=True, exist_ok=True)
        Path(report).write_text(json.dumps(out, indent=2))
    if replay:
        Path(replay).parent.mkdir(parents=True, exist_ok=True)
        rows.round({c: 1 for c in rows.columns[3:]}).to_csv(replay, index=False)
    return rows, out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/raw/electricity.zip")
    a = ap.parse_args()
    if not Path(a.data).exists():
        raise SystemExit(f"{a.data} not found. Download it first (see README, 'Data').")
    _, r = run(load.load(a.data), "reports/metrics.json", "data/sample/replay.csv")
    print(json.dumps(r, indent=1))
