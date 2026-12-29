import * as c from "./core.js";

const $ = (s, el = document) => el.querySelector(s);
const NS = "http://www.w3.org/2000/svg";
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const TYPES = ["Equity", "Mixed assets", "Bonds", "Flexible"];
const money = (v) => (v >= 1000 ? `€${(v / 1000).toFixed(1)}bn` : `€${v >= 10 ? Math.round(v) : +v.toFixed(1)}m`);
const count = (v) => Math.round(v).toLocaleString("en-GB");
const pct = (v) => `${Math.round(v * 100)}%`;
const plural = (n, one, many) => `${count(n)} ${n === 1 ? one : many}`;
const svg = (tag, attrs = {}, text) => {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text !== undefined) e.textContent = text;
  return e;
};
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

const DATA = await fetch("data/launches.json").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).catch(() => null);
if (!DATA) {
  document.querySelectorAll("[data-needs-data]").forEach((n) => { n.replaceChildren(el("p", "note", "The fund data did not load. Reload the page to try again.")); });
  throw new Error("data missing");
}
const FUNDS = DATA.launches;

/* ---------- 1. The committee game ---------- */
const GAME = { month: 12, target: 100, size: 8, wins: 3, floor: 5 };
const game = { seed: 0, hand: [], stops: [], round: 0, shown: false };

function curve(f, target) {
  const W = 640, HH = 340, L = 46, R = 14, T = 18, B = 34;
  const top = Math.max(target * 1.25, ...f.a.slice(0, c.HORIZON + 1).map((_, m) => c.assetsAt(f, m))) * 1.05;
  const x = (m) => L + (m / c.HORIZON) * (W - L - R), y = (v) => HH - B - (v / top) * (HH - T - B);
  return { W, HH, L, R, T, B, top, x, y };
}
const path = (f, x, y, from, to) => {
  let d = "";
  for (let m = from; m <= Math.min(to, f.a.length - 1); m++) d += `${d ? "L" : "M"}${x(m).toFixed(1)},${y(c.assetsAt(f, m)).toFixed(1)}`;
  return d;
};
/** y range before the reveal must not give the future away, so it only knows the first year and the target. */
function drawCard(reveal) {
  const f = game.hand[game.round], host = $("#card-chart");
  const seen = { ...f, a: f.a.slice(0, GAME.month + 1) };
  const g = curve(reveal ? f : seen, GAME.target), { W, HH, L, R, T, B, x, y, top } = g;
  const s = svg("svg", { viewBox: `0 0 ${W} ${HH}`, role: "img", "aria-label": reveal ? outcome(f) : `Assets in the first ${GAME.month} months, ending at ${money(c.assetsAt(f, GAME.month))}` });
  const step = top > 400 ? 200 : top > 160 ? 100 : top > 80 ? 50 : 25;
  for (let v = 0; v <= top; v += step) {
    s.append(svg("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), class: v ? "grid" : "base" }));
    s.append(svg("text", { x: L - 8, y: y(v) + 4, class: "tick", "text-anchor": "end" }, v));
  }
  for (let m = 0; m <= 60; m += 12) s.append(svg("text", { x: x(m), y: HH - 12, class: "tick", "text-anchor": m === 60 ? "end" : "middle" }, m ? `${m}` : "Launch"));
  s.append(svg("line", { x1: L, x2: W - R, y1: y(GAME.target), y2: y(GAME.target), class: "aim" }));
  s.append(svg("text", { x: L + 4, y: y(GAME.target) - 8, class: "label" }, `Target €${GAME.target}m`));
  if (reveal) {
    const hit = c.reachedAt(f, GAME.target) !== -1;
    const later = svg("path", { d: path(f, x, y, GAME.month, c.HORIZON), class: `line ${hit ? "hit" : "never"}` });
    s.append(later);
    const end = Math.min(f.a.length - 1, c.HORIZON);
    if (f.d !== null && f.d <= c.HORIZON) {
      s.append(svg("path", { d: `M${x(end) - 5},${y(c.assetsAt(f, end)) - 5}l10,10m0,-10l-10,10`, class: "cross" }));
    } else s.append(svg("circle", { cx: x(end), cy: y(c.assetsAt(f, end)), r: 5, class: hit ? "dot hit" : "dot never" }));
    if (!calm) { const n = later.getTotalLength?.() ?? 0; if (n) later.animate([{ strokeDasharray: `${n}`, strokeDashoffset: n }, { strokeDasharray: `${n}`, strokeDashoffset: 0 }], { duration: 1100, easing: "ease-out" }); }
  }
  s.append(svg("path", { d: path(f, x, y, 0, GAME.month), class: "line known" }));
  s.append(svg("circle", { cx: x(GAME.month), cy: y(c.assetsAt(f, GAME.month)), r: 5, class: "dot known" }));
  if (!reveal) {
    const cover = svg("g", { class: "cover" });
    cover.append(svg("rect", { x: x(GAME.month) + 10, y: T - 10, width: W - R - x(GAME.month) - 10, height: HH - T - B + 10 }));
    s.insertBefore(cover, s.querySelector(".aim"));
    s.append(svg("text", { x: x(36) + 5, y: y(top / 2.6), class: "cover-text", "text-anchor": "middle" }, "The next four years"));
  }
  host.replaceChildren(s);
}
function outcome(f) {
  const r = c.reachedAt(f, GAME.target), peak = Math.max(...f.a.slice(0, c.HORIZON + 1).map((_, m) => c.assetsAt(f, m)));
  if (r !== -1) return `Reached €${GAME.target}m in month ${r}.`;
  return f.d !== null && f.d <= c.HORIZON ? `Never got past ${money(peak)}. Left the register after ${f.d} months.` : `Never got past ${money(peak)} in five years.`;
}
const month = (s) => new Date(`${s}-01T00:00:00Z`).toLocaleDateString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" });

function showRound() {
  const f = game.hand[game.round];
  game.shown = false;
  $("#round").textContent = `Fund ${game.round + 1} of ${GAME.size}`;
  const now = c.assetsAt(f, 12), half = c.assetsAt(f, 6);
  const facts = [["Type", TYPES[f.b]], ["Launched", month(f.s)], ["Assets after 12 months", money(now)], ["Change since month 6", `${now >= half ? "+" : "−"}${money(Math.abs(now - half))}`], ["Investors", count(c.holdersAt(f, 12))]];
  $("#facts").replaceChildren(...facts.flatMap(([k, v]) => [el("dt", "", k), el("dd", "", v)]));
  $("#verdict").replaceChildren();
  $("#votes").hidden = false; $("#next").hidden = true;
  drawCard(false);
}
function vote(stop) {
  if (game.shown) return;
  const f = game.hand[game.round], hit = c.reachedAt(f, GAME.target) !== -1;
  game.stops[game.round] = stop; game.shown = true;
  drawCard(true);
  const good = stop !== hit;
  const head = stop ? (hit ? "You stopped a later success" : "Right to stop") : hit ? "Right to keep" : "You kept paying";
  $("#verdict").replaceChildren(el("p", good ? "good" : "bad", head), el("p", "", outcome(f)), el("p", "who", `${f.n}, CNMV register no. ${f.i.replace("-0", "")}`));
  $("#votes").hidden = true;
  const next = $("#next");
  next.hidden = false; next.textContent = game.round + 1 === GAME.size ? "See the result" : "Next fund"; next.focus({ preventScroll: true });
}
function showResult() {
  const { hand, stops } = game, me = c.tally(hand, stops, 12, GAME.target);
  const rule = c.tally(hand, hand.map((f) => c.assetsAt(f, 12) < GAME.floor), 12, GAME.target), none = c.tally(hand, hand.map(() => false), 12, GAME.target);
  const row = (name, t) => { const r = el("tr"); r.append(el("th", "", name), el("td", "", `${t.keptSuccesses} of ${t.successes}`), el("td", "", `${t.stoppedFailures} of ${t.failures}`), el("td", "", t.yearsSpent.toFixed(1))); r.firstChild.scope = "row"; return r; };
  const body = $("#result tbody");
  body.replaceChildren(row("You", me), row(`Stop below €${GAME.floor}m`, rule), row("Keep everything", none));
  $("#game").hidden = true; $("#result").hidden = false; $("#result h3").focus({ preventScroll: true });
}
function newHand(seed) {
  Object.assign(game, { seed, hand: c.draw(FUNDS.filter((f) => !f.x), 12, GAME.target, GAME.size, GAME.wins, seed), stops: [], round: 0 });
  $("#game").hidden = false; $("#result").hidden = true;
  showRound();
}
$("#keep").addEventListener("click", () => vote(false));
$("#stop").addEventListener("click", () => vote(true));
$("#next").addEventListener("click", () => { if (++game.round >= GAME.size) showResult(); else { showRound(); $("#keep").focus({ preventScroll: true }); } });
$("#again").addEventListener("click", () => newHand(game.seed + 1));

/* ---------- 2. The review gate over every launch ---------- */
const rule = { steps: [[12, 5]], active: 0, target: 100, kind: -1 };
const pool = () => (rule.kind < 0 ? FUNDS : FUNDS.filter((f) => f.g === rule.kind));
const field = $("#field"), g2 = field.getContext("2d");
const LO = 0.1, HI = 3600;
let box;
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const INK = css("--ink"), SOFT = css("--muted"), HIT = css("--hit"), MISS = css("--miss"), LINE = css("--rule"), IDLE = css("--idle"), GONE = css("--gone"), PAPER = css("--paper"), GATE = css("--cover");
const px = (m) => box.l + (m / c.HORIZON) * (box.w - box.l - box.r);
const py = (v) => box.h - box.b - (Math.log(Math.max(v, LO) / LO) / Math.log(HI / LO)) * (box.h - box.t - box.b);
const fromY = (y) => LO * Math.exp(((box.h - box.b - y) / (box.h - box.t - box.b)) * Math.log(HI / LO));
const fromX = (x) => ((x - box.l) / (box.w - box.l - box.r)) * c.HORIZON;

function size() {
  const w = field.clientWidth, h = Math.round(Math.min(520, Math.max(340, w * 0.55))), r = Math.min(2, devicePixelRatio || 1);
  field.width = w * r; field.height = h * r; field.style.height = `${h}px`;
  g2.setTransform(r, 0, 0, r, 0, 0);
  box = { w, h, l: 48, r: 14, t: 14, b: 32 };
}
function strand(f, from, to, color, width, alpha) {
  const end = Math.min(to, f.a.length - 1);
  if (end <= from) return;
  g2.beginPath();
  for (let m = from; m <= end; m++) { const x = px(m), y = py(c.assetsAt(f, m)); m === from ? g2.moveTo(x, y) : g2.lineTo(x, y); }
  g2.strokeStyle = color; g2.lineWidth = width; g2.globalAlpha = alpha; g2.stroke(); g2.globalAlpha = 1;
}
function paint() {
  const { steps, target } = rule;
  g2.clearRect(0, 0, box.w, box.h);
  g2.font = '500 12px Barlow, sans-serif'; g2.fillStyle = SOFT; g2.strokeStyle = LINE; g2.lineWidth = 1;
  for (const v of [0.1, 1, 10, 100, 1000]) {
    const y = Math.round(py(v)) + 0.5;
    g2.beginPath(); g2.moveTo(box.l, y); g2.lineTo(box.w - box.r, y); g2.stroke();
    g2.textAlign = "right"; g2.fillText(v >= 1000 ? "€1bn" : `€${v}m`, box.l - 7, y + 4);
  }
  for (let a = 0; a <= 60; a += 12) { g2.textAlign = a === 60 ? "right" : "center"; g2.fillText(a === 60 && box.w > 500 ? "60 months" : a, px(a) + (a === 60 ? 4 : 0), box.h - 10); }
  const late = [], hits = [];
  for (const f of pool()) {
    const stop = c.stoppedAt(f, steps, target), hit = c.reachedAt(f, target) !== -1;
    if (hit) (stop === -1 ? hits : late).push([f, stop]);
    else { strand(f, 0, stop === -1 ? 60 : stop, IDLE, 1, 0.55); if (stop !== -1) strand(f, stop, 60, GONE, 1, 0.35); }
  }
  for (const [f] of hits) strand(f, 0, 60, HIT, 1, 0.4);
  for (const [f, stop] of late) { strand(f, 0, stop, IDLE, 1, 0.8); strand(f, stop, 60, MISS, 1.6, 0.95); }
  const ty = py(target);
  g2.setLineDash([6, 4]); g2.strokeStyle = SOFT; g2.lineWidth = 1.5; g2.beginPath(); g2.moveTo(box.l, ty); g2.lineTo(box.w - box.r, ty); g2.stroke(); g2.setLineDash([]);
  tag(`Target €${target}m`, box.l + 6, ty - 8, "left");
  const base = box.h - box.b;
  steps.forEach(([m, floor], i) => {
    const gx = px(m), gy = py(floor);
    g2.fillStyle = GATE; g2.fillRect(gx - 4, gy, 8, base - gy);
    g2.beginPath(); g2.arc(gx, gy, i === rule.active ? 11 : 8, 0, 7); g2.fill(); g2.lineWidth = 2; g2.strokeStyle = INK; g2.stroke();
  });
  // Labels come last and sit above the knobs when there are several gates, so no gate runs through a label.
  steps.forEach(([m, floor]) => {
    const gx = px(m), gy = py(floor), left = m > 40;
    if (steps.length > 1) tag(money(floor), gx, gy - 17, "center");
    else tag(`Month ${m}, below ${money(floor)}`, gx + (left ? -18 : 18), Math.min(gy + 5, base - 8), left ? "right" : "left");
  });
}
function tag(text, x, y, align) {
  g2.font = '600 13px Barlow, sans-serif'; g2.textAlign = align;
  g2.lineWidth = 4; g2.strokeStyle = PAPER; g2.lineJoin = "round"; g2.strokeText(text, x, y); g2.fillStyle = INK; g2.fillText(text, x, y);
}
let queued = false;
const same = (p, q) => p.length === q.length && p.every(([m, f], i) => m === q[i][0] && f === q[i][1]);
function update() {
  const r = c.replay(pool(), rule.steps, rule.target), [m, floor] = rule.steps[rule.active];
  $("#month").value = m; $("#floor").value = Math.round(100 * Math.log10(floor));
  $("#month-out").textContent = `${m} months`; $("#floor-out").textContent = money(floor);
  $("#floor").setAttribute("aria-valuetext", money(floor)); $("#month").setAttribute("aria-valuetext", `${m} months`);
  $("#n-missed").textContent = `${count(r.missed)} of ${count(r.successes)}`;
  $("#n-right").textContent = `${count(r.rightStops)} of ${count(r.failures)}`;
  $("#n-years").textContent = `${count(r.yearsSaved)} of ${count(r.yearsSpent)}`;
  const when = r.base === c.FIRST ? "on their first birthday" : `after ${r.base} months`, closed = r.open - r.reviewed - r.already;
  $("#n-review").textContent = `${plural(r.open, "launch was", "launches were")} below €${rule.target}m ${when}.` + (r.reviewed < r.open ? ` By the first review ${count(r.already)} had got there and ${count(closed)} had closed.` : "");
  $("#gates").hidden = rule.steps.length < 2;
  document.querySelectorAll("input[name=gate]").forEach((i) => { i.checked = +i.value === rule.active; });
  PRESETS.forEach(([b, steps]) => b.setAttribute("aria-pressed", same(steps, rule.steps)));
  if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; paint(); }); }
}
const nice = (v) => (v < 3 ? Math.round(v * 10) / 10 : v < 10 ? Math.round(v * 2) / 2 : Math.round(v));
/** Move the active gate. Gates keep their order in time. */
function move(month, floor) {
  const { steps, active: i } = rule, lo = i ? steps[i - 1][0] + 1 : 3, hi = i < steps.length - 1 ? steps[i + 1][0] - 1 : 48;
  rule.steps = steps.map((s, k) => (k === i ? [Math.max(lo, Math.min(hi, Math.round(month ?? s[0]))), Math.max(0.5, Math.min(rule.target, floor ?? s[1]))] : s));
  update();
}
const PRESETS = [...document.querySelectorAll("[data-rule]")].map((b) => [b, JSON.parse(b.dataset.rule)]);
PRESETS.forEach(([b, steps]) => b.addEventListener("click", () => {
  Object.assign(rule, { steps, active: 0, target: 100 });
  document.querySelector("input[name=target][value='100']").checked = true;
  update();
}));
$("#month").addEventListener("input", (e) => move(+e.target.value));
$("#floor").addEventListener("input", (e) => move(undefined, nice(10 ** (e.target.value / 100))));
$("#kind").addEventListener("change", (e) => { rule.kind = +e.target.value; update(); });
document.querySelectorAll("input[name=gate]").forEach((i) => i.addEventListener("change", () => { rule.active = +i.value; update(); }));
document.querySelectorAll("input[name=target]").forEach((i) => i.addEventListener("change", () => {
  rule.target = +i.value;
  rule.steps = rule.steps.map(([m, f]) => [m, Math.min(f, rule.target)]);
  update();
}));
let dragging = false;
const spot = (e) => { const r = field.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
const gateAt = ([x, y]) => rule.steps.findIndex(([m, f]) => Math.abs(x - px(m)) < 24 && y > py(f) - 24);
field.addEventListener("pointerdown", (e) => {
  const i = gateAt(spot(e));
  if (i === -1) return;
  dragging = true; rule.active = i; field.setPointerCapture(e.pointerId); e.preventDefault(); update();
});
field.addEventListener("pointermove", (e) => {
  const p = spot(e);
  field.style.cursor = dragging ? "grabbing" : gateAt(p) !== -1 ? "grab" : "default";
  if (dragging) move(fromX(p[0]), nice(fromY(p[1])));
});
for (const t of ["pointerup", "pointercancel"]) field.addEventListener(t, () => { dragging = false; });
field.addEventListener("touchstart", (e) => { if (gateAt(spot(e.touches[0])) !== -1) e.preventDefault(); }, { passive: false });
new ResizeObserver(() => { size(); paint(); }).observe(field.parentElement);

/* ---------- 3. Your own launch ---------- */
function yours() {
  const m = +$("#my-month").value, v = parseFloat($("#my-assets").value.replace(",", ".")), target = +$("#my-target").value, out = $("#my-out");
  $("#my-month-out").textContent = `${m} months`;
  if (!Number.isFinite(v) || v < 0) return out.replaceChildren(el("p", "note", "Enter the fund's assets in millions of euros, for example 8.5."));
  if (v >= target) return out.replaceChildren(el("p", "note", `This fund is already at its target of €${target}m.`));
  const o = c.odds(FUNDS, m, v, target), [lo, hi] = c.interval(o.hits, o.n);
  const dots = el("div", "dots"); dots.setAttribute("aria-hidden", "true");
  for (let i = 0; i < o.n; i++) dots.append(el("i", i < o.hits ? "hit" : ""));
  const even = DATA.ladder[target]?.[m];
  out.replaceChildren(
    el("p", "answer", `${o.hits} of the ${o.n} most similar launches reached €${target}m by month 60.`), dots,
    el("p", "", `They held ${money(o.low)} to ${money(o.high)} at the same age. With so few funds the true share could be anywhere from ${pct(lo)} to ${pct(hi)}.`),
    el("p", "", even ? `For even odds at this age, a launch needed about ${money(even)}.` : `At this age, no size below €${target}m gave even odds.`));
}
for (const id of ["my-month", "my-assets", "my-target"]) $(`#${id}`).addEventListener("input", yours);

newHand(DATA.seed ?? 1);
size(); update(); yours();
document.fonts?.ready.then(paint);
