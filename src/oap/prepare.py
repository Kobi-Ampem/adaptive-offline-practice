"""The two versions of the data every model is run on (decision 0001).

Both return one row per item of evidence, sorted by student and then time, with columns
`user`, `skill` (a string), `problem`, `correct` (0 or 1), `order` (the original `order_id`).

- `as_released`: one row per (response, skill), as in the original file. Rows with no skill
  are dropped, since every model here needs one.
- `clean`: one row per response. A problem tagged with several skills becomes one combined
  skill ("10+277"), plain duplicates collapse, and rows with no skill are dropped.
"""

import pandas as pd

from .data import RAW

COLUMNS = ["user", "skill", "problem", "correct", "order"]


def load_raw(path=RAW) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False, encoding="latin-1",
                       usecols=["order_id", "user_id", "problem_id", "skill_id", "correct"])


def _finish(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["user", "order"], kind="stable").reset_index(drop=True)
    df["correct"] = df["correct"].astype("int8")
    return df[COLUMNS]


def as_released(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.dropna(subset=["skill_id"])
    df = df.rename(columns={"user_id": "user", "problem_id": "problem", "order_id": "order"})
    df = df.assign(skill=df["skill_id"].astype(int).astype(str))
    return _finish(df)


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.dropna(subset=["skill_id"])
    skills = (df.assign(s=df["skill_id"].astype(int))
                .groupby("order_id")["s"]
                .agg(lambda s: "+".join(str(x) for x in sorted(set(s)))))
    first = df.groupby("order_id")[["user_id", "problem_id", "correct"]].first()
    out = first.join(skills.rename("skill")).reset_index()
    out = out.rename(columns={"user_id": "user", "problem_id": "problem", "order_id": "order"})
    return _finish(out)


VERSIONS = {"as_released": as_released, "clean": clean}


def load(version: str, path=RAW) -> pd.DataFrame:
    return VERSIONS[version](load_raw(path))
