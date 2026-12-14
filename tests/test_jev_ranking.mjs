import assert from "node:assert/strict";
import fs from "node:fs";
import { test } from "node:test";
import { prepareRanking, scoreRules, summarize } from "../docs/jev-ranking.mjs";

const demo = JSON.parse(fs.readFileSync(new URL("../docs/jev-data.json", import.meta.url), "utf8"));
const local = demo.cases.find(({ id }) => id === "cafe-local");
const ranking = (scores, cutoff = demo.threshold) => prepareRanking(demo.catalog, scores, cutoff);

test("a wrong catalog label explains a reproducible mismatch", () => {
  const rules = ranking(scoreRules(local.briefing, demo.catalog, demo.criteria));
  const ai = ranking(local.scores);
  assert.deepEqual(rules.filter(({ selected }) => selected).map(({ id }) => id), ["R01", "R02"]);
  assert.deepEqual(ai.filter(({ selected }) => selected).map(({ id }) => id), ["R01", "R03"]);
  assert.equal(ai.find(({ id }) => id === "R03").source, "https://example.org/referencias/r03");
  assert.equal(summarize(rules, ai).sharedTop, 2);
});

test("cutoffs select inclusively and do not reorder results", () => {
  const stricter = ranking(local.scores, 80);
  const wider = ranking(local.scores, 65);
  assert.deepEqual(stricter.map(({ id }) => id), wider.map(({ id }) => id));
  assert.equal(wider.filter(({ selected }) => selected).length, 5);
});

test("invalid, duplicate and missing IDs do not produce a ranking", () => {
  assert.throws(() => ranking([{ ...local.scores[0], id: "unknown" }]));
  assert.throws(() => ranking([local.scores[0], ...local.scores]));
  assert.throws(() => ranking(local.scores.slice(1)));
});
