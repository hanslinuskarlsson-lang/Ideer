"""Hämta öppna omgångar av Stryktipset och Europatipset från Svenska Spel och spara som JSON bredvid webbsidan.

Körs av GitHub Actions (.github/workflows/pages.yml) före varje publicering:

    python3 stryktips-ai/web/fetch_live.py _site/stryktips/data/omgang.json

Sidan läser filen från sin egen webbplats, eftersom webbläsare inte får anropa
Svenska Spels API direkt från en annan domän. Bara standardbiblioteket används.
Misslyckas hämtningen skrivs en fil utan omgångar, så att publiceringen ändå går igenom.
"""

import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from market_odds import add_market_odds  # noqa: E402

URL = "https://api.www.svenskaspel.se/draw/1/{product}/draws"
PRODUCTS = ("stryktipset", "europatipset")
# Odds hämtas varje körning de sista timmarna före spelstopp, och en gång på morgonen
# (06 UTC) så många dagar före spelstopp. Europatipset har två omgångar i veckan och fler
# ligor, därför kortare fönster. Ungefär 100 krediter i veckan, gratisnivån har 500 i månaden.
ODDS_WINDOW = {"Stryktipset": (3, 6), "Europatipset": (2, 0)}
KEEP = ("drawNumber", "regCloseTime", "regCloseDescription", "currentNetSale", "drawEvents", "productName")


def _name(x):
    return x.get("name") if isinstance(x, dict) else x


def slim_event(e: dict) -> dict:
    m = e.get("match") or {}
    return {
        "eventNumber": e.get("eventNumber"),
        "eventDescription": e.get("eventDescription"),
        "svenskaFolket": e.get("svenskaFolket"),
        "startOdds": e.get("startOdds"),
        "odds": e.get("odds"),
        "match": {
            "matchStart": m.get("matchStart"),
            "league": {"name": (m.get("league") or {}).get("name"),
                       "country": _name((m.get("league") or {}).get("country"))},
            "participants": [{"type": p.get("type"), "name": p.get("name")} for p in m.get("participants") or []],
        },
    }


def previous(url: str) -> dict:
    """Den senast publicerade filen, så att odds från en tidigare körning följer med."""
    if not url:
        return {}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "stryktips-ai (GitHub Pages)", "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        print("Förra filen: " + ", ".join(
            f"{d.get('productName', 'Stryktipset')} {d.get('drawNumber')} med odds för {sum(1 for e in d.get('drawEvents') or [] if e.get('marketOdds'))} matcher"
            for d in data.get("draws") or []) + f" (hämtad {data.get('fetched_at')})")
        return data
    except Exception as e:  # noqa: BLE001
        print(f"Kunde inte läsa förra filen: {type(e).__name__}")
        return {}


def carry_over(draw: dict, prev: dict) -> None:
    """Ta med förra körningens odds för matcher som inte fick nya i den här körningen."""
    old = next((p for p in prev.get("draws") or [] if p.get("drawNumber") == draw.get("drawNumber")
                and p.get("productName", "Stryktipset") == draw.get("productName", "Stryktipset")), None)
    if not old:
        return
    old_odds = {e.get("eventNumber"): e.get("marketOdds") for e in old.get("drawEvents") or [] if e.get("marketOdds")}
    kept = 0
    for e in draw.get("drawEvents") or []:
        if not e.get("marketOdds") and old_odds.get(e.get("eventNumber")):
            e["marketOdds"] = old_odds[e.get("eventNumber")]
            kept += 1
    if kept and not (draw.get("oddsApi") or {}).get("matched"):
        draw["oddsApi"] = old.get("oddsApi") or {}


def odds_due(draw: dict, now: dt.datetime) -> bool:
    """Spara krediter: hämta odds varje körning de sista timmarna före spelstopp, annars bara
    vid en körning på morgonen (06:00–06:29 UTC), eller alltid när jobbet startas för hand."""
    if os.environ.get("FORCE_ODDS") == "1":
        return True
    try:
        close = dt.datetime.fromisoformat(draw.get("regCloseTime") or "")
    except ValueError:
        return False
    left = (close - now).total_seconds() / 3600
    window, mornings = ODDS_WINDOW.get(draw.get("productName") or "Stryktipset", (2, 0))
    if not 0 < left:
        return False
    if left <= window:
        return True
    days_before = (close.astimezone(dt.timezone.utc).date() - now.date()).days
    return now.hour == 6 and now.minute < 30 and days_before <= mornings


def main(out: str) -> None:
    payload = {"fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "draws": [], "error": None}
    errors = []
    for product in PRODUCTS:
        try:
            req = urllib.request.Request(URL.format(product=product),
                                         headers={"User-Agent": "stryktips-ai (GitHub Pages)", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for d in data.get("draws") or []:
                slim = {k: d.get(k) for k in KEEP}
                slim["drawEvents"] = [slim_event(e) for e in d.get("drawEvents") or []]
                payload["draws"].append(slim)
        except Exception as e:  # noqa: BLE001 - sidan ska publiceras även om hämtningen fallerar
            errors.append(f"{product}: {type(e).__name__}: {e}")
    payload["error"] = "; ".join(errors) or None
    key = os.environ.get("ODDS_API_KEY", "").strip()
    now = dt.datetime.now(dt.timezone.utc)
    prev = previous(os.environ.get("PREV_URL", ""))
    for d in payload["draws"]:
        if key and odds_due(d, now):
            try:
                d["oddsApi"] = add_market_odds(d, key)
            except Exception as e:  # noqa: BLE001
                d["oddsApi"] = {"errors": [f"{type(e).__name__}"]}
            d["oddsApi"]["fetched_at"] = now.isoformat(timespec="seconds")
        carry_over(d, prev)
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    for d in payload["draws"]:  # vilka bolag oddsen kom från, syns i jobbets logg
        src = [((e.get("marketOdds") or {}).get("source") or "startodds") for e in d["drawEvents"]]
        print(f"{d.get('productName')} {d.get('drawNumber')}: " + ", ".join(f"{s} {src.count(s)}" for s in sorted(set(src))))
    odds = [d.get("oddsApi") for d in payload["draws"] if d.get("oddsApi")]
    print(f"{len(payload['draws'])} öppna omgångar, fel: {payload['error']}, odds: {odds}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "omgang.json")
