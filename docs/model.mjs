// The same calculation as src/features.py, for the browser. test/parity.test.mjs checks they agree.
const REACH = 300;
const WINDOW = 720;

export function nearby(report, earlier) {
  return earlier.filter((q) => q.h <= report.h && q !== report && report.h - q.h <= WINDOW &&
    Math.hypot(report.x - q.x, report.y - q.y) <= REACH);
}

export function facts(report, candidates) {
  if (!candidates.length) return { f: [1, 0, 0, 0, 0, 0, 0, 0, 0, 0], best: null };
  let best = null;
  let d24 = 0, d7 = 0, far24 = 0;
  for (const q of candidates) {
    const metres = Math.hypot(report.x - q.x, report.y - q.y);
    const hours = report.h - q.h;
    const open = q.closed === null || q.closed > report.h;
    const cost = Math.log1p(metres / 10) + 0.5 * Math.log1p(hours / 24) + (open ? 0 : 0.7);
    if (!best || cost < best.cost) best = { cost, report: q, metres, hours, open };
    if (metres <= 100) {
      d24 += hours <= 24;
      d7 += hours <= 168;
    }
    far24 += hours <= 24;
  }
  const ld = Math.log1p(best.metres / 10);
  const lh = Math.log1p(best.hours);
  return {
    f: [0, ld, lh, +(best.metres < 1), +(best.report.what === report.what), +best.open,
      Math.log1p(d24), Math.log1p(d7), Math.log1p(far24), ld * lh],
    best, d24, d7,
  };
}

export function chance(weights, f) {
  let z = weights[0];
  for (let i = 0; i < f.length; i++) z += weights[i + 1] * f[i];
  return 1 / (1 + Math.exp(-z));
}

export function judge(model, family, report, earlier) {
  const seen = facts(report, nearby(report, earlier));
  const p = chance(model.weights[family], seen.f);
  const call = p >= model.cuts.careful ? "known" : p >= model.cuts.balanced ? "ask" : "new";
  return { ...seen, p, call };
}
