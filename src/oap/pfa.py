"""Performance Factors Analysis: logistic regression on a student's past successes and failures.

For a response on skills K (one skill, or several for a combined skill such as "10+277"):

    logit P(correct) = sum over k in K of  beta_k + gamma_k * f(successes_k) + rho_k * f(failures_k)

where successes_k and failures_k count that student's earlier answers on skill k, and f is
log(1 + n) or the raw count. Unlike BKT, a multi-skill response credits every one of its skills.
Counts use strictly earlier rows only, so a response never sees itself or its future.
"""

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.linear_model import LogisticRegression


def counts(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (response, component skill) with prior successes and failures.
    df must be sorted by user, then time (as oap.prepare returns it)."""
    long = df[["user", "skill", "correct"]].reset_index(names="row")
    long = long.assign(skill=long["skill"].str.split("+")).explode("skill")
    g = long.groupby(["user", "skill"], sort=False)["correct"]
    long["succ"] = g.cumsum() - long["correct"]
    long["fail"] = g.cumcount() - long["succ"]
    return long


class PFA:
    def __init__(self, C: float = 1.0, transform: str = "log"):
        self.C, self.transform = C, transform

    def _f(self, x):
        return np.log1p(x) if self.transform == "log" else x.astype(float)

    def _design(self, df):
        long = counts(df)
        col = long["skill"].map(self.index)
        known = col.notna().to_numpy()
        long, col = long[known], col[known].astype(int).to_numpy()
        rows = long["row"].to_numpy()
        k = len(self.index)
        data = np.concatenate([np.ones(len(rows)), self._f(long["succ"].to_numpy()), self._f(long["fail"].to_numpy())])
        r = np.concatenate([rows, rows, rows])
        c = np.concatenate([col, col + k, col + 2 * k])
        return sparse.csr_matrix((data, (r, c)), shape=(len(df), 3 * k))

    def fit(self, train):
        train = train.reset_index(drop=True)
        skills = sorted({s for ks in train["skill"].unique() for s in ks.split("+")})
        self.index = {s: i for i, s in enumerate(skills)}
        self.model = LogisticRegression(C=self.C, max_iter=1000)
        self.model.fit(self._design(train), train["correct"].to_numpy())
        return self

    def predict(self, test):
        return self.model.predict_proba(self._design(test.reset_index(drop=True)))[:, 1]
