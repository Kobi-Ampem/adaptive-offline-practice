"""Same parameters, two forward passes: pyBKT's own prediction against ours, on fold 0 of the clean data."""

import numpy as np
from pyBKT.models import Model
from oap.bkt import BKT, Params
from oap.evaluate import folds, metrics
from oap.prepare import load
df = load("clean")
tr_u, te_u = next(folds(df["user"]))
train, test = df[df["user"].isin(tr_u)], df[df["user"].isin(te_u)]
cols = lambda d: d.rename(columns={"user": "user_id", "skill": "skill_name", "order": "order_id"})[["order_id", "user_id", "skill_name", "correct"]]
ref = Model(seed=0, num_fits=1); ref.fit(data=cols(train))
pred = ref.predict(data=cols(test))
print("same row order as test:", (pred["order_id"].to_numpy() == test["order"].to_numpy()).mean())
print("same correct column:", (pred["correct"].to_numpy() == test["correct"].to_numpy()).mean())
# Our predictions using pyBKT's own fitted parameters:
P = ref.params()
ours = BKT(); ours.params = {}
for s in train["skill"].unique():
    g = lambda n: float(P.loc[(s, n, "default"), "value"])
    c = lambda v: min(max(v, 1e-6), 1 - 1e-6)
    ours.params[s] = Params(c(g("prior")), c(g("learns")), c(g("guesses")), c(g("slips")))
ours.default = Params()
p = ours.predict(test)
print("our forward pass with pyBKT parameters: AUC", round(metrics(test["correct"], p)["auc"], 4))
print("pyBKT predictions aligned by order_id: AUC", round(metrics(test["correct"], pred.set_index("order_id").loc[test["order"], "correct_predictions"].to_numpy())["auc"], 4))
vals = P.reset_index()
ext = vals[(vals["param"].isin(["prior", "learns", "guesses", "slips"])) & ((vals["value"] < 1e-3) | (vals["value"] > 1 - 1e-3))]
print("pyBKT parameters at 0 or 1:", len(ext), "on", ext["skill"].nunique(), "skills;", ext["param"].value_counts().to_dict())
print("NaN pyBKT predictions:", int(pred["correct_predictions"].isna().sum()))
