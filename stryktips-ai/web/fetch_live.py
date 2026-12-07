"""Hämta öppna Stryktipsomgångar från Svenska Spel och spara som JSON bredvid webbsidan.

Körs av GitHub Actions (.github/workflows/pages.yml) före varje publicering:

    python3 stryktips-ai/web/fetch_live.py _site/stryktips/data/omgang.json

Sidan läser filen från sin egen webbplats, eftersom webbläsare inte får anropa
Svenska Spels API direkt från en annan domän. Bara standardbiblioteket används.
Misslyckas hämtningen skrivs en fil utan omgångar, så att publiceringen ändå går igenom.
"""

import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

URL = "https://api.www.svenskaspel.se/draw/1/stryktipset/draws"
KEEP = ("drawNumber", "regCloseTime", "regCloseDescription", "currentNetSale", "drawEvents", "productName")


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
            "league": {"name": (m.get("league") or {}).get("name")},
            "participants": [{"type": p.get("type"), "name": p.get("name")} for p in m.get("participants") or []],
        },
    }


def main(out: str) -> None:
    payload = {"fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "draws": [], "error": None}
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "stryktips-ai (GitHub Pages)", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for d in data.get("draws") or []:
            slim = {k: d.get(k) for k in KEEP}
            slim["drawEvents"] = [slim_event(e) for e in d.get("drawEvents") or []]
            payload["draws"].append(slim)
    except Exception as e:  # noqa: BLE001 - sidan ska publiceras även om hämtningen fallerar
        payload["error"] = f"{type(e).__name__}: {e}"
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"{len(payload['draws'])} öppna omgångar, fel: {payload['error']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "omgang.json")
