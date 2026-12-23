const el = (id) => document.getElementById(id);
const years = [...new Set(book.map((b) => b.year))],
  lines = [...new Set(book.map((b) => b.line))];
const sum = (a, k) => a.reduce((s, r) => s + r[k], 0);
const ratio = (a, k) => (100 * sum(a, k)) / sum(a, "premium");
const pct = (n) => n.toFixed(2) + "%";
const signed = (n) =>
  n !== 0 && Math.abs(n) < 0.005
    ? (n > 0 ? "+" : "−") + "<0.01 pp"
    : (n > 0 ? "+" : "") + n.toFixed(2) + " pp";
const num = (n) => n.toLocaleString("en-US");
const lineMatch = (r) =>
  !el("line").selectedIndex || r.line === el("line").value;
const yearMatch = (r) =>
  !el("year").selectedIndex || r.year === +el("year").value;
let revealed = true;
for (const [key, list] of [
  ["line", ["All lines", ...lines]],
  ["year", ["All years", ...years]],
]) {
  for (const value of list) el(key).add(new Option(value, value));
  el(key).onchange = render;
}
const tabs = ["overview", "triangle", "model", "data"];
function show(id) {
  for (const tab of tabs) {
    el(tab).hidden = tab !== id;
    el(tab + "Tab").setAttribute("aria-pressed", String(tab === id));
  }
}
for (const tab of tabs) el(tab + "Tab").onclick = () => show(tab);
el("inspect").onclick = () => {
  show("triangle");
  el("triangleTab").focus();
};
el("reset").onclick = () => {
  el("year").selectedIndex = el("line").selectedIndex = 0;
  el("rate").value = 0;
  revealed = true;
  render();
};
el("asof").onclick = () => {
  revealed = false;
  triangle();
};
el("reveal").onclick = () => {
  revealed = true;
  triangle();
};

function chart() {
  const series = ["actual", "forecast"].map((k) =>
    years.map((y) =>
      ratio(
        book.filter((r) => lineMatch(r) && r.year === y),
        k,
      ),
    ),
  );
  const values = series.flat();
  const step = [2, 3, 5, 10, 15, 20, 25, 30, 40, 50].find(
    (s) => Math.max(...values) - Math.min(...values) <= 4 * s,
  );
  const low = Math.floor(Math.min(...values) / step) * step;
  const high = (Math.floor(Math.max(...values) / step) + 1) * step;
  const x = (i) => 60 + i * 53,
    py = (v) => 195 - (166 * (v - low)) / (high - low);
  const points = (a) => a.map((v, i) => x(i) + "," + py(v)).join(" ");
  let svg =
    '<svg viewBox="0 0 568 235" role="img" font-size="12" fill="#536862" aria-label="Paid ratios by accident year. ' +
    years
      .map(
        (y, i) =>
          y + " actual " + pct(series[0][i]) + " forecast " + pct(series[1][i]),
      )
      .join(", ") +
    '">';
  for (let v = low; v <= high; v += step)
    svg +=
      '<path stroke="#e2e8e3" d="M45 ' +
      py(v) +
      'H552"/><text x="38" text-anchor="end" y="' +
      (py(v) + 4) +
      '">' +
      v +
      "%</text>";
  svg +=
    '<polygon fill="#e0f0e9" opacity=".75" points="60,195 ' +
    points(series[0]) +
    ' 537,195"/>';
  series.forEach((a, i) => {
    const color = i ? "#ae7625" : "#006652";
    svg +=
      '<polyline points="' +
      points(a) +
      '" stroke="' +
      color +
      '" stroke-width="' +
      (i ? 2.3 : 3.2) +
      '" stroke-dasharray="' +
      (i ? "6 4" : "none") +
      '" fill="none"/>';
    a.forEach(
      (v, j) =>
        (svg +=
          '<circle cx="' +
          x(j) +
          '" cy="' +
          py(v) +
          '" r="' +
          (i ? 3 : 4.5) +
          '" stroke="white" fill="' +
          color +
          '"/>'),
    );
  });
  years.forEach((y, i) => {
    const active = y === +el("year").value;
    if (active)
      svg +=
        '<rect x="' +
        (x(i) - 18) +
        '" width="36" y="10" height="192" fill="#006652" opacity=".08"/>';
    svg +=
      '<text x="' +
      x(i) +
      '" y="220" text-anchor="middle" font-weight="' +
      (active ? 800 : 500) +
      '">' +
      y +
      '</text><rect x="' +
      (x(i) - 24) +
      '" y="6" width="48" height="221" fill="transparent"><title>' +
      y +
      " · Actual " +
      pct(series[0][i]) +
      " / Forecast " +
      pct(series[1][i]) +
      "</title></rect>";
  });
  el("hint").textContent =
    el("line").value + " · All accident years · Share of net earned premium";
  el("trend").innerHTML = svg + "</svg>";
}
function ranking() {
  const gaps = lines
    .map((line) => ({
      line,
      gap: ratio(
        book.filter((b) => yearMatch(b) && b.line === line),
        "gap",
      ),
    }))
    .sort((a, b) => b.gap - a.gap);
  const max = Math.max(0.01, ...gaps.map((g) => Math.abs(g.gap)));
  el("scope").textContent =
    el("year").value + " · Percentage points of premium · Select a line";
  el("ranking").replaceChildren();
  for (const { line, gap } of gaps) {
    const btn = document.createElement("button");
    const active = el("line").value === line;
    btn.setAttribute("aria-pressed", String(active));
    btn.innerHTML =
      "<span>" +
      line +
      '</span><span class="track"><i style="width:' +
      (Math.abs(gap) / max) * 100 +
      "%;background:" +
      (gap < 0 ? "#08745f" : "#bf5136") +
      '"></i></span><b class="' +
      (gap > 0 ? "bad" : "good") +
      '">' +
      signed(gap) +
      "</b>";
    btn.onclick = () => {
      el("line").value = active ? "All lines" : line;
      render();
    };
    el("ranking").append(btn);
  }
}
function triangle() {
  el("reveal").setAttribute("aria-pressed", String(revealed));
  el("asof").setAttribute("aria-pressed", String(!revealed));
  el("triangleHint").textContent =
    el("line").value +
    " · Columns indicate development age in years. Select an accident year to highlight it.";
  const a = panel.filter(lineMatch);
  let table =
    "<thead><tr><th>Accident year</th>" +
    years.map((_, i) => "<th>Age " + (i + 1) + "</th>").join("") +
    "</tr></thead><tbody>";
  for (const year of years) {
    table +=
      '<tr class="' +
      (year === +el("year").value ? "selected" : "") +
      '"><td>' +
      year +
      "</td>";
    for (let age = 1; age <= 10; age++) {
      const v = ratio(
        a.filter((r) => r.year === year && r.age === age),
        "paid",
      );
      const known = year + age - 1 <= 2007;
      const bg = known ? "12,133,104" : "199,145,52";
      table +=
        !known && !revealed
          ? "<td>—</td>"
          : '<td style="background:rgba(' +
            bg +
            "," +
            (0.045 + Math.min(v / 240, 0.44)) +
            ')">' +
            v.toFixed(2) +
            "</td>";
    }
    table += "</tr>";
  }
  el("grid").innerHTML = table + "</tbody>";
}
function models(data) {
  const subset = scores.filter((a) => lineMatch(a) && yearMatch(a));
  const denom = subset.reduce((s, r) => s + Math.abs(r.actual), 0);
  const errors = ["ladder", "forest"].map(
    (k) =>
      (100 * subset.reduce((s, r) => s + Math.abs(r[k] - r.actual), 0)) / denom,
  );
  el("modelBars").innerHTML = denom
    ? errors
        .map(
          (v, i) =>
            "<div><b>" +
            ["Chain ladder", "Random forest"][i] +
            "</b><strong>" +
            pct(v) +
            '</strong></div><div class="track"><i style="width:' +
            (v / Math.max(...errors)) * 100 +
            "%;background:" +
            ["#006652", "#af7527"][i] +
            '"></i></div>',
        )
        .join("")
    : "No future observations for this selection.";
  el("diagnosis").textContent = denom
    ? num(subset.length) +
      " held-out observations. " +
      (errors[0] < errors[1] ? "Chain ladder" : "Random forest") +
      " had lower error here. " +
      (subset.length < 15
        ? "This is a small sample."
        : "Compare individual lines before choosing a method.")
    : "The 1998 cohort already reached age ten at the cutoff.";
  function scenario() {
    const rate = +el("rate").value;
    const value =
      ratio(data, "forecast") +
      ((ratio(data, "forecast") - ratio(data, "paid")) * rate) / 100;
    el("rateLabel").textContent = (rate > 0 ? "+" : "") + rate + "%";
    el("scenario").innerHTML =
      "<b>" +
      pct(value) +
      " adjusted paid ratio</b><p>" +
      signed(ratio(data, "actual") - value) +
      " actual less adjusted forecast</p>";
  }
  el("rate").oninput = scenario;
  scenario();
}
function render() {
  const a = book.filter((b) => lineMatch(b) && yearMatch(b));
  const delta = ratio(a, "gap");
  const fields = [
    ["Paid by 2007", pct(ratio(a, "paid")), "At the valuation date"],
    ["Forecast at year 10", pct(ratio(a, "forecast")), "Chain-ladder estimate"],
    ["Actual at year 10", pct(ratio(a, "actual")), "Observed payments"],
    ["Forecast gap", signed(delta), "Actual less forecast"],
  ];
  el("kpi").innerHTML = fields
    .map(
      ([title, value, desc], i) =>
        '<div class="metric"><span>' +
        title +
        '</span><div class="value ' +
        (i === 3 && delta > 0 ? "bad" : "") +
        '">' +
        value +
        "</div><small>" +
        desc +
        "</small></div>",
    )
    .join("");
  chart();
  ranking();
  triangle();
  models(a);
  const largest = [...new Set(a.map((b) => b.line))]
    .map((line) => [line, a.filter((r) => r.line === line)])
    .map(([line, rows]) => ({ line, gap: sum(rows, "gap") }))
    .sort((u, v) => Math.abs(v.gap) - Math.abs(u.gap))[0];
  const worst = a.slice().sort((u, v) => Math.abs(v.gap) - Math.abs(u.gap))[0];
  let headline = largest.line + " had the largest absolute miss.";
  let note =
    "Review the " +
    worst.year +
    " " +
    worst.line.toLowerCase() +
    " cohort first. Its gap was " +
    signed((100 * worst.gap) / worst.premium) +
    ".";
  if (!el("year").selectedIndex && !el("line").selectedIndex) {
    headline =
      "Medical malpractice accounted for " +
      ((100 * largest.gap) / sum(a, "gap")).toFixed(1) +
      "% of the net shortfall.";
    note =
      "Review payment timing for this line before relying on its early claims history.";
  } else if (el("line").selectedIndex) {
    headline =
      "Payments were " +
      Math.abs(delta).toFixed(2) +
      " percentage points " +
      (delta > 0 ? "above" : "below") +
      " the forecast.";
    if (a.length === 1)
      note =
        "At the 2007 cutoff, " +
        pct((100 * worst.paid) / worst.actual) +
        " of the ten-year payment total had been paid.";
  }
  if (el("year").value === "1998") {
    headline = "The 1998 cohort was already ten years old.";
    note =
      "The forecast equals the observed amount. Choose a later accident year to test the forecast.";
  }
  el("action").innerHTML = "<strong>" + headline + "</strong>" + note;
  el("rows").innerHTML = a
    .map(
      (r) =>
        "<tr><td>" +
        r.line +
        "</td>" +
        ["year", "entities", "premium", "paid", "forecast", "actual", "gap"]
          .map((k) => "<td>" + (k === "year" ? r[k] : num(r[k])) + "</td>")
          .join("") +
        "</tr>",
    )
    .join("");
  el("download").onclick = () => {
    const csv = [
      Object.keys(a[0]).join(","),
      ...a.map((b) => Object.values(b).join(",")),
    ].join("\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    link.download = "claims-development.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };
}
show("overview");
render();
