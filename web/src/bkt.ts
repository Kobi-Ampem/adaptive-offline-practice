// Bayesian Knowledge Tracing in the browser: the same model as oap/bkt.py, checked against it on
// shared test vectors (tests/bkt.test.ts reads vectors written by the Python side).

export interface Params {
  prior: number; // P(L0): learned before the first attempt
  learn: number; // P(T): unlearned -> learned after an attempt
  guess: number; // P(G): correct while unlearned
  slip: number; // P(S): wrong while learned
}

export function pCorrect(pLearned: number, p: Params): number {
  return pLearned * (1 - p.slip) + (1 - pLearned) * p.guess;
}

/** P(learned) after observing one answer, then one learning step. */
export function update(pLearned: number, correct: boolean, p: Params): number {
  const num = correct ? pLearned * (1 - p.slip) : pLearned * p.slip;
  const den = num + (1 - pLearned) * (correct ? p.guess : 1 - p.guess);
  const post = num / den;
  return post + (1 - post) * p.learn;
}

/** P(correct) predicted before each answer, given only the earlier answers. */
export function trace(answers: boolean[], p: Params): number[] {
  const out: number[] = [];
  let l = p.prior;
  for (const c of answers) {
    out.push(pCorrect(l, p));
    l = update(l, c, p);
  }
  return out;
}
