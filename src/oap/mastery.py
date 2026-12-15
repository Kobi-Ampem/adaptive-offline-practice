"""How sure should the app be before it calls a skill mastered? A simulation, per skill.

Students are simulated from a skill's BKT parameters (the truth), the app runs the same BKT
on their answers, and declares mastery when P(learned) reaches the threshold. Two costs pull in
opposite directions:
- false mastery: the simulated student had not in fact learned the skill when it was declared;
- practice: answers needed before the declaration (and students never declared within the cap).
"""

import numpy as np

from .bkt import Params, update


def simulate(params: Params, threshold: float, n: int = 5000, max_items: int = 30, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    declared, false_mastery, items = 0, 0, []
    for _ in range(n):
        learned = rng.random() < params.prior
        belief = params.prior
        for k in range(1, max_items + 1):
            right = rng.random() < ((1 - params.slip) if learned else params.guess)
            belief = update(belief, right, params)
            learned = learned or rng.random() < params.learn
            if belief >= threshold:
                declared += 1
                false_mastery += not learned
                items.append(k)
                break
    return {"threshold": threshold, "declared": declared / n,
            "false_mastery": false_mastery / max(declared, 1),
            "mean_items": float(np.mean(items)) if items else None}
