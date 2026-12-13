import numpy as np
import pandas as pd

from oap.dkt import DKT


def test_dkt_uses_only_earlier_answers(toy_df):
    model = DKT(hidden=8, emb=4, epochs=2, batch=8).fit(toy_df)
    a = model.predict(toy_df)
    assert len(a) == len(toy_df)
    flipped = toy_df.copy()
    last = flipped.groupby("user").tail(1).index
    flipped.loc[last, "correct"] = 1 - flipped.loc[last, "correct"]
    assert np.allclose(model.predict(flipped), a)


def test_dkt_learns_a_student_ability_signal():
    rng = np.random.default_rng(0)
    rows = []
    for u in range(300):
        p = 0.9 if u % 2 else 0.2
        for t in range(15):
            rows.append((u, "ab"[t % 2], t, int(rng.random() < p), t))
    df = pd.DataFrame(rows, columns=["user", "skill", "problem", "correct", "order"])
    model = DKT(hidden=16, emb=8, epochs=8, batch=32, lr=1e-2).fit(df)
    p = model.predict(df)
    late = df.groupby("user").cumcount().to_numpy() >= 5
    from sklearn.metrics import roc_auc_score
    assert roc_auc_score(df["correct"][late], p[late]) > 0.85


def test_unseen_skill_gets_a_prediction(toy_df):
    model = DKT(hidden=8, emb=4, epochs=1, batch=8).fit(toy_df)
    test = toy_df.head(5).assign(skill="never-seen")
    assert np.isfinite(model.predict(test)).all()
