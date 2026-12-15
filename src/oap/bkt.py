"""Bayesian Knowledge Tracing, written from scratch in NumPy.

Each skill is a two-state hidden Markov model: the student has not learned the skill (state 0)
or has (state 1), and never forgets. Four parameters per skill:

    prior  P(L0)   learned before the first attempt
    learn  P(T)    moves from unlearned to learned after an attempt
    guess  P(G)    answers correctly while unlearned
    slip   P(S)    answers wrongly while learned

Parameters are fitted per skill by expectation maximisation (Baum-Welch) over every student's
sequence of attempts on that skill. Guess and slip are capped (`max_guess`, `max_slip`): without
a cap EM can find the "flipped" solution where learned students mostly answer wrongly, which
fits the data about as well and means nothing.
"""

from dataclasses import dataclass

import numpy as np


@dataclass
class Params:
    prior: float = 0.4
    learn: float = 0.1
    guess: float = 0.2
    slip: float = 0.1

    def as_array(self):
        return np.array([self.prior, self.learn, self.guess, self.slip])


def p_correct(p_learned, params: Params):
    return p_learned * (1 - params.slip) + (1 - p_learned) * params.guess


def update(p_learned, correct, params: Params):
    """P(learned) after observing one answer, then one learning step."""
    if correct:
        num = p_learned * (1 - params.slip)
        den = num + (1 - p_learned) * params.guess
    else:
        num = p_learned * params.slip
        den = num + (1 - p_learned) * (1 - params.guess)
    post = num / den
    return post + (1 - post) * params.learn


def trace(seq, params: Params):
    """P(correct) predicted before each answer in seq, given only the earlier answers."""
    out, p = [], params.prior
    for c in seq:
        out.append(p_correct(p, params))
        p = update(p, c, params)
    return np.array(out)


def _pad(seqs):
    n, t = len(seqs), max(len(s) for s in seqs)
    obs = np.zeros((n, t), dtype=np.int8)
    mask = np.zeros((n, t), dtype=bool)
    for i, s in enumerate(seqs):
        obs[i, :len(s)] = s
        mask[i, :len(s)] = True
    return obs, mask


def _chunks(seqs, cells):
    """Sequences sorted by length, in groups whose padded size stays under `cells`, so memory
    is bounded by the chunk, not by the longest sequence times the number of students."""
    order = sorted(seqs, key=len)
    chunk = []
    for s in order:
        if chunk and (len(chunk) + 1) * len(s) > cells:
            yield _pad(chunk)
            chunk = []
        chunk.append(s)
    if chunk:
        yield _pad(chunk)


def _estep(obs, mask, L0, tr, g, s):
    """Expected counts for one chunk of padded sequences, and its log likelihood.

    Computed in log space. On a student with thousands of attempts the model can make both
    states nearly impossible at once (a high learn rate rules out "unlearned"; long runs of
    wrong answers rule out "learned"), and in plain probabilities both then underflow to 0
    and give 0 / 0 (docs/LOG.md, 26 Nov).
    """
    n, T = obs.shape
    with np.errstate(divide="ignore"):  # log(0) = -inf is the right value for "impossible"
        le0 = np.where(obs == 1, np.log(g), np.log(1 - g))
        le1 = np.where(obs == 1, np.log(1 - s), np.log(s))
        stay, move = np.log(1 - tr), np.log(tr)
    le0[~mask] = 0.0  # padding observes nothing
    le1[~mask] = 0.0

    # Forward: la[:, t] = log P(state at t, answers up to t), normalised per step.
    la = np.empty((n, T, 2))
    c = np.empty((n, T))  # log P(answer t | earlier answers)
    a0, a1 = np.log(1 - L0) + le0[:, 0], np.log(L0) + le1[:, 0]
    for t in range(T):
        if t:
            p0, p1 = la[:, t - 1, 0], la[:, t - 1, 1]
            a0 = p0 + stay + le0[:, t]
            a1 = np.logaddexp(p0 + move, p1) + le1[:, t]
        c[:, t] = np.logaddexp(a0, a1)
        la[:, t, 0], la[:, t, 1] = a0 - c[:, t], a1 - c[:, t]
    ll = float(c[mask].sum())

    # Backward: lb[:, t] = log P(later answers | state at t), up to a per-step constant.
    lb = np.zeros((n, T, 2))
    for t in range(T - 2, -1, -1):
        n0, n1 = le0[:, t + 1] + lb[:, t + 1, 0], le1[:, t + 1] + lb[:, t + 1, 1]
        b0 = np.logaddexp(stay + n0, move + n1)
        b1 = n1
        z = np.logaddexp(b0, b1)
        real = mask[:, t + 1]
        lb[:, t, 0] = np.where(real, b0 - z, 0.0)
        lb[:, t, 1] = np.where(real, b1 - z, 0.0)

    lg = la + lb
    gamma = np.exp(lg - np.logaddexp(lg[..., 0], lg[..., 1])[..., None])
    # Pairs (t, t + 1) of real steps: P(unlearned at t, learned at t + 1).
    both = mask[:, 1:]
    w0 = le0[:, 1:] + lb[:, 1:, 0]
    w1 = le1[:, 1:] + lb[:, 1:, 1]
    x00 = la[:, :-1, 0] + stay + w0
    x01 = la[:, :-1, 0] + move + w1
    x11 = la[:, :-1, 1] + w1
    xi01 = np.exp(x01 - np.logaddexp(np.logaddexp(x00, x01), x11))
    o = obs[mask]
    g0, g1 = gamma[..., 0][mask], gamma[..., 1][mask]
    return ll, np.array([gamma[:, 0, 1].sum(), n, xi01[both].sum(), gamma[:, :-1, 0][both].sum(),
                         (g0 * o).sum(), g0.sum(), (g1 * (1 - o)).sum(), g1.sum()])


def fit_skill(seqs, init: Params = Params(), max_guess=0.3, max_slip=0.3, iters=100, tol=1e-6,
              cells=200_000):
    """EM on one skill. seqs: list of 0/1 answer sequences, one per student.
    Returns (Params, log likelihood)."""
    chunks = list(_chunks(seqs, cells))
    L0, tr, g, s = init.as_array()
    last_ll = -np.inf
    for _ in range(iters):
        ll, stats = 0.0, np.zeros(8)
        for obs, mask in chunks:
            c_ll, c_stats = _estep(obs, mask, L0, tr, g, s)
            ll += c_ll
            stats += c_stats
        first_learned, n, to_learned, from_unlearned, right0, all0, wrong1, all1 = stats
        L0 = first_learned / n
        tr = to_learned / max(from_unlearned, 1e-12)
        g = right0 / max(all0, 1e-12)
        s = wrong1 / max(all1, 1e-12)
        L0, tr = np.clip(L0, 1e-4, 1 - 1e-4), np.clip(tr, 1e-4, 1 - 1e-4)
        g, s = np.clip(g, 1e-4, max_guess), np.clip(s, 1e-4, max_slip)
        if ll - last_ll < tol:
            break
        last_ll = ll
    return Params(float(L0), float(tr), float(g), float(s)), ll


def sequences(df):
    """{skill: [answer sequence per student]} in time order (df is sorted by user then order)."""
    out = {}
    for (skill, _user), grp in df.groupby(["skill", "user"], sort=False):
        out.setdefault(skill, []).append(grp["correct"].to_numpy())
    return out


class BKT:
    """One BKT per skill; a skill unseen in training uses the median of the fitted skills."""

    def __init__(self, max_guess=0.4, max_slip=0.4):  # cap chosen by sweep, experiments/RESULTS.md
        self.max_guess, self.max_slip = max_guess, max_slip

    def fit(self, train):
        seqs = sequences(train)
        self.params = {k: fit_skill(v, max_guess=self.max_guess, max_slip=self.max_slip)[0]
                       for k, v in seqs.items()}
        # For a skill never seen in training: the median of every fitted skill. (One EM over
        # all skills pooled needed 5 GB on the as-released data; docs/LOG.md, 26 Nov.)
        self.default = Params(*np.median([p.as_array() for p in self.params.values()], axis=0))
        return self

    def predict(self, test):
        out = np.empty(len(test))
        state = {}
        for i, (user, skill, c) in enumerate(zip(test["user"], test["skill"], test["correct"])):
            params = self.params.get(skill, self.default)
            p = state.get((user, skill), params.prior)
            out[i] = p_correct(p, params)
            state[(user, skill)] = update(p, c, params)
        return out
