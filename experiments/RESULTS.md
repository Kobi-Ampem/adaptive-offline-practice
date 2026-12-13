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
