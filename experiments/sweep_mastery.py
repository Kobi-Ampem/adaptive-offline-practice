"""Mastery threshold for the app, swept by simulation on each app skill's starting parameters.

    python experiments/sweep_mastery.py   # writes experiments/out/sweep_mastery.json
"""

import json
from pathlib import Path

from oap.bkt import Params
from oap.mastery import simulate

priors = json.loads((Path(__file__).resolve().parents[1] / "web" / "src" / "priors.json").read_text())
rows = []
for skill, p in priors["params"].items():
    for t in (0.80, 0.85, 0.90, 0.95, 0.98):
        r = simulate(Params(**p), t, n=5000, max_items=30, seed=0)
        rows.append({"skill": skill, **r})
        print(rows[-1])
out = Path(__file__).resolve().parent / "out"
out.mkdir(exist_ok=True)
(out / "sweep_mastery.json").write_text(json.dumps(rows, indent=1))
