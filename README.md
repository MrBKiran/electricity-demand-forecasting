# Electricity Demand Forecasting

**Live page:** https://mrbkiran.github.io/electricity-demand-forecasting/

## What it does

Standing at midnight, how much electricity will a group of customers use in each of the next 24 hours, and when will the peak come? This project forecasts the hourly average load for ten Portuguese clients added together. The app replays any day from July to December 2014 and shows the forecast, the simple "same hour last week" guess, the expected peak and what really happened.

## Architecture

```mermaid
flowchart TD
    zip[("UCI meter table<br/>15-minute kW, 370 clients")] --> load["load.py<br/>hourly average kW,<br/>pick ten steady clients"]
    load --> features["features.py<br/>yesterday, last week and<br/>recent averages at midnight"]
    features --> forecast["forecast.py<br/>two copy rules and<br/>boosted trees"]
    forecast --> backtest["backtest.py<br/>errors, peaks and<br/>80% bands"]
    backtest --> report[("reports/metrics.json")]
    backtest --> replay[("data/sample/replay.csv")]
    report --> app["Streamlit app"]
    replay --> app
    replay --> export["export.py"]
    report --> export
    export --> json[("docs/data.json")]
    json --> page["Web page<br/>replay any day"]
```

| File | What it does |
|---|---|
| `src/demand/load.py` | Reads the large file in chunks, averages to hours, marks clock-change days, picks the clients |
| `src/demand/features.py` | Builds 24 rows per midnight and stops if any input is from after midnight |
| `src/demand/forecast.py` | Same hour yesterday, same hour last week, and one model for all 24 hours |
| `src/demand/backtest.py` | Errors, peak timing and size, and error bands for each hour ahead |
| `src/demand/run.py` | Runs the whole experiment and writes the report and the replay file |
| `src/demand/sample.py` | Invented load curves for the tests |
| `src/demand/export.py` | Packs the replay file and results for the web page |
| `app/streamlit_app.py` | Date selector, comparison lines, peak cards and a download |
| `docs/` | The web page: the day replay and chart in JavaScript |

The source labels each reading with the end of its 15 minutes, so 00:15 to 01:00 make up the hour starting at 00:00. Charts show power in kW. Averaged over an hour, the same number is the energy in kWh.

## Setup (Windows PowerShell, Python 3.11)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m demand.run
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Tests run offline on invented examples and need no account.

The app works straight after cloning, because the replay file is included. The `demand.run` step is only needed to rebuild it from the raw data.

## Web page

`docs/` is a static page. It replays the saved forecasts and needs no server.

```
python -m http.server -d docs
```

Then open http://localhost:8000. To refresh the page's data, run `python -m demand.export` with `PYTHONPATH=src` after the steps above. `tests/test_site.py` checks the page against the Python code and needs Node.

## Data

Download [ElectricityLoadDiagrams20112014](https://archive.ics.uci.edu/static/public/321/electricityloaddiagrams20112014.zip) (UCI 321, Artur Trindade, CC BY 4.0, 260 MB) to `data/raw/electricity.zip`. The raw file is not committed. `data/sample/replay.csv` and `docs/data.json` are derived from it: hourly totals for ten clients plus this project's forecasts.

## Results

Fitted on 2012-2013, chosen on January-June 2014, tested on 184 days from July to December 2014.

| method | average miss | miss as share of load | peak hour within 1 hour | peak size miss |
|---|---|---|---|---|
| same hour yesterday | 236 kW | 6.3% | 71% | 309 kW |
| same hour last week | 184 kW | 4.9% | 70% | 200 kW |
| **boosted trees** | **143 kW** | **3.8%** | **77%** | **162 kW** |

- Weekends are harder than weekdays: 4.4% against 3.6%.
- Leaving out clock-change days barely moves the result (142 kW).
- The 80% band held 82% of actual hours, between 74% and 88% depending on the hour ahead.

Full run record: `reports/metrics.json`.

## Limitations

The clients were picked for being active and steady in 2012-2013, so the results say little about new or erratic customers. There is no weather or holiday information. This covers ten clients in one country more than a decade ago.
