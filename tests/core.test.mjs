import test from "node:test";
import assert from "node:assert/strict";
import * as c from "../public/core.js";

const flat = (n, v) => Array(n).fill(v);
const fund = (a, d = null) => ({ i: "x", n: "x", a, h: a.map(() => 100), d });
const late = fund([...flat(20, 500), ...flat(41, 6000)]);          // EUR 5m, then EUR 60m from month 20
const early = fund([...flat(5, 1000), ...flat(56, 9000)]);         // above EUR 50m from month 5
const stuck = fund(flat(61, 400));                                // EUR 4m for five years
const closed = fund(flat(31, 800), 31);                           // EUR 8m, gone after month 30
const all = [late, early, stuck, closed];

test("age at which the target is reached", () => {
  assert.equal(c.reachedAt(late, 50), 20);
  assert.equal(c.reachedAt(early, 50), 5);
  assert.equal(c.reachedAt(stuck, 50), -1);
});
test("only launches that are alive and below target come up for review", () => {
  assert.equal(c.isOpen(early, 12, 50), false);
  assert.equal(c.isOpen(late, 12, 50), true);
  assert.equal(c.isOpen(closed, 31, 50), false);
  assert.equal(c.isOpen(closed, 30, 50), true);
});
test("replay counts both mistakes", () => {
  const r = c.replay(all, [[12, 6]], 50);
  assert.deepEqual([r.open, r.reviewed, r.stopped, r.successes, r.missed, r.failures, r.rightStops], [3, 3, 2, 1, 1, 2, 1]);
  assert.equal(r.yearsSaved, 4);
  assert.equal(r.yearsSpent, 4 + 1.5);
});
test("a late review is measured on the same launches as an early one", () => {
  const r = c.replay(all, [[36, 6]], 50);
  assert.deepEqual([r.open, r.successes, r.failures, r.yearsSpent], [3, 1, 2, 5.5]);
  assert.deepEqual([r.reviewed, r.already, r.stopped, r.yearsSaved], [1, 1, 1, 2]);
});
test("several reviews stop a launch at the first bar it misses", () => {
  assert.equal(c.stoppedAt(stuck, [[12, 3], [24, 5], [36, 9]], 50), 24);
  assert.equal(c.stoppedAt(late, [[12, 3], [24, 10]], 50), -1);
});
test("a bar of zero stops nothing, a bar at the target stops everything", () => {
  assert.equal(c.replay(all, [[12, 0]], 50).stopped, 0);
  const r = c.replay(all, [[12, 50]], 50);
  assert.equal(r.stopped, r.open);
});
test("a fund exactly at the bar is kept", () => assert.equal(c.stoppedAt(stuck, [[12, 4]], 50), -1));
test("odds use the closest sizes at the same age", () => {
  const o = c.odds(all, 12, 5, 50, 1);
  assert.deepEqual([o.n, o.hits], [1, 1]);
  assert.equal(c.odds([], 12, 5, 50).n, 0);
});
test("the interval contains the share and stays inside 0 and 1", () => {
  for (const [h, n] of [[0, 50], [25, 50], [50, 50]]) {
    const [a, b] = c.interval(h, n);
    assert.ok(a >= 0 && b <= 1 && a <= h / n + 1e-9 && b >= h / n - 1e-9);
  }
});
test("the draw is repeatable, has the promised mix and only open launches", () => {
  const many = Array.from({ length: 40 }, (_, i) => (i % 2 ? { ...late, i } : { ...stuck, i }));
  const a = c.draw(many, 12, 50, 8, 3, 7), b = c.draw(many, 12, 50, 8, 3, 7);
  assert.deepEqual(a.map((f) => f.i), b.map((f) => f.i));
  assert.equal(new Set(a.map((f) => f.i)).size, 8);
  assert.equal(a.filter((f) => c.reachedAt(f, 50) !== -1).length, 3);
});
test("the tally follows the votes", () => {
  const t = c.tally([late, stuck, closed], [false, false, true], 12, 50);
  assert.deepEqual(t, { successes: 1, keptSuccesses: 1, failures: 2, stoppedFailures: 1, yearsSpent: 4 });
});
