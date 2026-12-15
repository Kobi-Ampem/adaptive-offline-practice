# Experiment results

Every run with its settings and results, failures included.

## 2026-11-26: profile of the original release

- **Command.** Read `data/assistments_2009_skill_builder.csv` with pandas (encoding latin-1).
- **File.** SHA-256 `f22e3fb7...dbdc`, 83.2 MB, from CAHLR/pyBKT-examples.

| count | value |
|---|---|
| rows | 525,534 |
| distinct responses (`order_id`) | 346,860 |
| students | 4,217 |
| problems | 26,688 |
| skills | 123 |
| rows with no skill | 66,326 |
| rows from scaffolding sub-questions (`original` = 0) | 76,314 |
| correct rate over rows | 0.679 |
| correct rate over distinct responses | 0.645 |
| exact duplicate rows | 0 |

Responses that appear in more than one row: 50,236, covering 228,910 rows.
By number of distinct skills on those responses: 0: 21, 1: 3,178, 2: 40,857, 3: 4,501, 4: 1,679.

**Reading.** About a third of the rows are copies of another row's answer under a second,
third or fourth skill. A model that sees one copy in its history and predicts the other is
predicting an answer it has already been shown, and that is the effect the clean version removes.
Duplicated responses are also more often correct (0.679 over rows against 0.645 over
responses), so the duplicates shift the base rate too. 3,178 responses repeat under the same
single skill: plain duplicates, not multi-skill copies.


## 2026-11-26: the two data versions, and baselines

- **Versions** (`oap.prepare`). *as released*: 459,208 rows (one per response and skill),
  4,163 students, 123 skills, correct rate 0.690. *clean*: 283,105 responses, 4,163 students,
  149 skills (123 single plus 26 combinations; 47,037 responses are multi-skill), correct rate
  0.658. Median 20 responses per student, maximum 1,061.
- **Protocol.** Five folds split by student, seed 0, same folds for every model.
- **Command.** `python -m oap.evaluate --model <global|skill> --version <clean|as_released>`.

| model | clean AUC | clean RMSE | as released AUC | as released RMSE |
|---|---|---|---|---|
| overall correct rate | 0.5000 | 0.4743 | 0.5000 | 0.4631 |
| per-skill correct rate | 0.6289 (sd 0.0060) | 0.4623 | 0.6435 (sd 0.0137) | 0.4493 |

Even a model with no memory of the student scores higher on the as-released version, because
the copies are more often correct and the per-skill rates shift with them. Every later model is
compared against the per-skill rate.

## 2026-11-26: our BKT against pyBKT, fold 0 of the clean data

- **Commands.** `experiments/check_pybkt.py [restarts]` and `experiments/check_pybkt_forward.py`.
- **Environment.** pyBKT 1.4.3 fails on import with scikit-learn 1.9 and fits wrongly with
  NumPy 2, so the check runs in a separate environment: scikit-learn 1.5.2, NumPy 1.26.4,
  SciPy below 1.14 (see docs/LOG.md).

| run | test AUC | fit and predict time |
|---|---|---|
| ours, guess and slip capped at 0.3 | 0.7217 | 89 s |
| ours, uncapped | 0.7252 | |
| pyBKT, 1 random start | 0.6890 | 276 s |
| pyBKT, 5 random starts | 0.6900 | 1,403 s |
| **our forward pass with pyBKT's fitted parameters** | **0.7235** | |

Fitted parameters, ours uncapped against pyBKT, on the 10 skills with most rows: equal to two
decimals where both reach the same optimum (for example skill 311: 0.61, 0.03, 0.34, 0.22 in
both; skill 279: 0.89, 0.06, 0.28, 0.13 in both). With our cap at 0.3, the skills whose
unconstrained guess is above 0.3 differ, as expected.

**Reading.** The fitting agrees. The AUC gap is in prediction: run through our forward
pass, pyBKT's own parameters score 0.7235, while pyBKT's predictions on the same rows, in the
same order, score 0.6890. More restarts do not close it. Why pyBKT's prediction step scores
lower here is not established. Unconstrained, pyBKT left 56 parameters at 0 or 1 on 49 skills
(22 guess, 21 learn, 7 prior, 6 slip), which is one reason to cap guess and slip.

## 2026-11-26: BKT guess and slip cap, swept

- **Command.** `python experiments/sweeps.py bkt_caps clean` (five folds per cap, then one fit on
  all students to inspect the parameters). Run before the log-space fix; clean-data results are
  unchanged by it (fold 0 AUC 0.7217 both ways).

| cap on guess and slip | AUC | RMSE | skills at the cap | guess above 0.5 | flipped (guess > 1 - slip) |
|---|---|---|---|---|---|
| 0.2 | 0.7145 (sd 0.0061) | 0.4417 | 115 of 149 | 0 | 0 |
| 0.3 | 0.7196 (sd 0.0058) | 0.4387 | 83 of 149 | 0 | 0 |
| 0.4 | 0.7215 (sd 0.0056) | 0.4383 | 33 of 149 | 0 | 0 |
| 0.5 | 0.7216 (sd 0.0056) | 0.4383 | 16 of 149 | 0 | 0 |
| none (0.999) | 0.7216 (sd 0.0058) | 0.4383 | 4 of 149 | 12 | 1 |

**Choice: 0.4.** AUC stops improving at 0.4 (0.7215 against 0.7216 uncapped, well inside
one standard deviation of the folds), and at 0.4 no skill has a guess above 0.5 or a flipped
solution. Uncapped, 12 skills say an unlearned student guesses right more than half the time
and one says unlearned students do better than learned ones: fine for prediction, meaningless
as a mastery estimate, which is what the app shows. 0.3, the first value I used, costs 0.002 AUC.
