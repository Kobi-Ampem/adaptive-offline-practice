import numpy as np
import pytest

from oap.bkt import BKT, Params, fit_skill, p_correct, trace, update


def test_one_update_by_hand():
    p = Params(prior=0.5, learn=0.2, guess=0.25, slip=0.1)
    # Correct answer: posterior = 0.5*0.9 / (0.5*0.9 + 0.5*0.25) = 0.45/0.575
    post = 0.45 / 0.575
    assert update(0.5, 1, p) == pytest.approx(post + (1 - post) * 0.2)
    assert p_correct(0.5, p) == pytest.approx(0.5 * 0.9 + 0.5 * 0.25)


def test_trace_predicts_before_each_answer():
    p = Params(0.3, 0.1, 0.2, 0.1)
    out = trace([1, 1, 0], p)
    assert out[0] == pytest.approx(p_correct(0.3, p))
    assert out[1] > out[0]  # a correct answer raises the next prediction
    assert out[2] > out[1]


def simulate(params, n_students, length, seed):
    rng = np.random.default_rng(seed)
    seqs = []
    for _ in range(n_students):
        learned = rng.random() < params.prior
        seq = []
        for _ in range(length):
            right = rng.random() < ((1 - params.slip) if learned else params.guess)
            seq.append(int(right))
            learned = learned or rng.random() < params.learn
        seqs.append(np.array(seq))
    return seqs


def test_em_recovers_simulated_parameters():
    true = Params(prior=0.3, learn=0.15, guess=0.2, slip=0.1)
    fitted, _ = fit_skill(simulate(true, 3000, 12, seed=0))
    assert fitted.as_array() == pytest.approx(true.as_array(), abs=0.03)


def test_em_never_decreases_the_likelihood():
    seqs = simulate(Params(0.4, 0.2, 0.25, 0.15), 300, 8, seed=1)
    lls = [fit_skill(seqs, iters=i)[1] for i in (1, 2, 5, 20)]
    assert all(b >= a - 1e-6 for a, b in zip(lls, lls[1:]))


def test_guess_and_slip_stay_under_their_caps():
    seqs = simulate(Params(0.5, 0.1, 0.45, 0.4), 500, 10, seed=2)
    p, _ = fit_skill(seqs, max_guess=0.3, max_slip=0.3)
    assert p.guess <= 0.3 and p.slip <= 0.3


def test_bkt_model_uses_only_earlier_answers(toy_df):
    model = BKT().fit(toy_df)
    a = model.predict(toy_df)
    flipped = toy_df.copy()
    last = flipped.groupby("user").tail(1).index
    flipped.loc[last, "correct"] = 1 - flipped.loc[last, "correct"]
    # Changing each student's last answer must not change any prediction.
    assert np.allclose(model.predict(flipped), a)


def test_chunked_em_equals_one_chunk():
    seqs = simulate(Params(0.35, 0.12, 0.2, 0.1), 400, 9, seed=4)
    seqs += simulate(Params(0.35, 0.12, 0.2, 0.1), 50, 40, seed=5)  # mixed lengths
    one, ll1 = fit_skill(seqs, cells=10**9)
    many, ll2 = fit_skill(seqs, cells=500)
    assert many.as_array() == pytest.approx(one.as_array(), abs=1e-9)
    assert ll2 == pytest.approx(ll1)


def test_long_runs_do_not_overflow():
    # The shape that broke EM on the as-released data (skill 279, a student with 3,585
    # attempts): 1,000 right answers make "learned" near certain, then 700 wrong ones favour
    # "unlearned" 8 to 1 each, about 10^630 in all, past the largest float (about 10^308).
    seq = np.array([1] * 1000 + [0] * 700)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        p, ll = fit_skill([seq])
    assert np.isfinite(p.as_array()).all() and np.isfinite(ll)
