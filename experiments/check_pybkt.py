"""Cross-check our BKT against pyBKT (the CAHLR reference) on fold 0 of the clean data.

Both fit the same training students and predict the same test students; we compare test AUC
and the fitted parameters of the 10 skills with the most training rows.
"""

import time

import numpy as np
from pyBKT.models import Model

from oap.bkt import BKT
from oap.evaluate import folds, metrics
from oap.prepare import load

df = load("clean")
train_users, test_users = next(folds(df["user"]))
train, test = df[df["user"].isin(train_users)], df[df["user"].isin(test_users)]

t0 = time.perf_counter()
ours = BKT().fit(train)
p_ours = ours.predict(test)
t_ours = time.perf_counter() - t0

def to_pybkt(d):
    return d.rename(columns={"user": "user_id", "skill": "skill_name", "order": "order_id"})[
        ["order_id", "user_id", "skill_name", "correct"]]

t0 = time.perf_counter()
import sys
NUM_FITS = int(sys.argv[1]) if len(sys.argv) > 1 else 1
ref = Model(seed=0, num_fits=NUM_FITS)
ref.fit(data=to_pybkt(train))
pred = ref.predict(data=to_pybkt(test))
t_ref = time.perf_counter() - t0
known = test["skill"].isin(set(train["skill"]))

print(f"ours  : AUC {metrics(test['correct'], p_ours)['auc']:.4f}  ({t_ours:.0f} s)")
print(f"pyBKT ({NUM_FITS} fits): AUC {metrics(test['correct'][known.values], pred['correct_predictions'][known.values])['auc']:.4f}"
      f"  ({t_ref:.0f} s, on the {known.mean():.1%} of test rows whose skill is in training)")
print(f"ours on the same rows: AUC {metrics(test['correct'][known.values], p_ours[known.values])['auc']:.4f}")
params = ref.params()
top = train["skill"].value_counts().index[:10]
print("skill | ours prior learn guess slip | pyBKT prior learn guess slip")
for s in top:
    o = ours.params[s]
    r = params.loc[s]
    def g(name, cls="default"):
        return float(r.loc[(name, cls), "value"])
    print(f"{s} | {o.prior:.2f} {o.learn:.2f} {o.guess:.2f} {o.slip:.2f} | "
          f"{g('prior'):.2f} {g('learns'):.2f} {g('guesses'):.2f} {g('slips'):.2f}")
