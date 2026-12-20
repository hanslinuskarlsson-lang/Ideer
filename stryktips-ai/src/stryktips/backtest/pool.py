"""Poolmodell för Stryktipset: hur många vinnare blir det, och vad blir utdelningen?

Antaganden (Stryktipset enligt offentliga sammanställningar, kontrollera mot Svenska Spel):
- radpris 1 kr, 65 % av omsättningen betalas tillbaka
- vinstpotten fördelas 13 rätt 40 %, 12 rätt 15 %, 11 rätt 12 %, 10 rätt 25 % (8 % till fond)
- folkets rader är oberoende per match och följer streckprocenten
- en vinstgrupp som skulle ge under 15 kr per rad betalas inte ut, pengarna går till 13 rätt
  (syns tydligt i Svenska Spels utdelningsdata, t.ex. omgång 4703)
- jackpottar och miljongaranti ingår inte
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

PAYOUT_RATIO = 0.65
SHARES = {13: 0.40, 12: 0.15, 11: 0.12, 10: 0.25}
# Andel av potten (65 % av omsättningen) per vinstgrupp. Europatipset kontrollerat mot
# omgång 2560–2634: 13 rätt 39 %, 12 rätt 22 %, 11 rätt 12 %, 10 rätt 25 %.
PRODUCT_SHARES = {
    "stryktipset": SHARES,
    "europatipset": {13: 0.39, 12: 0.22, 11: 0.12, 10: 0.25},
}
# Typisk slutomsättning, används när omsättningen hittills är låg
TYPICAL_TURNOVER = {"stryktipset": 35_000_000, "europatipset": 8_000_000}


@dataclass
class PoolParams:
    turnover_sek: float = 45_000_000
    payout_ratio: float = PAYOUT_RATIO
    shares: dict | None = None
    min_payout: float = 15.0

    def share(self, k: int) -> float:
        return (self.shares or SHARES).get(k, 0.0)


def correct_count_dist(p_correct: np.ndarray) -> np.ndarray:
    """Poisson-binomial: fördelning av antal rätt.

    p_correct: (S, 13) sannolikhet att en folkrad har rätt tecken per match.
    Returnerar (S, 14) där kolumn k = P(k rätt).
    """
    S, n = p_correct.shape
    dist = np.zeros((S, n + 1))
    dist[:, 0] = 1.0
    for i in range(n):
        p = p_correct[:, i : i + 1]
        shifted = np.zeros_like(dist)
        shifted[:, 1:] = dist[:, :-1]
        dist = dist * (1 - p) + shifted * p
    return dist


def own_rows_by_correct(hit: np.ndarray, sizes: np.ndarray) -> np.ndarray:
    """Antal egna rader med k rätt i ett fullt system.

    hit:   (S, 13) 1 om utfallet finns bland systemets tecken i matchen
    sizes: (13,) antal tecken per match i systemet
    Returnerar (S, 14).
    """
    S, n = hit.shape
    poly = np.zeros((S, n + 1))
    poly[:, 0] = 1.0
    for i in range(n):
        c = hit[:, i : i + 1].astype(float)
        wrong = sizes[i] - c
        shifted = np.zeros_like(poly)
        shifted[:, 1:] = poly[:, :-1]
        poly = poly * wrong + shifted * c
    return poly


def system_return(
    outcomes: np.ndarray,      # (S, 13) int 0/1/2
    p_folk: np.ndarray,        # (13, 3)
    picks: np.ndarray,         # (13, 3) bool
    params: PoolParams,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Återbetalning i kr per scenario, varav från 13 rätt, samt egna rader per antal rätt (S, 14)."""
    S, n = outcomes.shape
    idx = np.arange(n)
    p_correct = p_folk[idx, outcomes]                 # (S, 13)
    hit = picks[idx, outcomes]                        # (S, 13)
    folk = correct_count_dist(p_correct) * params.turnover_sek
    own = own_rows_by_correct(hit, picks.sum(axis=1))
    pot = params.turnover_sek * params.payout_ratio
    ret = np.zeros(S)
    moved = np.zeros(S)  # pengar från grupper under minsta utdelning, flyttas till 13 rätt
    for k in (10, 11, 12):
        winners = folk[:, k] + own[:, k]
        per_row = np.where(winners > 0, pot * params.share(k) / np.maximum(winners, 1e-9), 0.0)
        too_low = per_row < params.min_payout
        moved += np.where(too_low, pot * params.share(k), 0.0)
        ret += own[:, k] * np.where(too_low, 0.0, per_row)
    winners13 = folk[:, 13] + own[:, 13]
    per_row13 = np.where(winners13 > 0, (pot * params.share(13) + moved) / np.maximum(winners13, 1e-9), 0.0)
    ret13 = own[:, 13] * per_row13
    return ret + ret13, ret13, own
