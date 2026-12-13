import numpy as np
import pandas as pd

from oap.prepare import as_released, clean

# Student 1 answers order 10 (tagged with skills 5 and 7), order 11 (skill 5, repeated as a plain
# duplicate) and order 12 (no skill). Student 2 answers order 9.
RAW = pd.DataFrame({
    "order_id": [11, 10, 10, 11, 12, 9],
    "user_id": [1, 1, 1, 1, 1, 2],
    "problem_id": [101, 100, 100, 101, 102, 100],
    "skill_id": [5.0, 7.0, 5.0, 5.0, np.nan, 5.0],
    "correct": [0, 1, 1, 0, 1, 1],
})


def test_as_released_keeps_one_row_per_response_and_skill():
    df = as_released(RAW)
    assert list(df["order"]) == [10, 10, 11, 11, 9]
    assert sorted(df[df["order"] == 10]["skill"]) == ["5", "7"]


def test_clean_keeps_one_row_per_response_with_combined_skills():
    df = clean(RAW)
    assert list(df["order"]) == [10, 11, 9]           # sorted by student, then time
    assert list(df["skill"]) == ["5+7", "5", "5"]
    assert list(df["correct"]) == [1, 0, 1]


def test_no_skill_rows_are_dropped_in_both():
    assert 12 not in set(as_released(RAW)["order"]) | set(clean(RAW)["order"])
