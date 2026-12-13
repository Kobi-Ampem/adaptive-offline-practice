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


def fit_skill(seqs, init: Params = Params(), max_guess=0.3, max_slip=0.3, iters=100, tol=1e-6):
    """EM on one skill. seqs: list of 0/1 answer sequences, one per student.
    Returns (Params, log likelihood)."""
    obs, mask = _pad(seqs)
    n, T = obs.shape
    L0, tr, g, s = init.as_array()
    last_ll = -np.inf
    for _ in range(iters):
        # Emission probabilities, shape (n, T, 2): P(obs | unlearned), P(obs | learned).
        e = np.empty((n, T, 2))
        e[..., 0] = np.where(obs == 1, g, 1 - g)
        e[..., 1] = np.where(obs == 1, 1 - s, s)
        e[~mask] = 1.0  # padding observes nothing
        A = np.array([[1 - tr, tr], [0.0, 1.0]])

        # Forward pass, scaled at each step so the numbers never underflow.
        alpha = np.empty((n, T, 2))
        scale = np.empty((n, T))
        a = np.stack([1 - L0 * np.ones(n), L0 * np.ones(n)], axis=1) * e[:, 0]
        scale[:, 0] = a.sum(1)
        alpha[:, 0] = a / scale[:, 0:1]
        for t in range(1, T):
            a = (alpha[:, t - 1] @ A) * e[:, t]
            scale[:, t] = a.sum(1)
            alpha[:, t] = a / scale[:, t:t + 1]
        ll = float(np.log(scale[mask]).sum())

        # Backward pass with the same scales.
        beta = np.ones((n, T, 2))
        for t in range(T - 2, -1, -1):
            b = (e[:, t + 1] * beta[:, t + 1]) @ A.T / scale[:, t + 1:t + 2]
            beta[:, t] = np.where(mask[:, t + 1:t + 2], b, 1.0)

        gamma = alpha * beta
        gamma /= gamma.sum(2, keepdims=True)
        # Expected unlearned -> learned transitions between t and t + 1 (both real steps).
        both = mask[:, 1:]
        xi01 = alpha[:, :-1, 0] * tr * e[:, 1:, 1] * beta[:, 1:, 1] / scale[:, 1:]
        from0 = gamma[:, :-1, 0]

        L0 = gamma[:, 0, 1].mean()
        tr = xi01[both].sum() / max(from0[both].sum(), 1e-12)
        g0, g1 = gamma[..., 0][mask], gamma[..., 1][mask]
        o = obs[mask]
        g = (g0 * o).sum() / max(g0.sum(), 1e-12)
        s = (g1 * (1 - o)).sum() / max(g1.sum(), 1e-12)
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
    """One BKT per skill; a skill unseen in training uses parameters fitted on all skills pooled."""

    def __init__(self, max_guess=0.3, max_slip=0.3):
        self.max_guess, self.max_slip = max_guess, max_slip

    def fit(self, train):
        seqs = sequences(train)
        self.params = {k: fit_skill(v, max_guess=self.max_guess, max_slip=self.max_slip)[0]
                       for k, v in seqs.items()}
        pooled = [s for v in seqs.values() for s in v]
        self.default = fit_skill(pooled, max_guess=self.max_guess, max_slip=self.max_slip)[0]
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
