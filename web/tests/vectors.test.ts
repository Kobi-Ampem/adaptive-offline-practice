// The browser BKT must give the same predictions as the Python BKT (oap.bkt) with the app's
// own starting parameters. tests/vectors.json is written by `python -m oap.priors`.
import { describe, expect, it } from "vitest";
import { trace } from "../src/bkt";
import priors from "../src/priors.json";
import vectors from "./vectors.json";

describe("browser BKT against Python BKT", () => {
  it("has vectors for every app skill", () => {
    expect(new Set(vectors.map((v) => v.skill))).toEqual(new Set(Object.keys(priors.params)));
  });

  it("matches every prediction to 12 decimal places", () => {
    for (const v of vectors) {
      const p = (priors.params as Record<string, { prior: number; learn: number; guess: number; slip: number }>)[v.skill];
      const ours = trace(v.answers.map(Boolean), p);
      ours.forEach((x, i) => expect(x).toBeCloseTo(v.predictions[i], 12));
    }
  });
});
