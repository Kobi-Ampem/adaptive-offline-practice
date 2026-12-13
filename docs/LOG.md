# Engineering log

Every real bug and failed idea, as it happened: symptom, root cause, fix, lesson.

## 26 Nov 2026: a registered model was missing when the runner ran as a script

- **Symptom.** `python -m oap.evaluate --model bkt` failed with `KeyError: 'bkt'` although
  `models.py` registered BKT.
- **Root cause.** Run with `-m`, the runner is the module `__main__`. `models.py` imported
  `oap.evaluate` again as a second, separate module and registered BKT in that copy's table.
- **Fix.** The table of models lives in `models.py`, and the runner imports it from there.
- **Lesson.** A registry in a module that is also run as a script exists twice.

## 26 Nov 2026: pyBKT does not run with current scikit-learn or NumPy

- **Symptom.** `import pyBKT.models` failed inside scikit-learn's `log_loss` ("'list' object has
  no attribute 'dtype'"); after pinning scikit-learn, fitting failed in `EM_fit` with "setting an
  array element with a sequence", then SciPy failed on `np.long`.
- **Root cause.** pyBKT 1.4.3 calls scikit-learn metrics with plain lists at import, which
  scikit-learn 1.9 rejects, and its pure-Python EM relies on NumPy 1 behaviour.
- **Fix.** The cross-check runs in its own environment (scikit-learn 1.5.2, NumPy 1.26.4, SciPy
  below 1.14). The project itself does not depend on pyBKT.
- **Lesson.** A reference implementation is only a reference in the environment it was written for.
