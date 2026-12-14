import { describe, expect, it } from "vitest";
import type { Params } from "../src/bkt";
import { ITEMS, SKILLS } from "../src/items";
import { freshProgress, nextItem, record } from "../src/tutor";

const P: Params = { prior: 0.3, learn: 0.1, guess: 0.2, slip: 0.1 };
const priors = Object.fromEntries(SKILLS.map((s) => [s.id, P]));

describe("tutor", () => {
  it("starts every skill at its prior", () => {
    const p = freshProgress(priors);
    for (const s of SKILLS) expect(p.mastery[s.id]).toBe(0.3);
  });

  it("picks the least mastered open skill and an unseen item", () => {
    let p = freshProgress(priors);
    p = { ...p, mastery: { ...p.mastery, percent: 0.1 } };
    const item = nextItem(p, 0.95)!;
    expect(item.skill).toBe("percent");
    p = record(p, item, false, priors);
    const again = nextItem(p, 0.95)!;
    expect(again.skill).toBe("percent");
    expect(again.id).not.toBe(item.id);
  });

  it("raises mastery on a correct answer and lowers it on a wrong one", () => {
    const p = freshProgress(priors);
    const item = ITEMS[0];
    expect(record(p, item, true, priors).mastery[item.skill]).toBeGreaterThan(0.3);
    expect(record(p, item, false, priors).mastery[item.skill]).toBeLessThan(0.3);
  });

  it("returns null once every skill is mastered, and repeats items when a skill runs out", () => {
    let p = freshProgress(priors);
    expect(nextItem({ ...p, mastery: Object.fromEntries(SKILLS.map((s) => [s.id, 0.99])) }, 0.95)).toBeNull();
    const pool = ITEMS.filter((i) => i.skill === "area");
    p = { ...p, mastery: { ...p.mastery, area: 0 } };
    for (const i of pool) p = record(p, i, false, { ...priors, area: { ...P, learn: 0 } });
    expect(nextItem(p, 0.95)!.skill).toBe("area"); // still not mastered: items come round again
  });

  it("does not change the progress it is given", () => {
    const p = freshProgress(priors);
    const copy = JSON.stringify(p);
    record(p, ITEMS[0], true, priors);
    expect(JSON.stringify(p)).toBe(copy);
  });
});
