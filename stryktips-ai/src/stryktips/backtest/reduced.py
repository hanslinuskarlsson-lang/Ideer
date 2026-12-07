"""Del D: reducerade system på riktiga omgångar.

Samma data som del C. Grundsystemet byggs med värdevikt 1 upp till `base_rows` rader
och reduceras sedan till cirka 96 rader på olika sätt. Jämförs med ett fullt system
på 96 rader. Faktisk vinst räknas med Svenska Spels verkliga utdelning.
"""

from __future__ import annotations

import numpy as np

from ..odds import fair_probs
from ..reduce import reduce_system
from ..value import SIGNS, Match, build_system
from .real import link_odds

VARIANTS = [
    ("Fullt system, 96 rader", None, {}),
    ("Värde: 96 av ~1 300", 1296, {"mode": "varde"}),
    ("Blandat 0,5: 96 av ~1 300", 1296, {"mode": "blandat", "safety": 0.5}),
    ("Blandat 0,8: 96 av ~1 300", 1296, {"mode": "blandat", "safety": 0.8}),
    ("Garanti 12 rätt av ~650", 648, {"mode": "garanti", "radius": 1}),
]


def run_reduced(draws, hist, sims: int = 1500) -> list[dict]:
    links = link_odds(draws, hist)
    out = {name: {"strategy": name, "rounds": 0, "cost": 0.0, "realized_return": 0.0,
                  "expected_return": 0.0, "rounds_with_11plus": 0, "rounds_with_12plus": 0,
                  "rounds_with_13": 0, "best_win": 0.0, "best_win_draw": None} for name, _, _ in VARIANTS}
    for d in draws:
        if d.correct_row is None or len(d.events) != 13 or not d.turnover_sek or len(d.payouts) < 4:
            continue
        if any(e.streck is None for e in d.events):
            continue
        p_true = []
        for e in d.events:
            link = links.get((d.number, e.nr))
            if link:
                p_true.append(fair_probs(link.odds["pinnacle_close"], "power"))
            elif e.start_odds:
                p_true.append(fair_probs(e.start_odds, "power"))
            else:
                break
        if len(p_true) != 13:
            continue
        ms = [Match(i + 1, e.home, e.away, p_true[i], list(np.array(e.streck) / sum(e.streck)))
              for i, e in enumerate(d.events)]
        outcome = np.array([e.outcome for e in d.events])
        for name, base_n, kw in VARIANTS:
            if base_n is None:
                system = build_system(ms, max_rows=96, value_weight=1.0)
                red = reduce_system(ms, system, max_rows=10**6, mode="varde", turnover_sek=d.turnover_sek, sims=sims)
            else:
                system = build_system(ms, max_rows=base_n, value_weight=1.0)
                red = reduce_system(ms, system, max_rows=96, turnover_sek=d.turnover_sek, sims=sims, **kw)
            correct = (red.rows == outcome[None, :]).sum(axis=1)
            won = sum(d.payouts.get(int(k), (0, 0.0))[1] for k in correct if k >= 10)
            r = out[name]
            r["rounds"] += 1
            r["cost"] += len(red.rows)
            r["realized_return"] += won
            r["expected_return"] += red.expected_return
            best = int(correct.max())
            r["rounds_with_11plus"] += best >= 11
            r["rounds_with_12plus"] += best >= 12
            r["rounds_with_13"] += best >= 13
            if won > r["best_win"]:
                r["best_win"], r["best_win_draw"] = float(won), d.number
    for r in out.values():
        r["realized_roi"] = r["realized_return"] / r["cost"] if r["cost"] else 0
        r["expected_roi"] = r["expected_return"] / r["cost"] if r["cost"] else 0
    return list(out.values())
