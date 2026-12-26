loadData().then((d) => {
  const dates = Object.keys(d.days), kw = (v) => Math.round(v).toLocaleString("en-US") + " kW", hour = (h) => String(h).padStart(2, "0") + ":00";
  const others = ["same hour last week", "same hour yesterday"], compare = new Set(others.slice(0, 1));
  const long = (iso) => new Date(iso + "T00:00Z").toLocaleDateString("en-GB", { timeZone: "UTC", weekday: "long", day: "numeric", month: "long", year: "numeric" });
  let at = dates.indexOf("2014-11-12");
  const go = (i) => { at = Math.min(Math.max(i, 0), dates.length - 1); render(); };
  const input = el("input", { type: "date", min: dates[0], max: dates.at(-1), style: "display:block;width:100%;margin-top:4px;padding:8px 10px;background:var(--field);border:1px solid var(--line);border-radius:8px",
    onchange: (e) => { const i = dates.indexOf(e.target.value); if (i >= 0) go(i); else e.target.value = dates[at]; } });
  $(".controls").append(el("label", {}, "Day to forecast", input),
    el("div", { class: "row", style: "margin-bottom:16px" }, el("button", { type: "button", onclick: () => go(at - 1) }, "Previous"), el("button", { type: "button", onclick: () => go(at + 1) }, "Next"),
      el("button", { type: "button", onclick: () => go(Math.floor(Math.random() * dates.length)) }, "Any day")),
    el("h3", {}, "Compare with a simple guess"),
    ...others.map((o) => el("label", {}, el("input", { type: "checkbox", checked: compare.has(o), onchange: (e) => { e.target.checked ? compare.add(o) : compare.delete(o); render(); } }), " " + o[0].toUpperCase() + o.slice(1))),
    el("p", { class: "small muted" }, "Forecasts run from July to December 2014 and use only readings from before midnight."));

  function render() {
    const iso = dates[at], day = d.days[iso], f = Day.peak(day[d.chosen]), a = Day.peak(day.actual);
    input.value = iso;
    const names = [d.chosen, ...compare];
    $("#result").replaceChildren(
      el("p", { class: "muted" }, "Expected peak on " + long(iso)),
      el("div", { class: "figure" }, kw(f.kw)),
      el("p", { style: "margin-top:12px" }, `Forecast for the hour from ${hour(f.hour)}. The real peak was ${kw(a.kw)} in the hour from ${hour(a.hour)}.`),
      lineChart({ labels: day.actual.map((_, i) => hour(i)), unit: "kW", tickEvery: 4, label: `Hourly load for ${iso}, actual against forecast`,
        band: { low: day.low, high: day.high, name: "expected range" },
        series: [{ name: "actual", color: "var(--ink)", values: day.actual }, { name: "forecast", color: "var(--accent)", values: day[d.chosen] },
          ...others.filter((o) => compare.has(o)).map((o) => ({ name: o, color: o === others[0] ? "var(--s1)" : "var(--s5)", dash: "6 4", values: day[o] }))] }),
      table(["Method", "Average miss this day"], names.map((m) => [m === d.chosen ? "forecast" : m, kw(Day.miss(day.actual, day[m]))])),
      el("p", { style: "margin-top:16px" }, el("button", { type: "button", onclick: () => download(`forecast_${iso}.csv`, toCSV(day.actual.map((v, i) =>
        ({ hour: hour(i), actual_kw: v, forecast_kw: day[d.chosen][i], low_kw: day.low[i], high_kw: day.high[i] })))) }, "Download this day")));
  }

  $("#evidence").append(el("h2", {}, "How well it works"),
    el("p", {}, `Measured over ${dates.length} days that played no part in building the model.`),
    table(["Method", "Average miss", "Share of load", "Peak hour within one hour"], [d.chosen, ...others].map((m) => [m === d.chosen ? "forecast (boosted trees)" : m,
      kw(d.test[m]["all days"].mae_kw), (d.test[m]["all days"].wape * 100).toFixed(1) + "%", Math.round(d.test[m].peak.peak_hour_hit_rate * 100) + "%"])),
    el("p", { style: "margin-top:12px" }, `The shaded range was built to hold 80% of hours and held ${Math.round(d.coverage * 100)}%.`),
    el("p", {}, "This covers ten steady clients in Portugal. It uses no weather or holiday information."));
  render();
});
