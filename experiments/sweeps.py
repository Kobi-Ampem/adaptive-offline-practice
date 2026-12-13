"""Sweeps that justify the models' settings. Each writes experiments/out/sweep_<name>.json.

    python experiments/sweeps.py bkt_caps    # guess and slip caps, 5 folds, clean data
    python experiments/sweeps.py pfa         # C and count transform, on validation students
    python experiments/sweeps.py dkt         # hidden size, on validation students

Settings that are not caps are chosen on validation students taken out of fold 0's training
students, never on any test fold.
"""

import json
import sys
from pathlib import Path

import numpy as np

from oap.bkt import BKT, sequences
from oap.evaluate import cross_validate, folds, metrics
from oap.prepare import load

OUT = Path(__file__).resolve().parent / "out"


def validation_split(df, frac=0.2, seed=1):
    train_users, _ = next(folds(df["user"]))
    users = np.array(sorted(train_users))
    np.random.default_rng(seed).shuffle(users)
    val = set(users[:int(len(users) * frac)].tolist())
    inner = df[df["user"].isin(set(users.tolist()) - val)]
    return inner, df[df["user"].isin(val)]


def bkt_caps(df):
    rows = []
    for cap in (0.2, 0.3, 0.4, 0.5, 0.999):
        cv = cross_validate(lambda: BKT(max_guess=cap, max_slip=cap), df)
        full = BKT(max_guess=cap, max_slip=cap).fit(df)
        ps = list(full.params.values())
        rows.append({"cap": cap, "auc": cv["auc"], "rmse": cv["rmse"],
                     "skills": len(ps),
                     "guess_over_half": sum(p.guess > 0.5 for p in ps),
                     "flipped": sum(p.guess > 1 - p.slip for p in ps),  # unlearned does better than learned
                     "at_cap": sum(p.guess >= cap - 1e-6 or p.slip >= cap - 1e-6 for p in ps)})
        print(rows[-1], flush=True)
    return rows


def pfa(df):
    from oap.pfa import PFA

    inner, val = validation_split(df)
    rows = []
    for transform in ("log", "raw"):
        for C in (0.01, 0.1, 1.0, 10.0):
            m = PFA(C=C, transform=transform).fit(inner)
            rows.append({"transform": transform, "C": C, **metrics(val["correct"], m.predict(val))})
            print(rows[-1], flush=True)
    return rows


def dkt(df):
    from oap.dkt import DKT

    inner, val = validation_split(df)
    rows = []
    for hidden in (50, 100, 200):
        m = DKT(hidden=hidden, epochs=15).fit(inner)
        rows.append({"hidden": hidden, "best_epoch": m.best_epoch, "history": m.history,
                     **metrics(val["correct"], m.predict(val))})
        print({k: v for k, v in rows[-1].items() if k != "history"}, flush=True)
    return rows


if __name__ == "__main__":
    name = sys.argv[1]
    version = sys.argv[2] if len(sys.argv) > 2 else "clean"
    result = {"bkt_caps": bkt_caps, "pfa": pfa, "dkt": dkt}[name](load(version))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"sweep_{name}_{version}.json").write_text(json.dumps(result, indent=2))
