# offline-adaptive-practice

Maths practice for junior high school students that adapts to each student and keeps working
with no internet. Under it, three knowledge tracing models are compared on the public
ASSISTments data, and the comparison shows how duplicated rows in that data flatter a deep
learning model.

<p>
  <img src="docs/img/practice.png" alt="The practice screen on a phone: a ratio question answered correctly, and a bar per skill" width="300">
  <img src="docs/img/teacher.png" alt="The teacher view: a simulated class, mastery per student and skill, and how many students have not mastered each skill" width="520">
</p>

## Why

I taught robotics and programming to over 1,000 students across 12 schools in Ghana. Two things
were true almost everywhere: one pace for a whole class, and school internet that came and went.
This app gives each student the next question they need, works fully offline on a shared phone
or lab computer, and sends answers to the teacher when a connection appears.

## How it works

- **Adaptive.** Bayesian Knowledge Tracing (BKT) keeps, for each of six skills, the probability
  that the student has learned it. After each answer it updates that probability; the next
  question comes from the least mastered skill still under 0.95. Starting parameters come from
  ASSISTments skills on the same topics (below).
- **Offline.** A service worker caches the whole app (18 KB); progress and every answer live in
  IndexedDB. It can be installed like an app.
- **Sync.** Every answer becomes an event with a random ID made on the device. When online, the
  app sends unsent events in batches; the server stores each ID once and replies with the IDs it
  holds. A lost reply only means the batch is sent again, and nothing is counted twice
  ([decision 0003](docs/decisions/0003-sync-by-event-id.md)).
- **Teacher view.** Mastery per student and skill for a class code, and how many students have
  not yet mastered each skill.

The 60 items (fractions, integers, percentages, ratio, linear equations, area) were written for
this project; every answer is computed by `scripts/make_items.py`, and equivalent answers are
accepted ("2/4" for "1/2").

## Results

**Knowledge tracing on ASSISTments 2009 to 2010**, five-fold cross-validation split by student,
each answer predicted from that student's earlier answers only:

| model | clean data (one row per answer) | as released (one row per answer and skill) |
|---|---|---|
| per-skill correct rate | 0.629 | 0.644 |
| BKT, written from scratch | 0.722 | 0.765 |
| PFA (logistic regression) | 0.721 | 0.775 |
| DKT (LSTM) | **0.757** | **0.895** |

AUC, mean of five folds; standard deviations and RMSE are in
[`experiments/RESULTS.md`](experiments/RESULTS.md).

- **On clean data DKT is genuinely better**, by 0.035 over BKT and on every fold.
- **On the data as released, DKT looks far better than it is.** A problem tagged with several
  skills appears once per skill, so about a third of rows copy another row's answer. Split by
  row, DKT scores 0.756 on first rows and **0.9998 on the copies**: it has just seen the answer.
  The whole gain is copies, the issue Xiong et al. (EDM 2016) raised when they re-examined the
  first DKT results on this dataset.
- **The app still uses BKT** ([decision 0002](docs/decisions/0002-bkt-in-the-app-not-dkt.md)): its
  state is "probability she has learned fractions", which is what the app shows and acts on; it
  is four numbers per skill; and its mastery threshold can be chosen by simulation.
- **My BKT matches pyBKT's fitted parameters** where both find the same optimum. Run through my
  forward pass, pyBKT's own parameters score 0.724 on a fold where pyBKT's predictions score
  0.689; why its prediction step scores lower here is not established.

**The app**

| check | result |
|---|---|
| sync engine, 1,000 random offline and online switches, requests and replies lost at random | 0 events lost, 0 duplicated |
| whole session offline in Chrome, then the network returns | all answers reach the server once; 10 of 10 repeated runs |
| browser BKT against Python BKT, shared vectors | equal to 12 decimal places |
| size of the whole built app | 18 KB (budget 500 KB) |
| mastery threshold 0.95, simulated students | at most 4% declared mastered too early, about 5.5 answers per skill |

## What went wrong along the way

Every real bug is in [`docs/LOG.md`](docs/LOG.md). The main ones:

- **BKT ran out of memory and then overflowed** on the as-released data: one student has 3,585
  attempts, and 630 wrong answers in a row after a long correct run push the backward pass past
  the largest float. My first fix turned overflow into 0 / 0, and my first regression test did
  not reproduce the failure at all. The E-step now runs in log space and in bounded chunks
  (5.4 GB down to 0.4 GB, and seven times faster).
- **Offline, the app showed its page but never started.** The server sent `Vary: Origin`, so the
  cached JavaScript never matched the browser's request. Only a real browser with the network
  really off showed it.
- **Answers could wait after the network came back**, found by running the offline test ten
  times instead of once. The app now retries every 10 seconds while answers wait.
- **pyBKT does not run with current scikit-learn or NumPy**; the cross-check runs in its own
  environment.

## Limitations

- The starting parameters come from US students on ASSISTments, not from Ghanaian students;
  they are a starting point to refit on the app's own data. With area's high prior (0.91), one
  right answer is enough to declare it mastered.
- BKT treats the six skills as independent.
- My clean version of the data may not match the official corrected release row for row
  ([decision 0001](docs/decisions/0001-clean-the-original-release-ourselves.md)).
- No real students have used the app. The teacher-view screenshot shows a simulated class.
- Students identify themselves by name and class code only; there are no accounts.

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[dev]"
pytest                                              # Python tests (no dataset needed)

python -m oap.data fetch                            # download ASSISTments 2009, check its hash
python -m oap.evaluate --model bkt --version clean  # also: global, skill, pfa, dkt; as_released
python experiments/copies.py                        # first rows against copies

uvicorn oap.server:create_app --factory             # sync server and /teacher

cd web && npm ci
npx vitest run                                      # unit tests, including 1,000 network switches
VITE_SYNC_URL=http://127.0.0.1:8000 npm run build && npx vite preview
npx playwright test                                 # the offline session in Chrome
```

## Layout

```
src/oap/      data, prepare, evaluate, bkt, pfa, dkt, priors, mastery, server
web/          the app: items, bkt, tutor, events (sync), idb, main, service worker
experiments/  sweeps, the pyBKT cross-check, the copies analysis, RESULTS.md
docs/         decisions, engineering log, screenshots
```

## Data and references

- ASSISTments 2009 to 2010 skill-builder data, original release, downloaded from the copy in
  CAHLR/pyBKT-examples and checked by SHA-256; not redistributed here. Feng, Heffernan and
  Koedinger (2009), "Addressing the assessment challenge in an online system that tutors as
  it assesses", User Modeling and User-Adapted Interaction 19(3), 243 to 266.
- Corbett and Anderson (1995), knowledge tracing (BKT). Pavlik, Cen and Koedinger (2009),
  Performance Factors Analysis. Piech et al. (2015), Deep Knowledge Tracing. Xiong, Zhao,
  Van Inwegen and Beck (2016), Going Deeper with Deep Knowledge Tracing, EDM.

## Licence

MIT
