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

## 2026-11-26: the app's starting parameters, and the mastery threshold

- **Command.** `python -m oap.priors --cap 0.4 --threshold 0.95`, then
  `python experiments/sweep_mastery.py`.
- **Starting parameters** (BKT on every student in the clean data, cap 0.4), each from the
  ASSISTments skill matched to the app skill:

| app skill | ASSISTments skill | responses | prior | learn | guess | slip |
|---|---|---|---|---|---|---|
| integers | 277 Addition and Subtraction Integers | 12,741 | 0.704 | 0.009 | 0.367 | 0.199 |
| fractions | 280 Addition and Subtraction Fractions | 11,334 | 0.756 | 0.087 | 0.113 | 0.195 |
| percent | 70 Percent Of | 4,263 | 0.645 | 0.247 | 0.023 | 0.244 |
| proportion | 79 Proportion | 8,068 | 0.535 | 0.036 | 0.400 | 0.148 |
| equations | 311 Equation Solving Two or Fewer Steps | 24,253 | 0.617 | 0.028 | 0.348 | 0.228 |
| area | 296 Area Rectangle | 495 | 0.906 | 0.393 | 0.399 | 0.100 |

Area Rectangle has only 495 single-skill responses in the clean version: most of its rows were
tagged together with another skill. Its parameters are the weakest here. The priors are high
(0.54 to 0.91) because ASSISTments students practised topics already taught in class.

- **Mastery threshold**, simulated: 5,000 students per skill drawn from these parameters, the
  app's BKT declares mastery when P(learned) reaches the threshold, at most 30 answers.
  False mastery: the simulated student had not learned the skill when it was declared.

| threshold | false mastery, mean of skills | worst skill | answers to mastery, mean | declared within 30 answers, worst skill |
|---|---|---|---|---|
| 0.80 | 9.2% | 15.3% | 3.7 | 86.3% |
| 0.85 | 7.6% | 12.8% | 4.0 | 82.5% |
| 0.90 | 5.3% | 7.6% | 4.7 | 80.4% |
| **0.95** | **3.3%** | **4.0%** | **5.5** | 77.0% |
| 0.98 | 1.2% | 1.7% | 7.0 | 76.0% |

**Choice: 0.95.** Every skill stays at or under 4% false mastery for under six answers on
average; 0.98 needs 1.4 more answers per skill to remove most of the rest. About one simulated
student in five is never declared within 30 answers: with learn rates as low as 0.009
(integers), a student who has not learned the skill is unlikely to learn it from practice
alone. That is the case the teacher view is for. With area's prior of 0.91, one right answer is
enough to declare it; a reason to refit on the app's own data as soon as there is some.

## 2026-11-26: BKT and PFA on both versions

- **Commands.** `python -m oap.evaluate --model <bkt|pfa> --version <clean|as_released>`, each
  under a 2.5 GB memory limit (`systemd-run --user --scope -p MemoryMax=2500M`).
- **Settings.** BKT: EM per skill, guess and slip capped at 0.4 (swept above), median
  parameters for a skill unseen in training. PFA: log(1 + count) features, C = 1.

PFA sweep on validation students (20% of fold 0's training students, never a test fold):

| counts | C = 0.01 | C = 0.1 | C = 1 | C = 10 |
|---|---|---|---|---|
| log(1 + n) | 0.7183 | 0.7224 | **0.7237** | 0.7239 |
| raw n | 0.7056 | 0.7073 | 0.7074 | 0.7073 |

Log counts are worth 0.016 AUC; C between 1 and 10 changes the fourth decimal, so the
default C = 1 is kept.

| model | clean AUC | clean RMSE | as released AUC | as released RMSE | peak memory | time (5 folds) |
|---|---|---|---|---|---|---|
| per-skill rate | 0.6289 | 0.4623 | 0.6435 | 0.4493 | | |
| BKT | **0.7215** (sd 0.0056) | 0.4383 | 0.7647 (sd 0.0206) | 0.4120 | 388 MB | 64 s, 92 s |
| PFA | **0.7212** (sd 0.0049) | 0.4385 | 0.7748 (sd 0.0150) | 0.4101 | 388 MB | 9 s, 10 s |

**Reading.** On the clean data BKT and PFA are level (0.7215 against 0.7212, well inside one
fold standard deviation). On the as-released data both look better, by 0.043 (BKT) and 0.054
(PFA) AUC, and their spread across folds triples. That gain comes from duplicates, not from
learning: a multi-skill answer appears once per skill, and the second copy is predicted from a
history that already contains the first. PFA gains most because it credits every skill of a
response and so sees the copies in its counts. The log-space BKT fix made BKT about seven times
faster (64 s against about 7 minutes before) because chunks sorted by length pad far less.

## 2026-11-26: DKT hidden size, swept

- **Command.** `python experiments/sweeps.py dkt clean`: hidden sizes 50, 100 and 200, up to 15
  epochs, Adam 1e-3, batch 64, windows of 200 answers, embedding 64, dropout 0.2. Inside each fit
  10% of the training students are held out to pick the best epoch; the AUC below is on a
  separate 20% of fold 0's training students. Whole sweep: 157 s, peak memory 704 MB.

| hidden | best epoch (of 15) | validation AUC | RMSE |
|---|---|---|---|
| 50 | 13 | 0.7522 | 0.4317 |
| **100** | 15 | **0.7558** | 0.4301 |
| 200 | 9 | 0.7547 | 0.4299 |

Epoch-choice AUC by epoch: hidden 100 levels off at about 0.765 from epoch 8 (0.7647, 0.7654,
0.7653, 0.7655, 0.7658, ...); hidden 200 peaks at epoch 9 (0.7680) and then falls as it
overfits. **Choice: hidden 100, up to 20 epochs**, keeping the epoch with the best held-out AUC.
For comparison, PFA reached 0.7237 on the same validation students.

## 2026-11-26: DKT on both versions, and where the as-released gain comes from

- **Command.** `python -m oap.evaluate --model dkt --version <clean|as_released>` (hidden 100,
  up to 20 epochs, best epoch on held-out training students), then `python experiments/copies.py`.

| model | clean AUC | as released AUC | gain from duplicates |
|---|---|---|---|
| per-skill rate | 0.6289 | 0.6435 | +0.015 |
| BKT | 0.7215 (sd 0.0056) | 0.7647 (sd 0.0206) | +0.043 |
| PFA | 0.7212 (sd 0.0049) | 0.7748 (sd 0.0150) | +0.054 |
| **DKT** | **0.7565** (sd 0.0047) | **0.8954** (sd 0.0210) | **+0.139** |

DKT RMSE: 0.4258 clean, 0.3393 as released. Time: 334 s and 384 s for five folds; peak memory
630 MB and 1.08 GB.

**On the clean data DKT is genuinely better**: 0.7565 against 0.7215 for BKT, and ahead on every
fold (by 0.037, 0.033, 0.030, 0.036 and 0.039). **On the as-released data it looks far better
than it is.** Fold 0 of the as-released data, test rows split into the first row of each
response and its later copies (the same answer repeated under another skill; 35% of test rows):

| model | all rows | first rows | copies |
|---|---|---|---|
| BKT | 0.7448 | 0.7063 | 0.8106 |
| PFA | 0.7704 | 0.7167 | 0.8552 |
| DKT | 0.8910 | 0.7557 | **0.9998** |

DKT predicts the copies almost perfectly: its input at each step is the previous row's skill
and answer, and the copy follows directly after its original. On first rows it scores 0.7557,
the same as on the clean data. The whole as-released gain is copies. This is the effect Xiong et
al. (EDM 2016) pointed to when they re-examined the first DKT results on this dataset.
