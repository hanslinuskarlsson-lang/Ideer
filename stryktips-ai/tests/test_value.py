from pathlib import Path

import pytest

from stryktips.io import load_round
from stryktips.value import (
    Match,
    SystemPick,
    build_system,
    estimated_13_payout,
    row_value,
    system_hit_probability,
    system_rows,
)

EXAMPLE = Path(__file__).resolve().parents[1] / "data" / "exempel" / "omgang_exempel.csv"


def make(p_true, p_folk, nr=1):
    return Match(nr=nr, home="A", away="B", p_true=p_true, p_folk=p_folk)


def test_value_ratio():
    m = make([0.5, 0.3, 0.2], [0.7, 0.2, 0.1])
    assert m.values == pytest.approx([0.5 / 0.7, 1.5, 2.0])


def test_row_value_is_product():
    ms = [make([0.5, 0.3, 0.2], [0.7, 0.2, 0.1]), make([0.4, 0.3, 0.3], [0.4, 0.3, 0.3])]
    assert row_value(ms, "21") == pytest.approx(2.0 * 1.0)


def test_hit_probability_and_rows():
    ms = [make([0.5, 0.3, 0.2], [0.5, 0.3, 0.2]) for _ in range(3)]
    sys = SystemPick([{"1"}, {"1", "X"}, {"1", "X", "2"}])
    assert sys.rows == 6
    assert len(system_rows(sys)) == 6
    assert system_hit_probability(ms, sys) == pytest.approx(0.5 * 0.8 * 1.0)


def test_underplayed_row_pays_more():
    ms = [make([0.5, 0.3, 0.2], [0.7, 0.2, 0.1])]
    assert estimated_13_payout(ms, "2", 1_000_000) > estimated_13_payout(ms, "1", 1_000_000)


def test_build_system_respects_budget():
    ms = load_round(EXAMPLE)
    for budget in (1, 12, 96, 288):
        sys = build_system(ms, max_rows=budget)
        assert 1 <= sys.rows <= budget
        assert len(sys.picks) == 13


def test_value_weight_increases_value():
    from stryktips.value import system_value

    ms = load_round(EXAMPLE)
    safe = build_system(ms, max_rows=96, value_weight=0)
    bold = build_system(ms, max_rows=96, value_weight=2)
    assert system_value(ms, bold) > system_value(ms, safe)
    assert system_hit_probability(ms, safe) >= system_hit_probability(ms, bold)


def test_load_round_multiple_bookmakers():
    ms = load_round(EXAMPLE, weights={"pinnacle": 3})
    assert len(ms) == 13
    for m in ms:
        assert sum(m.p_true) == pytest.approx(1.0)
        assert sum(m.p_folk) == pytest.approx(1.0)
