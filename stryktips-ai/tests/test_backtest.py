import itertools

import numpy as np
import pytest

from stryktips.backtest.pool import PoolParams, correct_count_dist, own_rows_by_correct, system_return
from stryktips.backtest.real import _sim
from stryktips.collect.svenskaspel import parse


def test_correct_count_dist_sums_to_one_and_matches_binomial():
    p = np.full((1, 13), 0.5)
    d = correct_count_dist(p)[0]
    assert d.sum() == pytest.approx(1.0)
    assert d[13] == pytest.approx(0.5**13)


def test_own_rows_by_correct_matches_enumeration():
    picks = [{0}, {0, 1}, {0, 1, 2}] + [{0}] * 10
    outcome = [1, 1, 2] + [0] * 5 + [2] * 5
    counts = np.zeros(14)
    for row in itertools.product(*picks):
        counts[sum(r == o for r, o in zip(row, outcome))] += 1
    hit = np.array([[o in p for p, o in zip(picks, outcome)]])
    sizes = np.array([len(p) for p in picks])
    assert own_rows_by_correct(hit, sizes)[0] == pytest.approx(counts)


def test_system_return_single_row_all_correct():
    p_folk = np.full((13, 3), 1 / 3)
    picks = np.zeros((13, 3), bool)
    picks[:, 0] = True
    outcomes = np.zeros((1, 13), int)
    ret, ret13, own = system_return(outcomes, p_folk, picks, PoolParams(turnover_sek=1_000_000))
    assert own[0, 13] == 1
    assert ret13[0] == pytest.approx(1_000_000 * 0.65 * 0.40 / (1_000_000 / 3**13 + 1))
    assert ret[0] == pytest.approx(ret13[0])


def test_team_name_similarity():
    assert _sim("Manchester C", "Man City") == 1.0
    assert _sim("Queens PR", "QPR") == 1.0
    assert _sim("Wolverhampton", "Wolves") == 1.0
    assert _sim("Arsenal", "Chelsea") < 0.75


def test_parse_svenskaspel_payload():
    payload = {
        "draw": {
            "drawNumber": 1, "regCloseTime": "2026-12-05T15:59:00+01:00", "currentNetSale": "100,00",
            "drawEvents": [{
                "eventNumber": 1, "eventDescription": "A - B",
                "svenskaFolket": {"one": "50", "x": "30", "two": "20"},
                "startOdds": {"one": "2,00", "x": "3,40", "two": "4,00"},
                "match": {"matchStart": "2026-12-05T16:00:00+01:00", "league": {"name": "PL"},
                          "participants": [{"type": "home", "name": "A"}, {"type": "away", "name": "B"}]},
            }],
        },
        "result": {"events": [{"eventNumber": 1, "outcome": "X"}],
                   "distribution": [{"name": "13 rätt", "winners": 2, "amount": "1000,00"}]},
    }
    d = parse(payload)
    e = d.events[0]
    assert e.streck == [50, 30, 20] and e.start_odds == [2.0, 3.4, 4.0] and e.outcome == 1
    assert d.payouts[13] == (2, 1000.0) and d.turnover_sek == 100.0
