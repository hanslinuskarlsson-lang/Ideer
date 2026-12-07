"""Del B: simulerade Stryktipsomgångar på historiska matcher.

Varje lördag med minst 13 matcher klockan 15:00 i Premier League, Championship
och League One blir en omgång (Premier League prioriteras, sedan Championship).

Det finns ingen öppen historik över folkets streck. Därför används en
**folkmodell**: Bet365:s tidiga odds (det en vanlig spelare ser), förvrängda med

    p_folk ∝ p_bas^gamma · (draw_factor om X) · exp(sigma · brus)

gamma > 1 = folket överspelar favoriter, draw_factor < 1 = folket understreckar
kryss. Resultatet beror helt på hur väl folkmodellen stämmer, så flera scenarier
körs. När riktig streckhistorik finns (Svenska Spels API) ska den ersätta modellen.
"""

from __future__ import annotations

import datetime as dt
import random
from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np

from ..odds import fair_probs
from ..value import SIGNS, Match, build_system
from .data import HistMatch
from .pool import PoolParams, system_return

LEAGUE_PRIORITY = {"E0": 0, "E1": 1, "E2": 2}


@dataclass
class FolkModel:
    name: str
    gamma: float = 1.0
    draw_factor: float = 1.0
    sigma: float = 0.0
    truth: bool = False  # kontroll: folket streckar exakt efter Pinnacles stängningsodds

    def streck(self, base: list[float], rng: random.Random) -> list[float]:
        raw = []
        for i, p in enumerate(base):
            v = p**self.gamma
            if i == 1:
                v *= self.draw_factor
            if self.sigma:
                v *= float(np.exp(rng.gauss(0, self.sigma)))
            raw.append(v)
        s = sum(raw)
        return [v / s for v in raw]


FOLK_SCENARIOS = [
    FolkModel("Kontroll: folk = sanning", truth=True),
    FolkModel("Neutralt folk", 1.0, 1.0, 0.0),
    FolkModel("Typiskt folk", 1.2, 0.85, 0.15),
    FolkModel("Snedvridet folk", 1.4, 0.75, 0.25),
]


@dataclass
class Strategy:
    name: str
    max_rows: int = 96
    value_weight: float = 1.0
    min_value: float = 0.85


STRATEGIES = [
    Strategy("Säker (värdevikt 0)", 96, 0.0, 0.0),
    Strategy("Balans (värdevikt 1)", 96, 1.0),
    Strategy("Värde (värdevikt 2)", 96, 2.0),
    Strategy("Hårt värde (värdevikt 3)", 96, 3.0),
]


@dataclass
class Round:
    date: dt.date
    matches: list[HistMatch]


def build_rounds(matches: list[HistMatch], seed: int = 1) -> list[Round]:
    by_date: dict[dt.date, list[HistMatch]] = defaultdict(list)
    for m in matches:
        if m.date.weekday() == 5 and m.time == "15:00" and "b365_open" in m.odds:
            by_date[m.date].append(m)
    rng = random.Random(seed)
    rounds = []
    for date in sorted(by_date):
        pool = by_date[date]
        if len(pool) < 13:
            continue
        rng.shuffle(pool)
        pool.sort(key=lambda m: LEAGUE_PRIORITY.get(m.league, 9))
        rounds.append(Round(date, pool[:13]))
    return rounds


@dataclass
class Result:
    folk: str
    strategy: str
    rounds: int = 0
    cost: float = 0.0
    realized: float = 0.0
    expected: float = 0.0
    expected13: float = 0.0
    hits: dict = field(default_factory=lambda: {10: 0, 11: 0, 12: 0, 13: 0})
    best_win: float = 0.0
    hit_prob_13: float = 0.0
    per_season: dict = field(default_factory=lambda: defaultdict(lambda: [0.0, 0.0]))

    def as_dict(self) -> dict:
        return {
            "folk": self.folk,
            "strategy": self.strategy,
            "rounds": self.rounds,
            "cost": self.cost,
            "realized_return": self.realized,
            "realized_roi": self.realized / self.cost if self.cost else 0,
            "expected_roi": self.expected / self.cost if self.cost else 0,
            "expected_roi_13": self.expected13 / self.cost if self.cost else 0,
            "rounds_with_10plus": self.hits[10],
            "rounds_with_11plus": self.hits[11],
            "rounds_with_12plus": self.hits[12],
            "rounds_with_13": self.hits[13],
            "best_win": self.best_win,
            "avg_p13": self.hit_prob_13 / self.rounds if self.rounds else 0,
            "per_season": {k: {"cost": v[0], "return": v[1]} for k, v in sorted(self.per_season.items())},
        }


def run(
    rounds: list[Round],
    folk_models=FOLK_SCENARIOS,
    strategies=STRATEGIES,
    params: PoolParams | None = None,
    sims: int = 4000,
    seed: int = 7,
) -> list[Result]:
    params = params or PoolParams()
    results = {(f.name, s.name): Result(f.name, s.name) for f in folk_models for s in strategies}
    np_rng = np.random.default_rng(seed)

    for r_i, rnd in enumerate(rounds):
        p_true = np.array([fair_probs(m.odds["pinnacle_close"], "power") for m in rnd.matches])
        actual = np.array([[m.result for m in rnd.matches]])
        cum = p_true.cumsum(axis=1)
        u = np_rng.random((sims, 13, 1))
        sim_outcomes = (u > cum[None, :, :]).sum(axis=2).clip(0, 2)

        for f in folk_models:
            rng = random.Random(seed * 100_003 + r_i)
            if f.truth:
                p_folk = p_true.copy()
            else:
                p_folk = np.array([
                    f.streck(fair_probs(m.odds["b365_open"], "proportional"), rng) for m in rnd.matches
                ])
            vm = [
                Match(i + 1, m.home, m.away, list(p_true[i]), list(p_folk[i]))
                for i, m in enumerate(rnd.matches)
            ]
            for s in strategies:
                system = build_system(vm, max_rows=s.max_rows, min_value=s.min_value,
                                      value_weight=s.value_weight)
                picks = np.array([[sg in p for sg in SIGNS] for p in system.picks])
                real_ret, _, own = system_return(actual, p_folk, picks, params)
                exp_ret, exp13, _ = system_return(sim_outcomes, p_folk, picks, params)
                res = results[(f.name, s.name)]
                res.rounds += 1
                res.cost += system.rows
                res.realized += float(real_ret[0])
                res.expected += float(exp_ret.mean())
                res.expected13 += float(exp13.mean())
                res.best_win = max(res.best_win, float(real_ret[0]))
                res.hit_prob_13 += float(np.prod((p_true * picks).sum(axis=1)))
                best = max((k for k in range(13, 9, -1) if own[0, k] > 0), default=0)
                for k in (10, 11, 12, 13):
                    if best >= k:
                        res.hits[k] += 1
                season = rnd.matches[0].season
                res.per_season[season][0] += system.rows
                res.per_season[season][1] += float(real_ret[0])
    return list(results.values())
