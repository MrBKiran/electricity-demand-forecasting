"""Pack the committed replay and report for the web page in docs/. Needs no raw data."""
import json
from pathlib import Path

import pandas as pd

COLUMNS = ["actual", "boosted trees", "same hour last week", "same hour yesterday", "low", "high"]


def site_data(replay, report):
    if report["chosen"] != "boosted trees":
        raise ValueError("The page text assumes the boosted trees were chosen")
    days = {str(o.date()): {c: g[c].round().astype(int).tolist() for c in COLUMNS}
            for o, g in replay.sort_values("target").groupby("origin")}
    return {"days": days, "chosen": report["chosen"], "test": report["test"], "coverage": report["band"]["overall"]}


if __name__ == "__main__":
    data = site_data(pd.read_csv("data/sample/replay.csv", parse_dates=["origin", "target"]),
                     json.loads(Path("reports/metrics.json").read_text()))
    Path("docs/data.json").write_text(json.dumps(data, separators=(",", ":")))
    print("wrote docs/data.json", len(data["days"]), "days")
