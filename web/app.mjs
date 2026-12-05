const q = (selector) => document.querySelector(selector);
const labels = ["Recorded", "Missing", "Stale", "Out of range"];
const stateLabel = (value) => (value ? "Degraded" : "Clear");

function svg(name, attrs) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", name);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  return node;
}

function drawChart(series) {
  const root = q("#chart");
  const title = root.querySelector("title");
  root.replaceChildren(title);
  const width = 720;
  const height = 228;
  const left = 46;
  const right = 14;
  const top = 16;
  const bottom = 28;
  const yMin = -8;
  const yMax = 136;
  const x = (index) => left + (index / Math.max(1, series.length - 1)) * (width - left - right);
  const y = (value) => top + ((yMax - value) / (yMax - yMin)) * (height - top - bottom);
  for (const mark of [0, 60, 122.153]) {
    const line = svg("line", {
      x1: left, x2: width - right, y1: y(mark), y2: y(mark),
      stroke: mark === 60 ? "#8c2f12" : "#d9d0c3",
      "stroke-dasharray": mark === 60 ? "4 4" : "0",
      "stroke-width": mark === 122.153 ? 1.4 : 1,
    });
    root.append(line);
    const label = svg("text", {
      x: 4, y: y(mark) + 4, fill: "#5e584f", "font-size": 11,
      "font-family": "ui-sans-serif, system-ui, sans-serif",
    });
    label.textContent = mark === 122.153 ? "122.153" : String(mark);
    root.append(label);
  }
  const usable = series.filter((pair) => pair[0] !== null && pair[1] !== null);
  if (!usable.length) return;
  const upper = series.map((pair, index) => `${x(index).toFixed(1)},${y(pair[1] ?? pair[0] ?? 0).toFixed(1)}`);
  const lower = series.map((pair, index) => [index, pair]).reverse()
    .map(([index, pair]) => `${x(index).toFixed(1)},${y(pair[0] ?? pair[1] ?? 0).toFixed(1)}`);
  root.append(svg("polygon", {
    points: [...upper, ...lower].join(" "),
    fill: "#e7efe9",
    stroke: "#1f4d40",
    "stroke-width": 1.4,
    "stroke-linejoin": "round",
  }));
}

function drawBars(motes) {
  const root = q("#bars");
  const title = root.querySelector("title");
  root.replaceChildren(title);
  const width = 720;
  const height = 140;
  const left = 28;
  const top = 12;
  const bottom = 22;
  const max = Math.max(...motes.map((mote) => mote.exact_122153), 1);
  const slot = (width - left - 8) / motes.length;
  motes.forEach((mote, index) => {
    const barHeight = (mote.exact_122153 / max) * (height - top - bottom);
    const rect = svg("rect", {
      x: left + index * slot + 1,
      y: height - bottom - barHeight,
      width: Math.max(1, slot - 2),
      height: Math.max(mote.exact_122153 ? barHeight : 0, mote.exact_122153 ? 1 : 0),
      fill: mote.exact_122153 ? "#8c2f12" : "#d9d0c3",
    });
    const tip = svg("title", {});
    tip.textContent = `Mote ${mote.mote}: ${mote.exact_122153.toLocaleString()} rows with 122.153, ${mote.rows.toLocaleString()} received`;
    rect.append(tip);
    root.append(rect);
  });
  for (const moteId of [1, 27, 54]) {
    const label = svg("text", {
      x: left + (moteId - 1) * slot,
      y: height - 6,
      fill: "#5e584f",
      "font-size": 11,
      "font-family": "ui-sans-serif, system-ui, sans-serif",
    });
    label.textContent = String(moteId);
    root.append(label);
  }
}

function render(reports) {
  const key = `${q("#case").value}-${q("#build").value}`;
  const evidence = reports.cases[key];
  const polls = evidence.count.toLocaleString();
  q("#verdict").textContent = evidence.first_violation_ms === null
    ? `Pass: the C host matched the fixed contract across ${polls} polls. Degraded polls: ${evidence.degraded_polls.toLocaleString()}.`
    : `First contract miss at ${evidence.first_violation_ms.toLocaleString()} ms. Degraded polls on this build: ${evidence.degraded_polls.toLocaleString()} of ${polls}.`;
  q("#fixture").hidden = !evidence.fixture;
  q("tbody").replaceChildren(...evidence.opening.map((row) => {
    const tr = document.createElement("tr");
    if (row.expected_degraded !== row.degraded) tr.classList.add("mismatch");
    const callback = row.fixture && row.temperature_c !== row.logged_temperature_c
      ? `${labels[row.status]} (${row.temperature_c}°C)`
      : labels[row.status];
    const cells = [
      `${row.tick_ms.toLocaleString()} ms`,
      row.logged_at,
      String(row.epoch),
      row.logged_temperature_c === "" ? "Empty" : row.logged_temperature_c,
      callback,
      stateLabel(row.expected_degraded),
      stateLabel(row.degraded),
    ];
    for (const value of cells) {
      const td = document.createElement("td");
      td.textContent = value;
      tr.append(td);
    }
    return tr;
  }));
}

try {
  const response = await fetch("./reports.json", { signal: AbortSignal.timeout(10000) });
  if (!response.ok) throw new Error("evidence missing");
  const reports = await response.json();
  drawChart(reports.series["1"]);
  drawBars(reports.motes);
  q("form").addEventListener("submit", (event) => event.preventDefault());
  for (const selector of ["#case", "#build"]) q(selector).addEventListener("change", () => render(reports));
  render(reports);
} catch {
  q("#verdict").textContent = "Host evidence could not be loaded. Run make site, then open the dist page.";
}
