import itertools
from pathlib import Path

import numpy as np
import pytest

from stryktips.io import load_round
from stryktips.reduce import base_rows, export_m_system, export_single_rows, reduce_system
from stryktips.value import SystemPick, build_system

EXAMPLE = Path(__file__).resolve().parents[1] / "data" / "exempel" / "omgang_exempel.csv"


@pytest.fixture(scope="module")
def setup():
    ms = load_round(EXAMPLE)
    base = build_system(ms, max_rows=324, value_weight=1.0)
    return ms, base


def test_base_rows_count(setup):
    _, base = setup
    rows = base_rows(base)
    assert len(rows) == base.rows
    assert len({r.tobytes() for r in rows}) == base.rows


@pytest.mark.parametrize("mode", ["varde", "blandat"])
def test_reduce_budget_and_subset(setup, mode):
    ms, base = setup
    red = reduce_system(ms, base, max_rows=48, mode=mode, sims=300)
    assert len(red.rows) == 48
    full = {r.tobytes() for r in base_rows(base)}
    assert all(r.tobytes() in full for r in red.rows)
    assert len({r.tobytes() for r in red.rows}) == 48


@pytest.mark.parametrize("radius", [1, 2])
def test_guarantee_holds(setup, radius):
    ms, base = setup
    red = reduce_system(ms, base, mode="garanti", radius=radius, sims=200)
    full = base_rows(base)
    dist = (full[:, None, :] != red.rows[None, :, :]).sum(axis=2).min(axis=1)
    assert dist.max() <= radius
    assert len(red.rows) < len(full)


def test_value_mode_has_highest_ev(setup):
    ms, base = setup
    v = reduce_system(ms, base, max_rows=48, mode="varde", sims=300)
    b = reduce_system(ms, base, max_rows=48, mode="blandat", safety=1.0, sims=300)
    assert v.expected_return >= b.expected_return
    assert b.p_best[12] >= v.p_best[12]


def test_export_formats():
    txt = export_single_rows(["1X21X21X21X21", "1111111111111"])
    assert txt.splitlines() == ["Stryktipset", "E,1,X,2,1,X,2,1,X,2,1,X,2,1", "E,1,1,1,1,1,1,1,1,1,1,1,1,1"]
    sys = SystemPick([{"1", "X"}, {"2"}, {"1", "X", "2"}] + [{"1"}] * 10)
    assert export_m_system(sys).splitlines() == ["Stryktipset", "M6,1X,2,1X2,1,1,1,1,1,1,1,1,1,1"]
    with pytest.raises(ValueError):
        export_single_rows(["1X2"])
