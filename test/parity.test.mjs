import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { judge } from "../docs/model.mjs";

const data = JSON.parse(readFileSync(new URL("../docs/data.json", import.meta.url)));

test("the browser reproduces every probability Python computed", () => {
  let checked = 0;
  for (const e of data.events)
    for (const r of e.reports.filter((q) => q.show)) {
      const { p } = judge(data.model, e.family, r, e.reports);
      assert.ok(Math.abs(p - r.p) < 0.002, `${e.title} at ${r.h} h: browser ${p}, Python ${r.p}`);
      checked += 1;
    }
  assert.ok(checked > 90, `only ${checked} checked`);
});

test("closer and sooner is more likely a repeat; nothing nearby is new", () => {
  const w = { h: 0, x: 0, y: 0, closed: null, what: 0 };
  const at = (x, h) => judge(data.model, "leak", { h, x, y: 0, what: 0, closed: null }, [w]).p;
  assert.ok(at(5, 1) > at(150, 1) && at(5, 1) > at(5, 400));
  assert.equal(judge(data.model, "leak", { h: 1, x: 0, y: 0, what: 0, closed: null }, []).call, "new");
});

test("no house numbers or raw record ids are published", () => {
  for (const e of data.events) for (const r of e.reports) {
    assert.deepEqual(Object.keys(r).sort(), ["closed", "h", "p", "show", "staff", "street", "what", "x", "y"]);
    assert.ok(!/^\d{2,}\s+\S/.test(r.street), r.street);
  }
});
