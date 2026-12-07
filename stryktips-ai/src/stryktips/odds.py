"""Omvandla decimalodds till sannolikheter utan spelbolagets marginal.

Tre metoder:
- proportional: dela varje implicit sannolikhet med summan (enklast).
- power:        hitta k så att sum((1/o)^k) = 1. Hanterar favorit/longshot-snedheten bättre.
- shin:         Shins modell, som antar att en andel av spelarna har insiderinformation.

För flera bolag: räkna fram rättvisa sannolikheter per bolag och ta medelvärdet
(consensus_probs).
"""

from __future__ import annotations

import math
from typing import Sequence

METHODS = ("proportional", "power", "shin")


def implied(odds: Sequence[float]) -> list[float]:
    if any(o <= 1.0 for o in odds):
        raise ValueError(f"Decimalodds måste vara > 1.0, fick {list(odds)}")
    return [1.0 / o for o in odds]


def margin(odds: Sequence[float]) -> float:
    """Bolagets marginal (överrund), t.ex. 0.05 = 5 %."""
    return sum(implied(odds)) - 1.0


def _bisect(f, lo: float, hi: float, tol: float = 1e-12, iters: int = 200) -> float:
    flo = f(lo)
    for _ in range(iters):
        mid = (lo + hi) / 2
        fm = f(mid)
        if abs(fm) < tol:
            return mid
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def fair_proportional(odds: Sequence[float]) -> list[float]:
    q = implied(odds)
    s = sum(q)
    return [x / s for x in q]


def fair_power(odds: Sequence[float]) -> list[float]:
    q = implied(odds)
    if abs(sum(q) - 1.0) < 1e-12:
        return q
    # sum(q^k) avtar med k när alla q < 1. Söker k där summan blir 1.
    k = _bisect(lambda k: sum(x**k for x in q) - 1.0, 0.01, 10.0)
    p = [x**k for x in q]
    s = sum(p)
    return [x / s for x in p]


def fair_shin(odds: Sequence[float]) -> list[float]:
    q = implied(odds)
    s = sum(q)
    if abs(s - 1.0) < 1e-12:
        return q

    def probs(z: float) -> list[float]:
        return [
            (math.sqrt(z * z + 4 * (1 - z) * x * x / s) - z) / (2 * (1 - z))
            for x in q
        ]

    z = _bisect(lambda z: sum(probs(z)) - 1.0, 0.0, 0.5)
    p = probs(z)
    t = sum(p)
    return [x / t for x in p]


def fair_probs(odds: Sequence[float], method: str = "power") -> list[float]:
    if method == "proportional":
        return fair_proportional(odds)
    if method == "power":
        return fair_power(odds)
    if method == "shin":
        return fair_shin(odds)
    raise ValueError(f"Okänd metod {method!r}, välj bland {METHODS}")


def consensus_probs(
    odds_per_bookmaker: Sequence[Sequence[float]],
    method: str = "power",
    weights: Sequence[float] | None = None,
) -> list[float]:
    """Viktat medelvärde av rättvisa sannolikheter från flera bolag.

    Ge skarpa marknader (Pinnacle, Betfair) högre vikt än vanliga bolag.
    """
    if not odds_per_bookmaker:
        raise ValueError("Inga odds angivna")
    weights = list(weights) if weights is not None else [1.0] * len(odds_per_bookmaker)
    if len(weights) != len(odds_per_bookmaker):
        raise ValueError("Antal vikter matchar inte antal bolag")
    n = len(odds_per_bookmaker[0])
    acc = [0.0] * n
    for odds, w in zip(odds_per_bookmaker, weights):
        for i, p in enumerate(fair_probs(odds, method)):
            acc[i] += w * p
    total = sum(acc)
    return [x / total for x in acc]
