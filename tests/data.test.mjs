// The page's own code on the page's own data must give the numbers that the Python pipeline wrote.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as c from "../public/core.js";

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url)));
const facts = read("../data/facts.json"), { launches } = read("../public/data/launches.json");
const RULES = { one_low: [[12, 5]], two: [[12, 5], [24, 10]], rising: [[12, 5], [24, 10], [36, 20]], year2: [[24, 10]], year3_low: [[36, 10]], year3: [[36, 25]] };

test("same launches", () => assert.equal(launches.length, facts.launches));
for (const [name, steps] of Object.entries(RULES)) test(`rule ${name}`, () => {
  const r = c.replay(launches, steps, 100), f = facts.rules[name];
  assert.deepEqual([r.open, r.stopped, r.missed, r.successes, Math.round(r.yearsSaved), Math.round(r.yearsSpent)], [f.open, f.stopped, f.missed, f.successes, f.saved, f.spent]);
});
for (const [name, f] of Object.entries(facts.floors)) test(`bar at ${name}% of the target`, () => {
  const r = c.replay(launches, [[12, +name]], 100);
  assert.deepEqual([r.missed, r.rightStops, r.failures], [f.missed, f.right, f.never]);
});
test("no fund of the Deutsche Bank group is dealt in the game, but it stays in the statistics", () => {
  assert.equal(launches.filter((f) => f.x).length, facts.house.length);
});
