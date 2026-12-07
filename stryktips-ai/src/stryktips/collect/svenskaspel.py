"""Hämta Stryktipsomgångar från Svenska Spels publika JSON-API.

Ändpunkter (inofficiella, odokumenterade, kan ändras utan förvarning):
    GET https://api.www.svenskaspel.se/draw/1/stryktipset/draws            öppna omgångar
    GET https://api.www.svenskaspel.se/draw/1/stryktipset/draws/{nr}       omgång: matcher,
        svenskaFolket (streck), startOdds, tioTidningarsTips, omsättning
    GET https://api.www.svenskaspel.se/draw/1/stryktipset/draws/{nr}/result
        rätt rad och utdelning per vinstgrupp (antal vinnare, belopp)

Den nyckelbelagda varianten /external/1/... kräver accesskey och används inte här.
Var snäll mot API:t: cacha allt och vänta mellan anropen. Kontrollera Svenska Spels
villkor innan något körs i skarp drift eller delas.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

BASE = "https://api.www.svenskaspel.se/draw/1/{product}/draws"
CACHE_DIR = Path(__file__).resolve().parents[3] / "data" / "raw" / "svenskaspel"
USER_AGENT = "stryktips-ai (privat analys)"


def _num(s) -> float | None:
    if s in (None, ""):
        return None
    try:
        return float(str(s).replace(" ", "").replace(",", "."))
    except ValueError:
        return None


def _get(url: str) -> dict | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def open_draws(product: str = "stryktipset") -> list[dict]:
    data = _get(BASE.format(product=product)) or {}
    return data.get("draws") or []


def fetch_draw(nr: int, product: str = "stryktipset", cache: Path = CACHE_DIR,
               delay: float = 0.4, refresh: bool = False) -> dict | None:
    """Omgång + resultat, cachat som en fil per omgång. None om omgången saknas."""
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / f"{product}_{nr}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8")) or None
    draw = (_get(f"{BASE.format(product=product)}/{nr}") or {}).get("draw")
    time.sleep(delay)
    result = None
    if draw:
        result = (_get(f"{BASE.format(product=product)}/{nr}/result") or {}).get("result")
        time.sleep(delay)
    payload = {"draw": draw, "result": result} if draw else {}
    # Spara bara avgjorda omgångar permanent, så att öppna omgångar hämtas om.
    if not draw or result:
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return payload or None


@dataclass
class DrawEvent:
    nr: int
    home: str
    away: str
    league: str
    kickoff: str
    streck: list[float] | None         # svenskaFolket i procent [1, X, 2]
    start_odds: list[float] | None     # Svenska Spels startodds
    tio_tidningar: list[int] | None    # antal tidningar som tippar 1/X/2
    outcome: int | None                # 0/1/2, None om ej avgjord/struken


@dataclass
class Draw:
    number: int
    close_time: str
    turnover_sek: float | None
    events: list[DrawEvent]
    payouts: dict[int, tuple[int, float]]   # antal rätt -> (vinnare, belopp per rad)

    @property
    def correct_row(self) -> str | None:
        if any(e.outcome is None for e in self.events):
            return None
        return "".join("1X2"[e.outcome] for e in self.events)


def parse(payload: dict) -> Draw | None:
    d = payload.get("draw") if payload else None
    if not d:
        return None
    res = payload.get("result") or {}
    outcomes = {
        ev["eventNumber"]: "1X2".index(ev["outcome"])
        for ev in res.get("events") or []
        if ev.get("outcome") in ("1", "X", "2") and not ev.get("cancelled")
    }
    events = []
    for e in d.get("drawEvents") or []:
        match = e.get("match") or {}
        parts = {p.get("type"): p.get("name") for p in match.get("participants") or []}
        sf = e.get("svenskaFolket") or {}
        so = e.get("startOdds") or {}
        tt = e.get("tioTidningarsTips") or {}
        streck = [_num(sf.get(k)) for k in ("one", "x", "two")]
        odds = [_num(so.get(k)) for k in ("one", "x", "two")]
        events.append(DrawEvent(
            nr=e["eventNumber"],
            home=parts.get("home") or e.get("eventDescription", "").split(" - ")[0],
            away=parts.get("away") or e.get("eventDescription", " - ").split(" - ")[-1],
            league=(match.get("league") or {}).get("name", ""),
            kickoff=match.get("matchStart", ""),
            streck=streck if all(v is not None for v in streck) else None,
            start_odds=odds if all(v and v > 1 for v in odds) else None,
            tio_tidningar=[tt.get(k) for k in ("one", "x", "two")] if tt else None,
            outcome=outcomes.get(e["eventNumber"]),
        ))
    payouts = {}
    for div in res.get("distribution") or []:
        name = div.get("name", "")
        if name.endswith("rätt"):
            k = int(name.split()[0])
            payouts[k] = (int(div.get("winners") or 0), _num(div.get("amount")) or 0.0)
    return Draw(
        number=d["drawNumber"],
        close_time=d.get("regCloseTime", ""),
        turnover_sek=_num(res.get("currentNetSale") or d.get("currentNetSale")),
        events=sorted(events, key=lambda e: e.nr),
        payouts=payouts,
    )


def fetch_range(first: int, last: int, **kw) -> list[Draw]:
    out = []
    for nr in range(first, last + 1):
        d = parse(fetch_draw(nr, **kw) or {})
        if d:
            out.append(d)
    return out


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Hämta Stryktipsomgångar till cache")
    ap.add_argument("forsta", type=int)
    ap.add_argument("sista", type=int)
    a = ap.parse_args()
    draws = fetch_range(a.forsta, a.sista)
    print(f"{len(draws)} omgångar, senaste {draws[-1].number if draws else '-'}")
