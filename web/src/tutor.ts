// The adaptive part: what the app believes about each skill, and which item comes next.

import { type Params, update } from "./bkt";
import { type Item, ITEMS, SKILLS } from "./items";

export interface Progress {
  mastery: Record<string, number>; // P(learned) per skill
  seen: Record<string, number>; // times each item has been shown
}

export function freshProgress(priors: Record<string, Params>): Progress {
  const mastery: Record<string, number> = {};
  for (const s of SKILLS) mastery[s.id] = priors[s.id].prior;
  return { mastery, seen: {} };
}

/**
 * The next item: from the skill with the lowest P(learned) that is still under the mastery
 * threshold, the item shown least often (unseen first, then in item order). Null when every
 * skill is mastered.
 */
export function nextItem(progress: Progress, threshold: number, items: Item[] = ITEMS): Item | null {
  const open = SKILLS.filter((s) => progress.mastery[s.id] < threshold);
  if (open.length === 0) return null;
  const skill = open.reduce((a, b) => (progress.mastery[b.id] < progress.mastery[a.id] ? b : a));
  const pool = items.filter((i) => i.skill === skill.id);
  return pool.reduce((a, b) => ((progress.seen[b.id] ?? 0) < (progress.seen[a.id] ?? 0) ? b : a));
}

/** The new progress after an answer (the old object is not changed). */
export function record(progress: Progress, item: Item, correct: boolean, priors: Record<string, Params>): Progress {
  return {
    mastery: { ...progress.mastery, [item.skill]: update(progress.mastery[item.skill], correct, priors[item.skill]) },
    seen: { ...progress.seen, [item.id]: (progress.seen[item.id] ?? 0) + 1 },
  };
}
