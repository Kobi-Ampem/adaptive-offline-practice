# 0002: BKT runs in the app, not DKT or PFA

**Context.** The app has to choose the next item and show mastery on a shared phone with no
network. Three models were compared on ASSISTments (experiments/RESULTS.md).

**Options.**
1. DKT: an LSTM over the answer history.
2. PFA: logistic regression on past successes and failures.
3. BKT: four numbers per skill.

**Choice.** BKT, although DKT predicts better.

**Why.**
- *DKT is more accurate, honestly measured:* on the clean data, AUC 0.7565 against 0.7215 for
  BKT, ahead on every fold. That is a real 0.035, and the app gives it up.
- *BKT says what the app has to say.* Its state is P(learned) per skill, which is exactly "has
  she mastered fractions?", and the mastery threshold can be chosen by simulation from it. DKT
  and PFA predict the next answer; a mastery rule would have to be built on top and justified
  separately.
- *It fits on any phone.* Six skills times four parameters and a few lines of TypeScript,
  checked against the Python version on shared vectors. DKT would ship its weights and an
  inference runtime, against a 500 KB budget the whole app now meets at 18 KB.
- *It can be explained to a teacher and refitted from little data:* prior, learn, guess, slip.

**Trade-off accepted.** Worse next-answer prediction, and BKT treats skills as independent and
ignores which item was answered, so a student strong in fractions starts integers at the prior.
If the app collects enough of its own data, DKT on the server, choosing items for the next
session, is the natural next step.
