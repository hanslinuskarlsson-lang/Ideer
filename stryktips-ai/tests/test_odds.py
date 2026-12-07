import pytest

from stryktips.odds import METHODS, consensus_probs, fair_probs, margin


ODDS = [1.42, 4.80, 7.80]


@pytest.mark.parametrize("method", METHODS)
def test_sums_to_one(method):
    p = fair_probs(ODDS, method)
    assert sum(p) == pytest.approx(1.0, abs=1e-9)
    assert all(0 < x < 1 for x in p)


@pytest.mark.parametrize("method", METHODS)
def test_order_preserved(method):
    p = fair_probs(ODDS, method)
    assert p[0] > p[1] > p[2]


def test_margin():
    assert margin([2.0, 2.0]) == pytest.approx(0.0)
    assert margin(ODDS) == pytest.approx(1 / 1.42 + 1 / 4.8 + 1 / 7.8 - 1)


def test_power_and_shin_shift_more_from_longshot():
    prop = fair_probs(ODDS, "proportional")
    for method in ("power", "shin"):
        p = fair_probs(ODDS, method)
        assert p[2] < prop[2]  # mer marginal tas från skrällen
        assert p[0] > prop[0]


def test_no_margin_unchanged():
    odds = [2.0, 4.0, 4.0]
    for method in METHODS:
        assert fair_probs(odds, method) == pytest.approx([0.5, 0.25, 0.25])


def test_consensus_weights():
    a = [2.0, 4.0, 4.0]
    b = [4.0, 4.0, 2.0]
    p = consensus_probs([a, b], weights=[3, 1])
    assert p == pytest.approx([0.4375, 0.25, 0.3125])


def test_invalid_odds():
    with pytest.raises(ValueError):
        fair_probs([1.0, 3.0, 3.0])
