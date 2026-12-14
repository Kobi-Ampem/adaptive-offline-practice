import { describe, expect, it } from "vitest";
import { ITEMS, SKILLS, isCorrect, parseNumber } from "../src/items";

describe("items", () => {
  it("has 10 items for each of 6 skills, with unique ids", () => {
    expect(SKILLS).toHaveLength(6);
    for (const s of SKILLS) expect(ITEMS.filter((i) => i.skill === s.id)).toHaveLength(10);
    expect(new Set(ITEMS.map((i) => i.id)).size).toBe(60);
  });

  it("every stored answer parses as a number", () => {
    for (const i of ITEMS) expect(parseNumber(i.answer), i.id).not.toBeNull();
  });
});

describe("answer checking", () => {
  const frac = { id: "f", skill: "fractions", kind: "fraction" as const, prompt: "", answer: "1/2" };
  const num = { id: "n", skill: "integers", kind: "number" as const, prompt: "", answer: "-6" };

  it("accepts equivalent fractions and decimals", () => {
    for (const g of ["1/2", "2/4", " 3 / 6 ", "0.5", ".5"]) expect(isCorrect(frac, g), g).toBe(true);
  });

  it("rejects wrong or unreadable answers", () => {
    for (const g of ["1/3", "", "half", "1/0", "0.55"]) expect(isCorrect(frac, g), g).toBe(false);
  });

  it("handles negative numbers, including a typed minus sign", () => {
    expect(isCorrect(num, "-6")).toBe(true);
    expect(isCorrect(num, "−6")).toBe(true);
    expect(isCorrect(num, "6")).toBe(false);
    expect(isCorrect(num, "-6.0")).toBe(true);
  });
});
