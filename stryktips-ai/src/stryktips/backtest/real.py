"""Del C: backtest på riktiga Stryktipsomgångar.

Data:
- Svenska Spel: matcher, folkets slutliga streck, startodds, rätt rad, faktisk utdelning.
- football-data.co.uk: Pinnacles stängningsodds för engelska och skotska ligor,
  kopplade till kupongens matcher på datum och lagnamn.

Verklig sannolikhet = Pinnacles stängningsodds (power) när matchen kunde kopplas,
annars Svenska Spels startodds (power). Utdelning = den faktiska utdelningen per rad.
"""

from __future__ import annotations

import datetime as dt
import difflib
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ..collect.svenskaspel import CACHE_DIR, Draw, parse
from ..odds import fair_probs
from ..value import SIGNS, Match, build_system
from .data import HistMatch
from .pool import PoolParams, correct_count_dist, own_rows_by_correct, system_return
from .simulate import STRATEGIES, Strategy

ALIASES = {
    "manchester city": "man city", "manchester united": "man united", "manchester utd": "man united",
    "wolverhampton": "wolves", "wolverhampton wanderers": "wolves", "nottingham forest": "nott'm forest",
    "nottingham": "nott'm forest", "sheffield wednesday": "sheffield weds", "sheffield united": "sheffield united",
    "queens park rangers": "qpr", "west bromwich": "west brom", "west bromwich albion": "west brom",
    "tottenham hotspur": "tottenham", "brighton & hove albion": "brighton", "brighton hove": "brighton",
    "newcastle united": "newcastle", "leeds united": "leeds", "leicester city": "leicester",
    "west ham united": "west ham", "afc bournemouth": "bournemouth", "milton keynes dons": "milton keynes dons",
    "mk dons": "milton keynes dons", "peterborough united": "peterborough", "oxford united": "oxford",
    "cambridge united": "cambridge", "bristol rovers": "bristol rvs", "accrington stanley": "accrington",
    "huddersfield town": "huddersfield", "ipswich town": "ipswich", "luton town": "luton",
    "norwich city": "norwich", "stoke city": "stoke", "swansea city": "swansea", "cardiff city": "cardiff",
    "hull city": "hull", "coventry city": "coventry", "birmingham city": "birmingham",
    "preston north end": "preston", "blackburn rovers": "blackburn", "derby county": "derby",
    "plymouth argyle": "plymouth", "charlton athletic": "charlton", "wycombe wanderers": "wycombe",
    "bolton wanderers": "bolton", "lincoln city": "lincoln", "exeter city": "exeter",
    "shrewsbury town": "shrewsbury", "northampton town": "northampton", "rotherham united": "rotherham",
    "wigan athletic": "wigan", "burton albion": "burton", "crawley town": "crawley",
    "stevenage borough": "stevenage", "barnsley fc": "barnsley", "doncaster rovers": "doncaster",
    "queens pr": "qpr", "manchester c": "man city", "manchester u": "man united",
    "bristol c": "bristol city", "sheffield w": "sheffield weds", "sheffield u": "sheffield united",
    "nottingham f": "nott'm forest", "west brom": "west brom", "milton keynes": "milton keynes dons",
    "celtic fc": "celtic", "glasgow rangers": "rangers", "heart of midlothian": "hearts",
}


def _norm(name: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"\b(fc|afc|cf)\b", "", s).strip()
    s = re.sub(r"\s+", " ", s)
    return ALIASES.get(s, ALIASES.get(name.lower().strip(), s))


def _sim(a: str, b: str) -> float:
    a, b = _norm(a), _norm(b)
    if a == b:
        return 1.0
    if a.startswith(b) or b.startswith(a):
        return 0.9
    return difflib.SequenceMatcher(None, a, b).ratio()


def load_draws(cache: Path = CACHE_DIR) -> list[Draw]:
    out = []
    for p in sorted(cache.glob("stryktipset_*.json")):
        d = parse(json.loads(p.read_text(encoding="utf-8")) or {})
        if d:
            out.append(d)
    return sorted(out, key=lambda d: d.number)


def link_odds(draws: list[Draw], hist: list[HistMatch]) -> dict[tuple[int, int], HistMatch]:
    """Koppla kupongmatcher till football-data-matcher på datum och lagnamn."""
    by_date: dict[dt.date, list[HistMatch]] = defaultdict(list)
    for m in hist:
        by_date[m.date].append(m)
    links = {}
    for d in draws:
        for e in d.events:
            if not e.kickoff:
                continue
            day = dt.date.fromisoformat(e.kickoff[:10])
            cands = by_date.get(day, []) + by_date.get(day - dt.timedelta(days=1), [])
            best, score = None, 0.0
            for m in cands:
                s = min(_sim(e.home, m.home), _sim(e.away, m.away))
                if s > score:
                    best, score = m, s
            if best and score >= 0.75:
                links[(d.number, e.nr)] = best
    return links


@dataclass
class RealResult:
    strategy: str
    rounds: int = 0
    cost: float = 0.0
    realized: float = 0.0
    expected: float = 0.0
    expected13: float = 0.0
    realized13: float = 0.0
    hit13_draws: list = field(default_factory=list)
    sim_returns: list = field(default_factory=list)
    real_returns: list = field(default_factory=list)
    hits: dict = field(default_factory=lambda: {10: 0, 11: 0, 12: 0, 13: 0})
    best_win: float = 0.0
    per_year: dict = field(default_factory=lambda: defaultdict(lambda: [0.0, 0.0]))

    def spread(self, reps: int = 4000, seed: int = 5) -> dict:
        """Hur stor spridning ger slumpen? Dra ett simulerat utfall per omgång, summera,
        upprepa. Jämför det faktiska resultatet med fördelningen."""
        if not self.sim_returns:
            return {}
        rng = np.random.default_rng(seed)
        sims = np.stack(self.sim_returns)                 # (omgångar, S)
        pick = rng.integers(0, sims.shape[1], size=(reps, sims.shape[0]))
        totals = sims[np.arange(sims.shape[0]), pick].sum(axis=1) / self.cost
        return {
            "roi_p10": float(np.percentile(totals, 10)),
            "roi_median": float(np.median(totals)),
            "roi_p90": float(np.percentile(totals, 90)),
            "share_below_realized": float((totals < self.realized / self.cost).mean()),
        }

    def as_dict(self) -> dict:
        return {
            "strategy": self.strategy, "rounds": self.rounds, "cost": self.cost,
            "model_spread": self.spread(),
            "realized_return": self.realized,
            "realized_roi": self.realized / self.cost if self.cost else 0,
            "expected_roi": self.expected / self.cost if self.cost else 0,
            "realized_roi_10_12": (self.realized - self.realized13) / self.cost if self.cost else 0,
            "expected_roi_10_12": (self.expected - self.expected13) / self.cost if self.cost else 0,
            "expected_roi_13": self.expected13 / self.cost if self.cost else 0,
            "hit13_draws": self.hit13_draws,
            "rounds_with_10plus": self.hits[10], "rounds_with_11plus": self.hits[11],
            "rounds_with_12plus": self.hits[12], "rounds_with_13": self.hits[13],
            "best_win": self.best_win,
            "per_year": {k: {"cost": v[0], "return": v[1]} for k, v in sorted(self.per_year.items())},
        }


def run_real(draws: list[Draw], hist: list[HistMatch], strategies: list[Strategy] = STRATEGIES,
             sims: int = 3000, seed: int = 11) -> dict:
    links = link_odds(draws, hist)
    rng = np.random.default_rng(seed)
    results = {s.name: RealResult(s.name) for s in strategies}
    pool_check = {k: [] for k in (10, 11, 12, 13)}
    amount_check = {k: [] for k in (10, 11, 12, 13)}
    value_of_correct = []
    used = linked_events = 0
    streck_vs_truth = []  # (p_true, p_folk, utfall) per tecken, för att se var folket har fel

    for d in draws:
        if d.correct_row is None or len(d.events) != 13 or not d.turnover_sek or len(d.payouts) < 4:
            continue
        if any(e.streck is None for e in d.events):
            continue
        p_true, ok = [], True
        for e in d.events:
            link = links.get((d.number, e.nr))
            if link:
                p_true.append(fair_probs(link.odds["pinnacle_close"], "power"))
                linked_events += 1
            elif e.start_odds:
                p_true.append(fair_probs(e.start_odds, "power"))
            else:
                ok = False
                break
        if not ok:
            continue
        used += 1
        p_true = np.array(p_true)
        p_folk = np.array([np.array(e.streck) / sum(e.streck) for e in d.events])
        outcome = np.array([[e.outcome for e in d.events]])
        for i in range(13):
            for j in range(3):
                streck_vs_truth.append((p_true[i, j], p_folk[i, j], int(outcome[0, i] == j)))

        # Poolmodellens förutsägelse av antal vinnare mot det faktiska antalet.
        idx = np.arange(13)
        pred = correct_count_dist(p_folk[idx, outcome])[0] * d.turnover_sek
        for k in pool_check:
            actual_w = d.payouts.get(k, (0, 0))[0]
            pool_check[k].append((pred[k], actual_w))
        # Förutsagd utdelning per rad (med 15-kronorsregeln) mot faktisk utdelning.
        pot = d.turnover_sek * PoolParams().payout_ratio
        moved = 0.0
        amounts = {}
        for k in (10, 11, 12):
            a = pot * PoolParams().share(k) / max(pred[k], 1.0)
            if a < 15:
                moved += pot * PoolParams().share(k)
                a = 0.0
            amounts[k] = a
        amounts[13] = (pot * PoolParams().share(13) + moved) / max(pred[13], 1.0)
        for k, a in amounts.items():
            amount_check[k].append((a, d.payouts.get(k, (0, 0.0))[1]))
        value_of_correct.append(float(np.prod(p_true[idx, outcome[0]] / p_folk[idx, outcome[0]])))

        vm = [Match(i + 1, e.home, e.away, list(p_true[i]), list(p_folk[i])) for i, e in enumerate(d.events)]
        cum = p_true.cumsum(axis=1)
        sim_out = (rng.random((sims, 13, 1)) > cum[None]).sum(axis=2).clip(0, 2)
        params = PoolParams(turnover_sek=d.turnover_sek)
        year = d.close_time[:4]
        for s in strategies:
            system = build_system(vm, max_rows=s.max_rows, min_value=s.min_value, value_weight=s.value_weight)
            picks = np.array([[sg in p for sg in SIGNS] for p in system.picks])
            own = own_rows_by_correct(picks[idx, outcome], picks.sum(axis=1))[0]
            won = sum(own[k] * d.payouts.get(k, (0, 0.0))[1] for k in (10, 11, 12, 13))
            exp_ret, exp13, _ = system_return(sim_out, p_folk, picks, params)
            r = results[s.name]
            r.rounds += 1
            r.cost += system.rows
            r.realized += won
            r.expected += float(exp_ret.mean())
            r.expected13 += float(exp13.mean())
            r.sim_returns.append(exp_ret)
            r.real_returns.append(won)
            won13 = own[13] * d.payouts.get(13, (0, 0.0))[1]
            r.realized13 += won13
            if own[13] > 0:
                r.hit13_draws.append({"draw": d.number, "row": d.correct_row, "payout": won13,
                                      "winners": d.payouts.get(13, (0, 0))[0]})
            r.best_win = max(r.best_win, won)
            best = max((k for k in range(13, 9, -1) if own[k] > 0), default=0)
            for k in (10, 11, 12, 13):
                if best >= k:
                    r.hits[k] += 1
            r.per_year[year][0] += system.rows
            r.per_year[year][1] += won

    pool_summary = {}
    for k, pairs in pool_check.items():
        ratios = [a / p for p, a in pairs if p > 0.5 and a > 0]
        am = amount_check[k]
        zero_agree = sum((p == 0) == (a == 0) for p, a in am) / len(am) if am else None
        amt_ratios = [a / p for p, a in am if p > 0 and a > 0]
        pool_summary[k] = {
            "median_actual_over_predicted": float(np.median(ratios)) if ratios else None,
            "draws": len(ratios),
            "payout_median_actual_over_predicted": float(np.median(amt_ratios)) if amt_ratios else None,
            "zero_payout_agreement": zero_agree,
        }

    # Folkets fel: hur ofta slår tecknet in, grupperat på värdekvot.
    bins = [(0, 0.8), (0.8, 0.95), (0.95, 1.05), (1.05, 1.2), (1.2, 1.5), (1.5, 99)]
    value_bins = []
    arr = np.array(streck_vs_truth) if streck_vs_truth else np.zeros((0, 3))
    for lo, hi in bins:
        if not len(arr):
            break
        v = arr[:, 0] / np.maximum(arr[:, 1], 1e-4)
        m = (v >= lo) & (v < hi)
        n = int(m.sum())
        if n:
            value_bins.append({
                "range": f"{lo:.2f}-{hi:.2f}" if hi < 99 else f">{lo:.2f}", "n": n,
                "p_true": float(arr[m, 0].mean()), "p_folk": float(arr[m, 1].mean()),
                "actual": float(arr[m, 2].mean()),
            })

    return {
        "draws_total": len(draws),
        "draws_used": used,
        "first_draw": next((d.number for d in draws), None),
        "last_draw": draws[-1].number if draws else None,
        "events_with_pinnacle": linked_events,
        "events_total": used * 13,
        "pool_model_check": pool_summary,
        "median_value_of_correct_row": float(np.median(value_of_correct)) if value_of_correct else None,
        "value_bins": value_bins,
        "results": [r.as_dict() for r in results.values()],
    }
