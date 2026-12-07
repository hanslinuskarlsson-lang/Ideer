"""Värdeanalys för Stryktipset: verklig sannolikhet jämfört med folkets streck.

Grundidé: Stryktipset är en pool. Vinsten för en rätt rad delas med alla andra som
har samma rad. Antalet andra vinnare är ungefär proportionellt mot produkten av
folkets streckprocent för radens tecken. Förväntat värde för 13 rätt är därför
proportionellt mot

    prod( p_verklig(tecken) / p_folk(tecken) )  =  prod( värdekvot )

En rad (eller ett tecken) med värdekvot > 1 är alltså underspelad.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

SIGNS = ("1", "X", "2")


@dataclass
class Match:
    nr: int
    home: str
    away: str
    p_true: list[float]   # [1, X, 2], summerar till 1
    p_folk: list[float]   # streckprocent som andel, summerar till ~1

    def value(self, i: int) -> float:
        """Värdekvot för tecken i (0=1, 1=X, 2=2)."""
        folk = max(self.p_folk[i], 1e-4)
        return self.p_true[i] / folk

    @property
    def values(self) -> list[float]:
        return [self.value(i) for i in range(3)]


@dataclass
class SystemPick:
    """Valda tecken per match, t.ex. {"1"} = spik, {"1","X"} = halvgardering."""
    picks: list[set[str]] = field(default_factory=list)

    @property
    def rows(self) -> int:
        return math.prod(len(p) for p in self.picks)


def normalize(values: list[float]) -> list[float]:
    s = sum(values)
    if s <= 0:
        raise ValueError("Summan måste vara positiv")
    return [v / s for v in values]


def row_probability(matches: list[Match], row: str) -> float:
    return math.prod(m.p_true[SIGNS.index(s)] for m, s in zip(matches, row))


def row_folk_share(matches: list[Match], row: str) -> float:
    return math.prod(m.p_folk[SIGNS.index(s)] for m, s in zip(matches, row))


def row_value(matches: list[Match], row: str) -> float:
    """Värdekvot för en hel rad. >1 betyder positivt förväntat värde
    *relativt en genomsnittsrad*, givet att poolen är stor."""
    return row_probability(matches, row) / max(row_folk_share(matches, row), 1e-30)


def estimated_13_payout(
    matches: list[Match],
    row: str,
    turnover_sek: float,
    row_price_sek: float = 1.0,
    share_13: float = 0.40,
    payout_ratio: float = 0.65,
) -> float:
    """Grov uppskattning av utdelning på 13 rätt för en given rad.

    Antaganden (kontrollera mot Svenska Spels aktuella regler):
    - payout_ratio: andel av omsättningen som betalas tillbaka.
    - share_13: andel av vinstpotten som går till 13 rätt.
    - Folkets streck speglar hur raderna faktiskt är spelade (oberoende matcher).
    Den egna raden räknas in som en extra vinnare.
    """
    rows_played = turnover_sek / row_price_sek
    others = rows_played * row_folk_share(matches, row)
    pot_13 = turnover_sek * payout_ratio * share_13
    return pot_13 / (others + 1.0)


def system_hit_probability(matches: list[Match], system: SystemPick) -> float:
    """Sannolikhet att systemet innehåller 13 rätt (fullt, oreducerat system)."""
    return math.prod(
        sum(m.p_true[SIGNS.index(s)] for s in picks)
        for m, picks in zip(matches, system.picks)
    )


def build_system(
    matches: list[Match],
    max_rows: int,
    min_value: float = 0.85,
    value_weight: float = 1.0,
) -> SystemPick:
    """Girig systembyggare för ett fullt (oreducerat) system.

    Målfunktion: log(träffchans) + value_weight * log(systemets värdekvot).
    value_weight = 0 ger det system som oftast träffar 13 rätt, högre värde
    styr mot underspelade tecken (färre träffar men högre utdelning).

    1. Starta med en spik per match: tecknet som maximerar p_verklig * värdekvot^value_weight.
    2. Lägg till det tecken som ger störst förbättring av målfunktionen per
       log(kostnadsökning), så länge antal rader <= max_rows och förbättringen är positiv.
       Tecken med värdekvot < min_value hoppas över.
    """
    picks = []
    for m in matches:
        best = max(range(3), key=lambda i: m.p_true[i] * m.value(i) ** value_weight)
        picks.append({SIGNS[best]})
    system = SystemPick(picks)

    def objective(sys: SystemPick) -> float:
        return math.log(system_hit_probability(matches, sys)) + value_weight * math.log(
            system_value(matches, sys)
        )

    current = objective(system)
    while True:
        best_gain, best_move, best_obj = 0.0, None, current
        for mi, (m, chosen) in enumerate(zip(matches, system.picks)):
            n = len(chosen)
            if n == 3 or system.rows // n * (n + 1) > max_rows:
                continue
            for i, s in enumerate(SIGNS):
                if s in chosen or m.value(i) < min_value:
                    continue
                chosen.add(s)
                obj = objective(system)
                chosen.discard(s)
                gain = (obj - current) / math.log((n + 1) / n)
                if gain > best_gain:
                    best_gain, best_move, best_obj = gain, (mi, s), obj
        if best_move is None:
            break
        mi, s = best_move
        system.picks[mi].add(s)
        current = best_obj
    return system


def system_rows(system: SystemPick):
    """Alla rader i ett fullt system, som strängar."""
    rows = [""]
    for picks in system.picks:
        rows = [r + s for r in rows for s in SIGNS if s in picks]
    return rows


def system_expected_13_return(
    matches: list[Match], system: SystemPick, turnover_sek: float, **kwargs
) -> float:
    """Förväntad återbetalning i kr från 13 rätt (lägre vinstgrupper ingår inte)."""
    return sum(
        row_probability(matches, r) * estimated_13_payout(matches, r, turnover_sek, **kwargs)
        for r in system_rows(system)
    )


def system_value(matches: list[Match], system: SystemPick) -> float:
    """Förväntad värdekvot för systemets vinnande rad, givet att den träffar.

    Viktat medelvärde av radvärdekvoter över alla rader i systemet, viktat med
    radernas sannolikhet. Beräknas per match (matcherna antas oberoende).
    """
    total = 1.0
    for m, picks in zip(matches, system.picks):
        idx = [SIGNS.index(s) for s in picks]
        covered = sum(m.p_true[i] for i in idx)
        total *= sum(m.p_true[i] * m.value(i) for i in idx) / covered
    return total
