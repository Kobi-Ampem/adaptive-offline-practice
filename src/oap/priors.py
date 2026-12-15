"""Starting BKT parameters for the app, and shared test vectors for the browser BKT.

Each app skill is matched to one ASSISTments skill of the same topic (scripts/make_items.py).
Its BKT parameters are fitted on every student in the clean data, with the guess and slip cap
chosen in experiments/RESULTS.md. They are a starting point only: nothing here shows they hold
for Ghanaian students.

    python -m oap.priors --threshold 0.95
"""

import argparse
import json
from pathlib import Path

from .bkt import BKT, trace
from .prepare import load

WEB = Path(__file__).resolve().parents[2] / "web"
ITEMS = WEB / "src" / "items.json"
SEQUENCES = [[1, 1, 1], [0, 0, 0], [0, 1, 0, 1, 1], [1, 0, 1, 1, 0, 1, 1]]


def build(cap: float, threshold: float) -> dict:
    skills = json.loads(ITEMS.read_text())["skills"]
    df = load("clean")
    wanted = {s["assistments"] for s in skills}
    model = BKT(max_guess=cap, max_slip=cap).fit(df[df["skill"].isin(wanted)])
    params = {}
    for s in skills:
        p = model.params[s["assistments"]]
        params[s["id"]] = {k: round(v, 6) for k, v in vars(p).items()}
    return {"threshold": threshold, "cap": cap,
            "source": "BKT fitted on the clean ASSISTments 2009 skill-builder data (oap.priors)",
            "assistments_rows": {s["id"]: int((df["skill"] == s["assistments"]).sum()) for s in skills},
            "params": params}


def vectors(priors: dict) -> list:
    from .bkt import Params

    out = []
    for skill, p in priors["params"].items():
        for seq in SEQUENCES:
            out.append({"skill": skill, "answers": seq, "predictions": trace(seq, Params(**p)).tolist()})
    return out


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--cap", type=float, default=0.3)
    parser.add_argument("--threshold", type=float, default=0.95)
    args = parser.parse_args(argv)
    priors = build(args.cap, args.threshold)
    (WEB / "src" / "priors.json").write_text(json.dumps(priors, indent=1) + "\n")
    (WEB / "tests" / "vectors.json").write_text(json.dumps(vectors(priors)) + "\n")
    for k, v in priors["params"].items():
        print(k, v)


if __name__ == "__main__":
    main()
