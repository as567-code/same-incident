import { judge } from "./model.mjs";

const $ = (id) => document.getElementById(id);
const data = await (await fetch("data.json")).json();
const { model, test } = data;
const COLOR = { new: "#c2410c", known: "#1d4ed8", ask: "#a16207" };
const VIEW = 330; // metres from the centre to the edge of the map

for (const e of data.events) {
  e.shown = e.reports.filter((r) => r.show);
  for (const r of e.shown) r.result = judge(model, e.family, r, e.reports);
}
let event = data.events[1];
let upTo = 1;
let mine = null;
let timer = 0;

const say = {
  gap: (h) => (h < 1 ? `${Math.max(1, Math.round(h * 60))} min` : h < 48 ? `${h.toFixed(h < 10 ? 1 : 0)} hours` : `${Math.round(h / 24)} days`),
  far: (m) => (m < 1 ? "Same spot" : `${Math.round(m * 3.281)} ft away`),
  pct: (p) => (p > 0.99 ? "Over 99%" : p < 0.01 ? "Under 1%" : `${Math.round(100 * p)}%`),
};
function reason(res) {
  if (!res.best) return "Nothing like it reported nearby in the past 30 days.";
  const b = res.best;
  return `${say.far(b.metres)}, ${say.gap(b.hours)} after another report${b.open ? " that is still open" : " that was closed"}.`;
}
const verdict = { known: "Already known", ask: "Ask one question", new: "New incident" };

function draw() {
  const canvas = $("map");
  const scale = Math.min(3, devicePixelRatio || 1);
  const { width, height } = canvas.getBoundingClientRect();
  canvas.width = width * scale;
  canvas.height = height * scale;
  const c = canvas.getContext("2d");
  c.scale(scale, scale);
  const k = Math.min(width, height) / 2 / VIEW;
  const at = (x, y) => [width / 2 + x * k, height / 2 - y * k];
  c.lineCap = "round";
  c.lineJoin = "round";
  for (const [grow, color] of [[3, "#d8d2c7"], [0, "#ffffff"]]) {
    c.strokeStyle = color;
    for (const [, feet, pts] of event.streets) {
      c.lineWidth = Math.max(3, feet * 0.3048 * k) + grow;
      c.beginPath();
      pts.forEach(([x, y], i) => (i ? c.lineTo(...at(x, y)) : c.moveTo(...at(x, y))));
      c.stroke();
    }
  }
  c.font = "12px 'Helvetica Neue', Arial, sans-serif";
  c.fillStyle = "#6b645b";
  c.textAlign = "center";
  c.textBaseline = "middle";
  const placed = [];
  const byLength = event.streets.map(([name, , p]) => ({ name, a: p[0], b: p[p.length - 1] }))
    .map((s) => ({ ...s, len: Math.hypot(s.b[0] - s.a[0], s.b[1] - s.a[1]) })).sort((s, t) => t.len - s.len);
  for (const s of byLength) {
    if (!s.name || placed.some((p) => p.name === s.name)) continue;
    const [x, y] = at((s.a[0] + s.b[0]) / 2, (s.a[1] + s.b[1]) / 2);
    const wide = c.measureText(s.name).width;
    if (s.len * k < wide * 0.8 || x < wide / 2 || y < 12 || x > width - wide / 2 || y > height - 12) continue;
    if (placed.some((p) => Math.hypot(p.x - x, p.y - y) < 50)) continue;
    let angle = -Math.atan2(s.b[1] - s.a[1], s.b[0] - s.a[0]);
    if (Math.abs(angle) > Math.PI / 2) angle += Math.PI;
    c.save();
    c.translate(x, y);
    c.rotate(angle);
    c.fillText(s.name, 0, 0);
    c.restore();
    placed.push({ name: s.name, x, y });
  }
  // Many reports share one address, so fan repeats out around the spot.
  const spots = new Map();
  const visible = event.shown.slice(0, upTo);
  visible.forEach((r) => {
    const key = `${Math.round(r.x / 6)},${Math.round(r.y / 6)}`;
    const n = spots.get(key) ?? 0;
    spots.set(key, n + 1);
    const ring = 9 * Math.sqrt(n);
    r.px = at(r.x, r.y);
    r.px = [r.px[0] + ring * Math.cos(n * 2.4), r.px[1] + ring * Math.sin(n * 2.4)];
  });
  visible.forEach((r, i) => {
    const newest = i === visible.length - 1;
    const to = r.result.best?.report;
    if (newest && r.result.call !== "new" && to) {
      c.strokeStyle = COLOR[r.result.call];
      c.lineWidth = 2;
      c.beginPath();
      c.moveTo(...r.px);
      c.lineTo(...(to.px && visible.includes(to) ? to.px : at(to.x, to.y)));
      c.stroke();
    }
    c.fillStyle = COLOR[r.result.call];
    c.beginPath();
    c.arc(...r.px, newest ? 8 : 5.5, 0, 7);
    c.fill();
    c.strokeStyle = r.staff ? "#0f766e" : "#ffffff";
    c.lineWidth = r.staff ? 2 : 1;
    c.stroke();
  });
  if (mine) {
    const p = at(mine.x, mine.y);
    c.strokeStyle = "#1c1917";
    c.lineWidth = 3;
    c.beginPath();
    c.arc(...p, 11, 0, 7);
    c.stroke();
    c.fillStyle = COLOR[mine.result.call];
    c.beginPath();
    c.arc(...p, 6, 0, 7);
    c.fill();
  }
}

function render() {
  const visible = event.shown.slice(0, upTo);
  const opened = visible.filter((r) => r.result.call !== "known").length;
  $("calls").textContent = visible.length;
  $("incidents").textContent = opened;
  $("incWord").textContent = opened === 1 ? "incident" : "incidents";
  $("pos").max = event.shown.length;
  $("pos").value = upTo;
  $("feed").replaceChildren(...visible.map((r) => {
    const li = document.createElement("li");
    li.className = r.result.call;
    const top = document.createElement("div");
    const b = document.createElement("b");
    b.textContent = verdict[r.result.call];
    top.append(b, ` \u00b7 ${event.wording[r.what]}, ${r.street || "no street given"}`);
    const why = document.createElement("small");
    why.textContent = `${reason(r.result)} ${say.pct(r.result.p)} likely a repeat.`;
    const staff = document.createElement("small");
    staff.textContent = r.staff ? "City staff: repeat" : "City staff: not marked as a repeat";
    li.append(top, why, staff);
    return li;
  }).reverse());
  if (mine) judgeMine();
  draw();
}

function judgeMine() {
  const now = event.shown[upTo - 1].h + 0.05;
  mine.h = now;
  mine.what = +$("what").value;
  const known = event.reports.filter((r) => r.h <= now);
  mine.result = judge(model, event.family, mine, known);
  $("answer").textContent = `${verdict[mine.result.call]}. ${reason(mine.result)} ${say.pct(mine.result.p)} likely a repeat.`;
  $("yours").hidden = false;
}

function stop() {
  clearInterval(timer);
  timer = 0;
  $("play").textContent = upTo >= event.shown.length ? "Play again" : "Play the calls";
}
function play() {
  if (timer) return stop();
  if (upTo >= event.shown.length) upTo = 1;
  $("play").textContent = "Pause";
  render();
  timer = setInterval(() => {
    upTo += 1;
    render();
    if (upTo >= event.shown.length) stop();
  }, Math.max(140, 6000 / event.shown.length));
}
function choose(e) {
  stop();
  event = e;
  mine = null;
  $("yours").hidden = true;
  upTo = e.shown.length;
  $("headline").textContent = `${e.shown.length} reports in ${e.hours / 24} days. How many problems?`;
  $("what").replaceChildren(...e.wording.map((w, i) => new Option(w, i)).filter((o, i, all) => all.findIndex((q) => q.text === o.text) === i));
  [...$("tabs").children].forEach((b, i) => b.setAttribute("aria-pressed", data.events[i] === e));
  stop();
  render();
}

data.events.forEach((e) => {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = `${e.title.replace(", Brooklyn", "")} (${e.shown.length})`;
  b.addEventListener("click", () => choose(e));
  $("tabs").append(b);
});
$("play").addEventListener("click", play);
$("pos").addEventListener("input", () => { if (timer) stop(); upTo = +$("pos").value; render(); stop(); });
$("what").addEventListener("change", () => { judgeMine(); draw(); });
$("clear").addEventListener("click", () => { mine = null; $("yours").hidden = true; draw(); });
$("map").addEventListener("click", (ev) => {
  const box = $("map").getBoundingClientRect();
  const k = Math.min(box.width, box.height) / 2 / VIEW;
  const x = (ev.clientX - box.left - box.width / 2) / k;
  const y = -(ev.clientY - box.top - box.height / 2) / k;
  if (Math.hypot(x, y) > 300) {
    $("hint").textContent = "Pick a spot nearer the middle.";
    return;
  }
  $("hint").textContent = "Click the map to add your own report.";
  mine = { x, y, closed: null };
  judgeMine();
  draw();
});
addEventListener("resize", draw);

const range = ([v, lo, hi]) => {
  const td = document.createElement("td");
  const s = document.createElement("small");
  s.textContent = `${Math.round(100 * lo)}% to ${Math.round(100 * hi)}%`;
  td.append(`${Math.round(100 * v)}%`, s);
  return td;
};
const NAMES = {
  "same address, still open": "Match the exact address",
  "tuned distance and time rule": "Best distance and time rule",
  "model, balanced": "This model, balanced setting",
  "model, careful": "This model, careful setting (used above)",
};
$("n").textContent = test.counts.test.toLocaleString("en-US");
for (const [key, label] of Object.entries(NAMES)) {
  const tr = document.createElement("tr");
  if (key === "model, careful") tr.className = "main";
  const th = document.createElement("th");
  th.scope = "row";
  th.textContent = label;
  tr.append(th, range(test.test[key].precision), range(test.test[key].recall));
  $("methods").tBodies[0].append(tr);
}
const TYPES = { hydrant: "Hydrants", leak: "Leaks and main breaks", pothole: "Potholes", "dirty water": "Dirty water", "no water": "No water" };
for (const [key, label] of Object.entries(TYPES)) {
  const s = test.byType[key]["model, careful"];
  const tr = document.createElement("tr");
  const cells = s.flagged < 20
    ? ["Almost never links these", `${Math.round(100 * s.recall[0])}%`]
    : [`${Math.round(100 * s.precision[0])}%`, `${Math.round(100 * s.recall[0])}%`];
  const th = document.createElement("th");
  th.scope = "row";
  th.textContent = label;
  tr.append(th, ...[...cells, s.duplicates.toLocaleString("en-US")].map((v) => Object.assign(document.createElement("td"), { textContent: v })));
  $("types").tBodies[0].append(tr);
}
choose(event);
