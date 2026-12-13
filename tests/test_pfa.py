import numpy as np
import pandas as pd

from oap.pfa import PFA, counts


def test_counts_use_only_earlier_answers_per_component_skill():
    df = pd.DataFrame({"user": [1, 1, 1, 1], "skill": ["a", "a+b", "b", "a"], "correct": [1, 0, 1, 1]})
    c = counts(df)
    a = c[c["skill"] == "a"]
    assert list(a["succ"]) == [0, 1, 1] and list(a["fail"]) == [0, 0, 1]
    b = c[c["skill"] == "b"]
    assert list(b["succ"]) == [0, 0] and list(b["fail"]) == [0, 1]


def test_counts_restart_for_each_student():
    df = pd.DataFrame({"user": [1, 1, 2], "skill": ["a", "a", "a"], "correct": [1, 1, 1]})
    assert list(counts(df)["succ"]) == [0, 1, 0]


def test_pfa_uses_only_earlier_answers(toy_df):
    model = PFA().fit(toy_df)
    a = model.predict(toy_df)
    flipped = toy_df.copy()
    last = flipped.groupby("user").tail(1).index
    flipped.loc[last, "correct"] = 1 - flipped.loc[last, "correct"]
    assert np.allclose(model.predict(flipped), a)


def test_pfa_learns_that_past_success_predicts_success():
    rng = np.random.default_rng(0)
    rows = []
    for u in range(200):
        ability = rng.random() < 0.5
        for t in range(8):
            rows.append((u, "a", int(rng.random() < (0.85 if ability else 0.25))))
    df = pd.DataFrame(rows, columns=["user", "skill", "correct"])
    model = PFA().fit(df)
    k = len(model.index)
    gamma, rho = model.model.coef_[0][k], model.model.coef_[0][2 * k]
    assert gamma > 0 > rho
