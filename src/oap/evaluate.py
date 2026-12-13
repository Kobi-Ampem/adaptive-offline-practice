"""Student-level cross-validation shared by every model.

A model is an object with `fit(train)` and `predict(test) -> probabilities`, one per test row,
where the prediction for a row may use only that student's earlier rows. Folds split students,
never rows, so no student is in both the training and the test part of a fold.

    python -m oap.evaluate --model bkt --version clean
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
from sklearn.metrics import mean_squared_error, roc_auc_score

from .prepare import VERSIONS, load

OUT = Path(__file__).resolve().parents[2] / "experiments" / "out"
K = 5
SEED = 0


def folds(users, k: int = K, seed: int = SEED):
    """k disjoint groups of students; fold i tests on group i and trains on the rest."""
    users = np.array(sorted(set(users)))
    rng = np.random.default_rng(seed)
    rng.shuffle(users)
    groups = np.array_split(users, k)
    for i in range(k):
        train = np.concatenate([g for j, g in enumerate(groups) if j != i])
        yield set(train.tolist()), set(groups[i].tolist())


def metrics(y, p) -> dict:
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    return {"auc": float(roc_auc_score(y, p)), "rmse": float(np.sqrt(mean_squared_error(y, p))), "n": int(len(y))}


def cross_validate(make_model, df, k: int = K, seed: int = SEED) -> dict:
    per_fold = []
    for train_users, test_users in folds(df["user"], k, seed):
        train = df[df["user"].isin(train_users)]
        test = df[df["user"].isin(test_users)]
        model = make_model()
        t0 = time.perf_counter()
        model.fit(train)
        p = model.predict(test)
        m = metrics(test["correct"].to_numpy(), p)
        m["seconds"] = round(time.perf_counter() - t0, 1)
        per_fold.append(m)
    summary = {key: {"mean": float(np.mean([f[key] for f in per_fold])),
                     "sd": float(np.std([f[key] for f in per_fold], ddof=1))}
               for key in ("auc", "rmse")}
    return {"folds": per_fold, **summary}


class GlobalRate:
    """Predicts the training set's overall correct rate for every row."""

    def fit(self, train):
        self.rate = float(train["correct"].mean())

    def predict(self, test):
        return np.full(len(test), self.rate)


class SkillRate:
    """Predicts each skill's training correct rate; the overall rate for an unseen skill."""

    def fit(self, train):
        self.rate = float(train["correct"].mean())
        self.by_skill = train.groupby("skill")["correct"].mean().to_dict()

    def predict(self, test):
        return test["skill"].map(self.by_skill).fillna(self.rate).to_numpy()


MODELS = {"global": GlobalRate, "skill": SkillRate}


def register(name, factory):
    MODELS[name] = factory


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--version", choices=list(VERSIONS), default="clean")
    args = parser.parse_args(argv)
    from . import models  # noqa: F401  (registers the knowledge tracing models)

    df = load(args.version)
    result = cross_validate(MODELS[args.model], df)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{args.model}_{args.version}.json").write_text(json.dumps(result, indent=2))
    print(f"{args.model} on {args.version}: AUC {result['auc']['mean']:.4f} (sd {result['auc']['sd']:.4f}), "
          f"RMSE {result['rmse']['mean']:.4f} (sd {result['rmse']['sd']:.4f})")


if __name__ == "__main__":
    main()
