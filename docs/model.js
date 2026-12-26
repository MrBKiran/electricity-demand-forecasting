const Day = (() => {
  const peak = (v) => { const kw = Math.max(...v); return { hour: v.indexOf(kw), kw }; };
  const miss = (actual, forecast) => actual.reduce((s, a, i) => s + Math.abs(a - forecast[i]), 0) / actual.length;
  return { peak, miss };
})();
if (typeof module !== "undefined") module.exports = Day;
