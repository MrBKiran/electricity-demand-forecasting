"""The web page in docs/ must give the same answers as the Python code. Needs Node; skipped without it."""
import json
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from demand.export import site_data

ROOT = Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Node is not installed")


def js(expression, data):
    code = ("const M=require('./docs/model.js');const d=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            f"console.log(JSON.stringify({expression}))")
    out = subprocess.run(["node", "-e", code], input=json.dumps(data), capture_output=True, text=True,
                         encoding="utf-8", check=True, cwd=ROOT)
    return json.loads(out.stdout)


def test_page_reproduces_the_reported_error():
    report = json.loads((ROOT / "reports" / "metrics.json").read_text())
    d = site_data(pd.read_csv(ROOT / "data" / "sample" / "replay.csv", parse_dates=["origin", "target"]), report)
    want = report["test"][d["chosen"]]
    days = "Object.values(d.days)"
    assert len(d["days"]) == 184
    miss = js(f"{days}.map(x => M.miss(x.actual, x[d.chosen]))", d)
    assert sum(miss) / 184 == pytest.approx(want["all days"]["mae_kw"], abs=0.5)
    peaks = js(f"{days}.map(x => [M.peak(x.actual).hour, M.peak(x[d.chosen]).hour])", d)
    assert sum(abs(a - b) <= 1 for a, b in peaks) / 184 == pytest.approx(want["peak"]["peak_hour_hit_rate"], abs=0.02)
