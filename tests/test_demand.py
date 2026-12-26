import io

import numpy as np
import pandas as pd
import pytest

from demand import backtest, features, load, run, sample


@pytest.fixture(scope="module")
def hourly():
    return sample.make()


def quarters(values, start="2012-01-01 00:15"):
    return pd.DataFrame({"MT_001": values}, index=pd.date_range(start, periods=len(values), freq="15min"))


def test_worked_example_power_and_energy():
    out = load.hourly_from_quarters(quarters([40.0, 60, 80, 60]))
    assert out.index[0] == pd.Timestamp("2012-01-01 00:00") and out.iloc[0, 0] == 60
    assert load.energy_kwh([40, 60, 80, 60]) == 60


def test_decimal_commas_and_a_missing_interval():
    text = '"";"MT_001"\n' + "".join(f'"2012-01-01 {h}";{v}\n' for h, v in
                                     [("00:15:00", "1,5"), ("00:30:00", "2,5"), ("00:45:00", "3,5"), ("01:00:00", "4,5"),
                                      ("01:15:00", "9"), ("01:45:00", "9"), ("02:00:00", "9")])
    out = load.hourly_from_quarters(pd.concat(load.read_quarters(io.StringIO(text), chunksize=3)))
    assert out.iloc[0, 0] == 3.0 and np.isnan(out.iloc[1, 0])


def test_dormant_and_drifting_clients_are_not_chosen(hourly):
    h = hourly.copy()
    h.loc[:"2012-06-01", "MT_000"] = 0
    h.loc["2013-01-01":, "MT_005"] *= 3
    assert not {"MT_000", "MT_005"} & set(load.choose_clients(h, "2012-01-01", "2014-01-01"))
    later = h.copy()
    later.loc["2014-01-01":] = 0
    assert load.choose_clients(later, "2012-01-01", "2014-01-01") == load.choose_clients(h, "2012-01-01", "2014-01-01")


def test_future_readings_never_change_the_forecast_inputs(hourly):
    kw = hourly["MT_003"]
    origin = pd.Timestamp("2013-05-08")
    changed = kw.copy()
    changed.loc[origin:] = -1
    a, b = features.build(kw, [origin]), features.build(changed, [origin])
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == 24 and a["target"].iloc[0] == origin and (a["latest_input"] < a["origin"]).all()


def test_clock_change_days():
    days = load.transition_days(pd.date_range("2014-01-01", "2014-12-31 23:00", freq="h"))
    assert [str(d.date()) for d in days] == ["2014-03-30", "2014-10-26"]
    kw = sample.make("2014-03-01", "2014-04-10", clients=1).iloc[:, 0]
    assert features.build(kw, ["2014-03-31"])["lag_24"].isna().all()


def test_zero_period_has_no_percentage_error():
    r = backtest.errors(pd.Series([0.0, 0.0]), pd.Series([1.0, 1.0]))
    assert r["wape"] is None and r["mae_kw"] == 1


def test_full_backtest(hourly, tmp_path):
    rows, r = run.run(hourly, tmp_path / "m.json", tmp_path / "r.csv")
    assert r["test_days"] == 184 and len(rows) == 184 * 24 and len(r["clients"]) == 10
    assert r["test"][r["chosen"]]["all days"]["wape"] < 0.05 and 0.6 < r["band"]["overall"] < 0.95
