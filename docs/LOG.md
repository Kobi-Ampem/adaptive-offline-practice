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

## 26 Nov 2026: BKT ran out of memory, then overflowed, on the as-released data

- **Symptom.** BKT on the as-released version was killed by the system (exit 137, 5.4 GB
  resident, the laptop into swap) after warnings "overflow encountered in divide" in the
  backward pass. The clean version had run fine.
- **Root cause, memory.** The fallback for skills unseen in training was one EM over every
  sequence of every skill at once, padded to the longest: tens of thousands of sequences by
  3,585 steps, several arrays of that size.
- **Root cause, overflow.** Skill 279 has a student with 3,585 attempts, including 630 wrong
  answers in a row after a long correct run. With guess 0.2 and slip 0.1 each wrong answer
  favours "unlearned" 8 to 1, about 10^569 over the run, past the largest float. My first fix
  (normalising the backward pass) turned that into 0 / 0: once both states are near impossible,
  plain probabilities underflow to zero. A first regression test I wrote did not reproduce the
  failure at all; the real sequence pointed to the shape that does (1,000 right, 700 wrong).
- **Fix.** The E-step runs in log space; sequences are processed in length-sorted chunks with
  a bounded padded size; the fallback for unseen skills is the median of the fitted skills. The
  new test fails on the old code and passes now. Clean-data results are unchanged (fold 0 AUC
  0.7217 before and after).
- **Lesson.** A regression test has to fail on the old code first, or it proves nothing.
  And a memory limit is a design input: check peak memory before a long run, not after.
