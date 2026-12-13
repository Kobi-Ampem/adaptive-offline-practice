import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def toy_df():
    rng = np.random.default_rng(0)
    rows = []
    for u in range(30):
        for t in range(12):
            skill = ["a", "b", "c"][t % 3]
            rows.append((u, skill, t, int(rng.random() < 0.3 + 0.05 * t), u * 100 + t))
    return pd.DataFrame(rows, columns=["user", "skill", "problem", "correct", "order"])
