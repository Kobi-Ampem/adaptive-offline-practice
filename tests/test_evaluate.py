import numpy as np
import pandas as pd

from oap.evaluate import GlobalRate, SkillRate, cross_validate, folds, metrics


def test_folds_split_students_into_disjoint_groups_covering_everyone():
    users = list(range(103))
    seen = set()
    for train, test in folds(users, k=5, seed=1):
        assert not train & test
        assert train | test == set(users)
        seen |= test
    assert seen == set(users)


def test_folds_are_reproducible():
    assert [t for _, t in folds(range(50), seed=3)] == [t for _, t in folds(range(50), seed=3)]


def test_metrics_on_perfect_and_constant_predictions():
    y = np.array([0, 1, 1, 0])
    assert metrics(y, y)["auc"] == 1.0 and metrics(y, y)["rmse"] < 1e-5
    assert metrics(y, [0.5] * 4)["rmse"] == 0.5


def toy(n_users=40, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for u in range(n_users):
        for t in range(10):
            skill = "easy" if t % 2 else "hard"
            rows.append((u, skill, t, int(rng.random() < (0.9 if skill == "easy" else 0.2)), u * 100 + t))
    return pd.DataFrame(rows, columns=["user", "skill", "problem", "correct", "order"])


def test_skill_rate_beats_global_rate_on_skills_that_differ():
    df = toy()
    assert cross_validate(SkillRate, df)["auc"]["mean"] > 0.8
    assert abs(cross_validate(GlobalRate, df)["auc"]["mean"] - 0.5) < 1e-9
