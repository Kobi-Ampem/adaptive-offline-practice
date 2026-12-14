import { describe, expect, it } from "vitest";
import { pCorrect, trace, update } from "../src/bkt";

const p = { prior: 0.5, learn: 0.2, guess: 0.25, slip: 0.1 };

describe("BKT", () => {
  it("matches one update worked by hand", () => {
    const post = 0.45 / 0.575; // 0.5*0.9 / (0.5*0.9 + 0.5*0.25)
    expect(update(0.5, true, p)).toBeCloseTo(post + (1 - post) * 0.2, 12);
    expect(pCorrect(0.5, p)).toBeCloseTo(0.575, 12);
  });

  it("predicts before each answer", () => {
    const out = trace([true, true, false], p);
    expect(out[0]).toBeCloseTo(pCorrect(0.5, p), 12);
    expect(out[1]).toBeGreaterThan(out[0]);
  });
});
