"""Del A: hur bra är oddsen som sannolikheter?

Mäter log loss och Brier för olika oddskällor och metoder att ta bort marginal,
samt kalibrering: förutsagd sannolikhet jämfört med faktisk frekvens.
Lägre log loss/Brier = bättre.
"""

from __future__ import annotations

import math

from ..odds import fair_probs
from .data import HistMatch

SOURCES = [
    ("pinnacle_close", "power"),
    ("pinnacle_close", "shin"),
    ("pinnacle_close", "proportional"),
    ("pinnacle_open", "power"),
    ("avg_close", "power"),
    ("b365_open", "proportional"),
]


def scores(matches: list[HistMatch]) -> list[dict]:
    """Log loss och Brier per källa, på de matcher där alla källor finns."""
    keys = {k for k, _ in SOURCES}
    common = [m for m in matches if keys <= m.odds.keys()]
    out = []
    for key, method in SOURCES:
        ll = br = 0.0
        for m in common:
            p = fair_probs(m.odds[key], method)
            ll -= math.log(max(p[m.result], 1e-12))
            br += sum((p[i] - (i == m.result)) ** 2 for i in range(3))
        n = len(common)
        out.append({"source": key, "method": method, "n": n, "logloss": ll / n, "brier": br / n})
    return out


def calibration_table(
    matches: list[HistMatch], key: str = "pinnacle_close", method: str = "power", bins: int = 10
) -> dict[str, list[dict]]:
    """Kalibrering per tecken: medel av förutsagd sannolikhet mot faktisk andel."""
    out = {}
    for sign, idx in (("1", 0), ("X", 1), ("2", 2)):
        buckets: dict[int, list[tuple[float, int]]] = {}
        for m in matches:
            if key not in m.odds:
                continue
            p = fair_probs(m.odds[key], method)[idx]
            b = min(int(p * bins), bins - 1)
            buckets.setdefault(b, []).append((p, int(m.result == idx)))
        rows = []
        for b in sorted(buckets):
            vals = buckets[b]
            if len(vals) < 30:
                continue
            n = len(vals)
            pred = sum(v[0] for v in vals) / n
            act = sum(v[1] for v in vals) / n
            se = math.sqrt(max(pred * (1 - pred), 1e-9) / n)
            rows.append({"bin": f"{b / bins:.0%}-{(b + 1) / bins:.0%}", "n": n,
                         "predicted": pred, "actual": act, "z": (act - pred) / se})
        out[sign] = rows
    return out


def outcome_shares(matches: list[HistMatch]) -> dict[str, float]:
    n = len(matches)
    return {s: sum(m.result == i for m in matches) / n for i, s in enumerate("1X2")}
