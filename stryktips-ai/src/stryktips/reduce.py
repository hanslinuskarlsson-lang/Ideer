"""Reducerade system, viktade på värde.

Utgångspunkten är ett fullt grundsystem (garderingar per match). Av dess rader väljs
ett mindre antal på ett av tre sätt:

- "varde":   de rader som har högst förväntad utdelning (EV) per rad, med hänsyn till
             folkets streck, vinstgruppernas storlek och 15-kronorsregeln.
- "blandat": girigt val som väger EV mot täckning, alltså chansen att minst en rad
             får 12 rätt (eller annat mål). Reglaget `sakerhet` går från 0 (bara EV) till
             1 (bara täckning). Täckning ger fler 12- och 11-rättare, EV ger färre men
             större vinster.
- "garanti": klassisk reducering med garanti: om alla matcher slutar inom grundsystemets
             tecken har minst en rad 12 rätt (radie 1) eller 11 rätt (radie 2). Bland
             raderna som ger samma täckning väljs de med högst EV.

EV per rad räknas så här, med poolmodellen (backtest/pool.py):
- 13 och 12 rätt exakt: raden själv och dess 26 grannar (ett fel) som utfall, med
  folkets antal vinnare och 15-kronorsregeln för just det utfallet.
- 11 och 10 rätt med Monte Carlo. Där är utdelningarna små och jämna, så bruset är litet.
Att räkna 13 och 12 rätt med Monte Carlo ger systematiskt för höga EV: de rader som råkar
sammanfalla med ett sällsynt dragit utfall får hela potten och väljs sedan ut.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np

from .backtest.pool import PRODUCT_SHARES, PoolParams, correct_count_dist
from .value import SIGNS, Match, SystemPick

MAX_BASE_ROWS = 60_000


@dataclass
class Reduced:
    rows: np.ndarray            # (N, 13) int 0/1/2
    ev_per_row: np.ndarray      # (N,) förväntad utdelning i kr per rad
    p_best: dict                # sannolikhet att bästa raden har minst k rätt, k=10..13
    expected_return: float      # förväntad återbetalning i kr för hela systemet
    base_rows: int

    def as_strings(self) -> list[str]:
        return ["".join(SIGNS[i] for i in r) for r in self.rows]


def base_rows(system: SystemPick) -> np.ndarray:
    opts = [[SIGNS.index(s) for s in SIGNS if s in p] for p in system.picks]
    n = int(np.prod([len(o) for o in opts]))
    if n > MAX_BASE_ROWS:
        raise ValueError(f"Grundsystemet har {n} rader, max {MAX_BASE_ROWS}")
    return np.array(list(itertools.product(*opts)), dtype=np.int8)


def payout_table(p_folk: np.ndarray, outcomes: np.ndarray, params: PoolParams) -> np.ndarray:
    """Utdelning per rad (kr) för varje utfall och antal rätt: (S, 14)."""
    S, n = outcomes.shape
    folk = correct_count_dist(p_folk[np.arange(n), outcomes]) * params.turnover_sek
    pot = params.turnover_sek * params.payout_ratio
    pay = np.zeros((S, 14))
    moved = np.zeros(S)
    for k in (10, 11, 12):
        a = pot * params.share(k) / np.maximum(folk[:, k] + 1, 1.0)
        low = a < params.min_payout
        moved += np.where(low, pot * params.share(k), 0.0)
        pay[:, k] = np.where(low, 0.0, a)
    pay[:, 13] = (pot * params.share(13) + moved) / np.maximum(folk[:, 13] + 1, 1.0)
    return pay


def _amounts(p_folk: np.ndarray, outcomes: np.ndarray, params: PoolParams) -> tuple[np.ndarray, np.ndarray]:
    """Utdelning per rad för 13 och 12 rätt givet utfallen (O, 13). Returnerar (pay13, pay12)."""
    pay = payout_table(p_folk, outcomes, params)
    return pay[:, 13], pay[:, 12]


def exact_ev_13_12(rows: np.ndarray, p_true: np.ndarray, p_folk: np.ndarray, params: PoolParams) -> np.ndarray:
    """Exakt förväntad utdelning från 13 och 12 rätt per rad."""
    R, n = rows.shape
    idx = np.arange(n)
    p_row = p_true[idx, rows].prod(axis=1)                       # (R,)
    pay13, _ = _amounts(p_folk, rows, params)
    ev = p_row * pay13
    for i in range(n):
        for d in (1, 2):
            nb = rows.copy()
            nb[:, i] = (nb[:, i] + d) % 3
            p_nb = p_row / p_true[i, rows[:, i]] * p_true[i, nb[:, i]]
            _, pay12 = _amounts(p_folk, nb, params)
            ev += p_nb * pay12
    return ev


def sample_outcomes(p_true: np.ndarray, sims: int, rng: np.random.Generator) -> np.ndarray:
    cum = p_true.cumsum(axis=1)
    return (rng.random((sims, p_true.shape[0], 1)) > cum[None]).sum(axis=2).clip(0, 2).astype(np.int8)


def _correct(rows: np.ndarray, outcomes: np.ndarray) -> np.ndarray:
    """Antal rätt för varje rad och utfall: (R, S) uint8."""
    out = np.zeros((rows.shape[0], outcomes.shape[0]), dtype=np.uint8)
    for i in range(rows.shape[1]):
        out += rows[:, i : i + 1] == outcomes[None, :, i]
    return out


def _cover_greedy(rows: np.ndarray, radius: int, ev: np.ndarray) -> list[int]:
    """Girig täckning av grundsystemet: varje rad ska ha en vald rad inom `radius` fel."""
    R = rows.shape[0]
    index = {r.tobytes(): i for i, r in enumerate(rows)}
    alts = [sorted(set(rows[:, i].tolist())) for i in range(rows.shape[1])]
    neigh = []
    for r in rows:
        ids = {index[r.tobytes()]}
        frontier = [r]
        for _ in range(radius):
            nxt = []
            for x in frontier:
                for i in range(len(x)):
                    for a in alts[i]:
                        if a != x[i]:
                            y = x.copy()
                            y[i] = a
                            j = index.get(y.tobytes())
                            if j is not None and j not in ids:
                                ids.add(j)
                                nxt.append(y)
            frontier = nxt
        neigh.append(np.fromiter(ids, dtype=np.int64))
    uncovered = np.ones(R, dtype=bool)
    evn = ev / max(ev.max(), 1e-12)
    chosen = []
    while uncovered.any():
        gains = np.array([uncovered[n].sum() for n in neigh], dtype=float) + 0.5 * evn
        best = int(gains.argmax())
        chosen.append(best)
        uncovered[neigh[best]] = False
    return chosen


def reduce_system(
    matches: list[Match],
    system: SystemPick,
    max_rows: int = 96,
    mode: str = "blandat",
    safety: float = 0.5,
    target: int = 12,
    radius: int = 1,
    turnover_sek: float = 40_000_000,
    sims: int = 2000,
    seed: int = 1,
    product: str = "stryktipset",
) -> Reduced:
    rng = np.random.default_rng(seed)
    p_true = np.array([m.p_true for m in matches])
    p_folk = np.array([m.p_folk for m in matches])
    rows = base_rows(system)
    outcomes = sample_outcomes(p_true, sims, rng)
    params = PoolParams(turnover_sek=turnover_sek, shares=PRODUCT_SHARES[product])
    pay = payout_table(p_folk, outcomes, params)
    C = _correct(rows, outcomes)                                   # (R, S)
    low = pay.copy()
    low[:, 12:] = 0.0                                              # bara 10 och 11 rätt från MC
    ev = np.take_along_axis(low, C.T.astype(np.int64), axis=1).T.mean(axis=1)
    ev += exact_ev_13_12(rows, p_true, p_folk, params)

    if mode == "varde":
        chosen = list(np.argsort(-ev)[:max_rows])
    elif mode == "garanti":
        chosen = _cover_greedy(rows, radius, ev)
    elif mode == "blandat":
        hit = C >= target
        covered = np.zeros(C.shape[1], dtype=bool)
        evn = ev / max(ev.max(), 1e-12)
        first = hit.sum(axis=1)
        c0 = max(first.max(), 1)
        chosen, taken = [], np.zeros(len(rows), dtype=bool)
        for _ in range(min(max_rows, len(rows))):
            dcov = (hit & ~covered[None, :]).sum(axis=1) / c0
            gain = (1 - safety) * evn + safety * dcov
            gain[taken] = -1
            b = int(gain.argmax())
            chosen.append(b)
            taken[b] = True
            covered |= hit[b]
    else:
        raise ValueError(f"Okänt läge {mode!r}")

    chosen = np.array(chosen, dtype=np.int64)
    best = C[chosen].max(axis=0)
    total = float(ev[chosen].sum())
    p_best = {k: float((best >= k).mean()) for k in (10, 11, 12)}
    p_best[13] = float(p_true[np.arange(p_true.shape[0]), rows[chosen]].prod(axis=1).sum())  # exakt
    return Reduced(
        rows=rows[chosen],
        ev_per_row=ev[chosen],
        p_best=p_best,
        expected_return=float(total),
        base_rows=len(rows),
    )


# --- Export till Svenska Spels "Externa systemspel" ---
# Filspecifikation (Svenska Spels hjälpartikel, spela.svenskaspel.se/stryktipset/externa-systemspel):
# ren textfil, första raden = produkt, sedan en rad per spel: E,1,X,2,... för enkelrader
# eller M96,1X,2,... för matematiska system. Enkelrader och M-system får inte blandas.
# Max 10 000 enkelrader eller 1 000 M-system, max insats 20 000 kr.

PRODUCTS = {"stryktipset": "Stryktipset", "europatipset": "Europatipset", "topptipset": "Topptipset"}


def export_single_rows(rows, product: str = "stryktipset") -> str:
    """Enkelrader. `rows` är strängar som '1X21...' eller (N, 13)-array med 0/1/2."""
    lines = [PRODUCTS[product]]
    for r in rows:
        signs = r if isinstance(r, str) else "".join(SIGNS[int(i)] for i in r)
        if len(signs) != 13 or any(c not in "1X2" for c in signs):
            raise ValueError(f"Ogiltig rad: {signs}")
        lines.append("E," + ",".join(signs))
    if len(lines) - 1 > 10_000:
        raise ValueError("Max 10 000 enkelrader per fil")
    return "\n".join(lines) + "\n"


def export_m_system(system: SystemPick, product: str = "stryktipset") -> str:
    """Ett fullt system som M-system, t.ex. M96,1X,2,1X2,..."""
    cells = ["".join(s for s in SIGNS if s in p) for p in system.picks]
    return f"{PRODUCTS[product]}\nM{system.rows}," + ",".join(cells) + "\n"
