import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]

st.set_page_config(page_title="Day-ahead electricity demand", layout="wide")
st.title("What would the forecast have said for tomorrow?")
st.caption("A replay of July to December 2014 for ten Portuguese clients added together. Each forecast uses only "
           "readings from before midnight. Data: UCI ElectricityLoadDiagrams20112014, Artur Trindade, CC BY 4.0.")

replay = pd.read_csv(ROOT / "data" / "sample" / "replay.csv", parse_dates=["origin", "target"])
report = json.loads((ROOT / "reports" / "metrics.json").read_text())
chosen = report["chosen"]
BASELINES = ["same hour last week", "same hour yesterday"]

left, right = st.columns([1, 2])
first, last = replay["origin"].min().date(), replay["origin"].max().date()
day = left.date_input("Day to forecast", first, min_value=first, max_value=last)
shown = right.multiselect("Compare with", BASELINES, default=BASELINES[:1])
table = replay[replay["origin"] == pd.Timestamp(day)].set_index("target")

forecast_peak, actual_peak = table[chosen].idxmax(), table["actual"].idxmax()
a, b, c = st.columns(3)
a.metric("Expected peak", f"{table[chosen].max():,.0f} kW", f"hour from {forecast_peak:%H:%M}", delta_color="off", delta_arrow="off")
b.metric("Actual peak", f"{table['actual'].max():,.0f} kW", f"hour from {actual_peak:%H:%M}", delta_color="off", delta_arrow="off")
c.metric("Average miss", f"{(table[chosen] - table['actual']).abs().mean():,.0f} kW")
st.line_chart(table[["actual", chosen, *shown]], y_label="average kW in the hour")
st.caption(f"Forecast method: {chosen}. The range in the download held {report['band']['overall']:.0%} of actual "
           "values in the test period; it was built to hold 80%.")
st.download_button("Download this day", table.to_csv(), f"forecast_{day}.csv")

st.subheader("Error over the whole test period")
st.dataframe(pd.DataFrame({m: {**r["all days"], **r["peak"]} for m, r in report["test"].items()}).T)
