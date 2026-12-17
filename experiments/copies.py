"""Where does the as-released gain come from? Fold 0 of the as-released data, test rows split
into the first row of each response and its later copies (the same answer under another skill).

    python experiments/copies.py
"""

import json
from pathlib import Path

import numpy as np

from oap.evaluate import folds, metrics
from oap.models import MODELS
from oap.prepare import load

df = load("as_released")
train_users, test_users = next(folds(df["user"]))
train, test = df[df["user"].isin(train_users)], df[df["user"].isin(test_users)]
copy = test.duplicated("order").to_numpy()  # rows after the first with the same response id
y = test["correct"].to_numpy()
out = {"rows": len(test), "copies": int(copy.sum())}
for name in ("bkt", "pfa", "dkt"):
    p = MODELS[name]().fit(train).predict(test)
    out[name] = {"all": metrics(y, p)["auc"], "first rows": metrics(y[~copy], p[~copy])["auc"],
                 "copies": metrics(y[copy], p[copy])["auc"]}
    print(name, {k: round(v, 4) for k, v in out[name].items()}, flush=True)
(Path(__file__).resolve().parent / "out" / "copies.json").write_text(json.dumps(out, indent=2))
