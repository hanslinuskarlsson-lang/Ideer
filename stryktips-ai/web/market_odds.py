"""Aktuella odds från The Odds API (the-odds-api.com) för en öppen Stryktipsomgång.

Används av fetch_live.py när miljövariabeln ODDS_API_KEY finns. Bara standardbiblioteket.

- Ligan i Svenska Spels data översätts till The Odds APIs sportnyckel (LEAGUES).
- Ett anrop per liga: regions=eu, markets=h2h, som kostar 1 kredit. Listan över
  sporter (/v4/sports) är gratis.
- Lagen matchas på namn och avsparkstid.
- Pinnacle används om bolaget finns, annars snittet av alla bolag i regionen.
  Sidan räknar sedan bort marginalen som vanligt.
"""

from __future__ import annotations

import datetime as dt
import json
import unicodedata
import urllib.parse
import urllib.request

API = "https://api.the-odds-api.com/v4"

# (liga, land) i Svenska Spels data -> sportnyckel hos The Odds API
LEAGUES = {
    ("Premier League", "England"): "soccer_epl",
    ("Championship", "England"): "soccer_efl_champ",
    ("League One", "England"): "soccer_england_league1",
    ("League Two", "England"): "soccer_england_league2",
    ("FA Cup", "England"): "soccer_fa_cup",
    ("EFL Cup", "England"): "soccer_england_efl_cup",
    ("Allsvenskan", "Sverige"): "soccer_sweden_allsvenskan",
    ("Superettan", "Sverige"): "soccer_sweden_superettan",
    ("Eliteserien", "Norge"): "soccer_norway_eliteserien",
    ("Veikkausliiga", "Finland"): "soccer_finland_veikkausliiga",
    ("La Liga", "Spanien"): "soccer_spain_la_liga",
    ("La Liga 2", "Spanien"): "soccer_spain_segunda_division",
    ("Serie A", "Italien"): "soccer_italy_serie_a",
    ("Serie B", "Italien"): "soccer_italy_serie_b",
    ("Ligue 1", "Frankrike"): "soccer_france_ligue_one",
    ("Bundesliga", "Tyskland"): "soccer_germany_bundesliga",
    ("2. Bundesliga", "Tyskland"): "soccer_germany_bundesliga2",
    ("Premiership", "Skottland"): "soccer_spl",
    ("Superligan", "Danmark"): "soccer_denmark_superliga",
    ("Primeira Liga", "Portugal"): "soccer_portugal_primeira_liga",
    ("Super League", "Schweiz"): "soccer_switzerland_superleague",
    ("Pro League", "Belgien"): "soccer_belgium_first_div",
    ("Eredivisie", "Nederländerna"): "soccer_netherlands_eredivisie",
    ("Brasileiro Serie A", "Brasilien"): "soccer_brazil_campeonato",
    ("Premier Division", "Irland"): "soccer_league_of_ireland",
    ("Champions League", "Internationell"): "soccer_uefa_champs_league",
    ("Europa League", "Internationell"): "soccer_uefa_europa_league",
    ("UEFA Nations League", "Internationell"): "soccer_uefa_nations_league",
    ("VM", "Internationell"): "soccer_fifa_world_cup",
    ("VM-kval, Europa", "Internationell"): "soccer_fifa_world_cup_qualifiers_europe",
    # Vanliga på Europatipset
    ("Conference League", "Internationell"): "soccer_uefa_europa_conference_league",
    ("Women´s Champions League", "Internationell"): "soccer_uefa_champs_league_women",
    ("Women's Champions League", "Internationell"): "soccer_uefa_champs_league_women",
    ("Coppa Italia", "Italien"): "soccer_italy_coppa_italia",
    ("DFB Pokal", "Tyskland"): "soccer_germany_dfb_pokal",
    ("Copa del Rey", "Spanien"): "soccer_spain_copa_del_rey",
    ("Coupe de France", "Frankrike"): "soccer_france_coupe_de_france",
    ("Ligue 2", "Frankrike"): "soccer_france_ligue_two",
}

# Ord som inte skiljer lag åt
STOP = {"fc", "afc", "cf", "if", "ff", "bk", "sk", "fk", "ik", "ac", "as", "sc", "the", "de", "town"}
# Namn som inte går att matcha på ordbörjan
ALIASES = {"wolves": "wolverhampton", "spurs": "tottenham", "qpr": "queens park rangers",
           "psg": "paris saint germain", "inter": "inter milan", "man": "manchester"}


def _tokens(name: str) -> list[str]:
    s = unicodedata.normalize("NFKD", name.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = "".join(c if c.isalnum() else " " for c in s)
    words = [ALIASES.get(w, w) for w in s.split()]
    return [t for w in words for t in w.split() if t not in STOP]


def name_score(ours: str, theirs: str) -> float:
    """Andel av våra ord som är början på något av deras ord. 'Sheffield W' -> 'Sheffield Wednesday' = 1."""
    a, b = _tokens(ours), _tokens(theirs)
    if not a or not b:
        return 0.0
    hits = sum(any(t.startswith(w) or w.startswith(t) for t in b) for w in a)
    back = sum(any(w.startswith(t) or t.startswith(w) for w in a) for t in b)
    return 0.75 * hits / len(a) + 0.25 * back / len(b)


def _time(s: str | None) -> dt.datetime | None:
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def _get(path: str, params: dict) -> tuple[object, dict]:
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "stryktips-ai"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8")), {k.lower(): v for k, v in resp.headers.items()}


def consensus(bookmakers: list[dict], home: str, away: str) -> dict | None:
    """Odds 1/X/2: Pinnacle om möjligt, annars snittet av bolagens sannolikheter."""
    rows = []
    for bm in bookmakers:
        for m in bm.get("markets") or []:
            if m.get("key") != "h2h":
                continue
            price = {o.get("name"): o.get("price") for o in m.get("outcomes") or []}
            trio = (price.get(home), price.get("Draw"), price.get(away))
            if all(isinstance(x, (int, float)) and x > 1 for x in trio):
                rows.append((bm.get("key"), bm.get("title"), trio, m.get("last_update") or bm.get("last_update")))
    if not rows:
        return None
    pin = [r for r in rows if r[0] == "pinnacle"]
    if pin:
        _, title, (o1, ox, o2), upd = pin[0]
        return {"one": o1, "x": ox, "two": o2, "source": title or "Pinnacle", "bookmakers": len(rows), "updated": upd}
    n = len(rows)
    inv = [sum(1 / r[2][i] for r in rows) / n for i in range(3)]
    upd = max((r[3] for r in rows if r[3]), default=None)
    return {"one": round(1 / inv[0], 3), "x": round(1 / inv[1], 3), "two": round(1 / inv[2], 3),
            "source": f"snitt av {n} bolag", "bookmakers": n, "updated": upd}


def match_events(draw_events: list[dict], api_events: list[dict]) -> dict[int, dict]:
    """eventNumber -> API-match, när både lagnamn och avsparkstid stämmer."""
    found = {}
    for e in draw_events:
        m = e.get("match") or {}
        ps = m.get("participants") or []
        home = next((p.get("name") for p in ps if p.get("type") == "home"), None)
        away = next((p.get("name") for p in ps if p.get("type") == "away"), None)
        if not home or not away:
            continue
        start = _time(m.get("matchStart"))
        best, best_s = None, 0.0
        for a in api_events:
            t = _time(a.get("commence_time"))
            if start and t and abs((t - start).total_seconds()) > 3 * 3600:
                continue
            s = (name_score(home, a.get("home_team", "")) + name_score(away, a.get("away_team", ""))) / 2
            if s > best_s:
                best, best_s = a, s
        if best and best_s >= 0.75:
            found[e.get("eventNumber")] = best
    return found


def add_market_odds(draw: dict, key: str) -> dict:
    """Lägger 'marketOdds' på omgångens matcher. Returnerar en sammanfattning för JSON-filen."""
    info: dict = {"sports": [], "matched": 0, "remaining": None, "used": None, "errors": []}
    by_sport: dict[str, list[dict]] = {}
    for e in draw.get("drawEvents") or []:
        lg = ((e.get("match") or {}).get("league") or {})
        sport = LEAGUES.get((lg.get("name"), lg.get("country")))
        if sport:
            by_sport.setdefault(sport, []).append(e)
    if not by_sport:
        return info

    sports, hdr = _get("/sports", {"apiKey": key})  # gratis
    active = {s.get("key") for s in sports if s.get("active")}
    info["remaining"], info["used"] = hdr.get("x-requests-remaining"), hdr.get("x-requests-used")

    starts = [t for e in draw.get("drawEvents") or [] if (t := _time((e.get("match") or {}).get("matchStart")))]
    window = {}
    if starts:
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        window = {"commenceTimeFrom": (min(starts) - dt.timedelta(hours=6)).astimezone(dt.timezone.utc).strftime(fmt),
                  "commenceTimeTo": (max(starts) + dt.timedelta(hours=6)).astimezone(dt.timezone.utc).strftime(fmt)}

    for sport, events in by_sport.items():
        if sport not in active:
            info["errors"].append(f"{sport}: inte aktiv")
            continue
        try:
            rem = int(info["remaining"]) if info["remaining"] is not None else None
        except ValueError:
            rem = None
        if rem is not None and rem < 5:
            info["errors"].append("krediterna är slut för månaden")
            break
        try:
            api_events, hdr = _get(f"/sports/{sport}/odds", {"apiKey": key, "regions": "eu", "markets": "h2h",
                                                              "oddsFormat": "decimal", **window})
        except Exception as ex:  # noqa: BLE001
            info["errors"].append(f"{sport}: {type(ex).__name__}")
            continue
        info["sports"].append(sport)
        info["remaining"], info["used"] = hdr.get("x-requests-remaining"), hdr.get("x-requests-used")
        for nr, a in match_events(events, api_events).items():
            odds = consensus(a.get("bookmakers") or [], a.get("home_team"), a.get("away_team"))
            if odds:
                ev = next(e for e in events if e.get("eventNumber") == nr)
                ev["marketOdds"] = {**odds, "match": f"{a.get('home_team')} – {a.get('away_team')}"}
                info["matched"] += 1
    return info
