from oap.bkt import Params
from oap.mastery import simulate


def test_a_higher_threshold_means_fewer_false_masteries_and_more_practice():
    p = Params(prior=0.3, learn=0.15, guess=0.2, slip=0.1)
    low, high = simulate(p, 0.8, n=3000), simulate(p, 0.97, n=3000)
    assert high["false_mastery"] < low["false_mastery"]
    assert high["mean_items"] > low["mean_items"]


def test_simulation_is_reproducible():
    p = Params(0.4, 0.1, 0.2, 0.1)
    assert simulate(p, 0.9, n=500, seed=3) == simulate(p, 0.9, n=500, seed=3)
