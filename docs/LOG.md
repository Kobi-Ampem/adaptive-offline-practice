# Engineering log

Every real bug and failed idea, as it happened: symptom, root cause, fix, lesson.

## 26 Nov 2026: a registered model was missing when the runner ran as a script

- **Symptom.** `python -m oap.evaluate --model bkt` failed with `KeyError: 'bkt'` although
  `models.py` registered BKT.
- **Root cause.** Run with `-m`, the runner is the module `__main__`. `models.py` imported
  `oap.evaluate` again as a second, separate module and registered BKT in that copy's table.
- **Fix.** The table of models lives in `models.py`, and the runner imports it from there.
- **Lesson.** A registry in a module that is also run as a script exists twice.
