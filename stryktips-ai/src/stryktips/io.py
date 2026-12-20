"""Läs in en omgång från CSV.

Kolumner:
    nr, hemma, borta, streck_1, streck_x, streck_2   (streck i procent)
plus odds från ett eller flera bolag:
    odds_1, odds_x, odds_2                           (ett bolag)
    odds_<bolag>_1, odds_<bolag>_x, odds_<bolag>_2   (flera bolag, t.ex. odds_pinnacle_1)

Valfritt: vikt per bolag via argumentet `weights`, t.ex. {"pinnacle": 3, "unibet": 1}.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from .odds import consensus_probs
from .value import Match, normalize

_ODDS_RE = re.compile(r"^odds_(?:(?P<book>[a-z0-9]+)_)?(?P<sign>[1x2])$")


def _bookmakers(fieldnames: list[str]) -> list[str]:
    books: dict[str, set[str]] = {}
    for f in fieldnames:
        m = _ODDS_RE.match(f.strip().lower())
        if m:
            books.setdefault(m.group("book") or "", set()).add(m.group("sign"))
    complete = [b for b, signs in books.items() if signs == {"1", "x", "2"}]
    if not complete:
        raise ValueError("Hittar inga kompletta oddskolumner (odds_1/odds_x/odds_2)")
    return sorted(complete)


def _col(book: str, sign: str) -> str:
    return f"odds_{book}_{sign}" if book else f"odds_{sign}"


def load_round(
    path: str | Path,
    method: str = "power",
    weights: dict[str, float] | None = None,
) -> list[Match]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items()} for r in reader]
        fields = [f.strip().lower() for f in reader.fieldnames or []]

    books = _bookmakers(fields)
    weights = weights or {}
    matches = []
    for r in rows:
        odds_sets, w = [], []
        for b in books:
            vals = [r.get(_col(b, s), "") for s in ("1", "x", "2")]
            if all(vals):
                odds_sets.append([float(v.replace(",", ".")) for v in vals])
                w.append(weights.get(b, 1.0))
        if not odds_sets:
            raise ValueError(f"Match {r.get('nr')}: saknar odds")
        p_true = consensus_probs(odds_sets, method=method, weights=w)
        streck = [float(r[f"streck_{s}"].replace(",", ".")) for s in ("1", "x", "2")]
        matches.append(
            Match(
                nr=int(r["nr"]),
                home=r["hemma"],
                away=r["borta"],
                p_true=p_true,
                p_folk=normalize(streck),
            )
        )
    matches.sort(key=lambda m: m.nr)
    return matches


def load_svenskaspel(draw_number: int | None = None, method: str = "power",
                     product: str = "stryktipset") -> tuple[list[Match], float]:
    """Läs en omgång direkt från Svenska Spels API (öppen omgång om inget nummer ges).

    Verklig sannolikhet tas från Svenska Spels egna odds (startOdds), som är mjukare än
    Pinnacles. Returnerar matcherna och omsättningen hittills.
    """
    from .collect.svenskaspel import fetch_draw, open_draws, parse
    from .odds import fair_probs

    if draw_number is None:
        draws = open_draws(product)
        if not draws:
            raise ValueError(f"Ingen öppen omgång av {product.capitalize()} just nu")
        payload = {"draw": draws[0], "result": None}
    else:
        payload = fetch_draw(draw_number, product=product) or {}
    d = parse(payload)
    if not d:
        raise ValueError("Hittade ingen omgång")
    ms = []
    for e in d.events:
        if not e.streck or not e.start_odds:
            raise ValueError(f"Match {e.nr} saknar streck eller odds")
        ms.append(Match(nr=e.nr, home=e.home, away=e.away, p_true=fair_probs(e.start_odds, method),
                        p_folk=normalize(e.streck)))
    return ms, d.turnover_sek or 0.0
