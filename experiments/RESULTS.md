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

