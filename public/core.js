// Pure functions behind the page. No DOM here, so tests/core.test.mjs can run them in Node.
// A launch: { i, n, s, b, g, a: assets per month of age, h: holders per month of age, d: age when it left or null }
// Assets are stored in units of EUR 0.01m, rounded down, so every comparison with a bar stays exact. Age 0 is the first month-end with money in the fund.

export const HORIZON = 60;
export const FIRST = 12; // the first birthday, the common base for comparing rules
const PER = 100; // stored units per EUR m
const units = (millions) => Math.round(millions * PER);

export const assetsAt = (f, m) => (m < f.a.length ? f.a[m] / PER : 0);
export const holdersAt = (f, m) => (m < f.h.length ? f.h[m] : 0);

/** First age (months) at which the fund held the target size, or -1. */
export function reachedAt(f, target, upto = HORIZON) {
  const end = Math.min(f.a.length - 1, upto), aim = units(target);
  for (let m = 0; m <= end; m++) if (f.a[m] >= aim) return m;
  return -1;
}

/** Still in the register at month m and below the target until then. */
export function isOpen(f, m, target) {
  if (m >= f.a.length) return false;
  const r = reachedAt(f, target);
  return r === -1 || r > m;
}

/** Months the fund went on after the review, counted up to age 60. */
export const monthsAfter = (f, m) => Math.max(0, Math.min(f.a.length - 1, HORIZON) - m);

/** Month in which a rule stops the launch, or -1. Steps are [month, bar in EUR m], in order of month. */
export function stoppedAt(f, steps, target) {
  for (const [month, bar] of steps) if (isOpen(f, month, target) && f.a[month] < units(bar)) return month;
  return -1;
}

/**
 * Replay a rule with one or more reviews. All rules are measured on the same launches, the ones that are
 * alive and below the target on their first birthday (or at the first review, if that is earlier).
 */
export function replay(launches, steps, target) {
  const first = steps[0][0], base = Math.min(FIRST, first);
  const r = { base, open: 0, reviewed: 0, already: 0, stopped: 0, successes: 0, missed: 0, failures: 0, rightStops: 0, yearsSaved: 0, yearsSpent: 0 };
  for (const f of launches) {
    if (!isOpen(f, base, target)) continue;
    r.open++;
    const got = reachedAt(f, target), stop = stoppedAt(f, steps, target);
    if (isOpen(f, first, target)) r.reviewed++;
    else if (got !== -1 && got <= first) r.already++;
    if (stop !== -1) r.stopped++;
    if (got !== -1) { r.successes++; if (stop !== -1) r.missed++; continue; }
    r.failures++;
    r.yearsSpent += monthsAfter(f, base) / 12;
    if (stop !== -1) { r.rightStops++; r.yearsSaved += monthsAfter(f, stop) / 12; }
  }
  return r;
}

const SMALL = 0.05; // EUR m, keeps the logarithm finite for almost empty funds

/** The k launches closest in size (as a ratio) at the same age, and how many got to the target later. */
export function odds(launches, month, assets, target, k = 50) {
  const x = Math.log(Math.max(assets, SMALL));
  const near = launches
    .filter((f) => isOpen(f, month, target))
    .map((f) => ({ f, gap: Math.abs(Math.log(Math.max(assetsAt(f, month), SMALL)) - x) }))
    .sort((p, q) => p.gap - q.gap)
    .slice(0, k);
  const hits = near.filter(({ f }) => reachedAt(f, target) !== -1).length;
  const sizes = near.map(({ f }) => assetsAt(f, month)).sort((p, q) => p - q);
  return { n: near.length, hits, low: sizes[0] ?? 0, high: sizes[sizes.length - 1] ?? 0, funds: near.map(({ f }) => f) };
}

/** 90% Wilson interval for hits out of n. */
export function interval(hits, n, z = 1.645) {
  if (!n) return [0, 1];
  const p = hits / n, d = 1 + (z * z) / n;
  const mid = (p + (z * z) / (2 * n)) / d;
  const half = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [Math.max(0, mid - half), Math.min(1, mid + half)];
}

/** Small seeded generator, so a draw can be repeated. */
export function random(seed) {
  let t = seed >>> 0;
  return () => {
    t = (t + 0x6d2b79f5) >>> 0;
    let x = Math.imul(t ^ (t >>> 15), 1 | t);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

/** Draw a hand for the committee: `wins` launches that got there and the rest that did not, shuffled. */
export function draw(launches, month, target, size, wins, seed) {
  const rnd = random(seed);
  const shuffle = (list) => {
    const a = list.slice();
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
    return a;
  };
  const open = launches.filter((f) => isOpen(f, month, target));
  const yes = shuffle(open.filter((f) => reachedAt(f, target) !== -1)).slice(0, wins);
  const no = shuffle(open.filter((f) => reachedAt(f, target) === -1)).slice(0, size - yes.length);
  return shuffle([...yes, ...no]);
}

/** Result of a set of keep or stop votes on drawn launches. */
export function tally(funds, stops, month, target) {
  const r = { successes: 0, keptSuccesses: 0, failures: 0, stoppedFailures: 0, yearsSpent: 0 };
  funds.forEach((f, i) => {
    if (reachedAt(f, target) !== -1) { r.successes++; if (!stops[i]) r.keptSuccesses++; }
    else { r.failures++; if (stops[i]) r.stoppedFailures++; else r.yearsSpent += monthsAfter(f, month) / 12; }
  });
  return r;
}
