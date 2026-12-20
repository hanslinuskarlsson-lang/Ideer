import datetime as dt
import json
import sys
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[1] / "web"
sys.path.insert(0, str(WEB))
import fetch_live  # noqa: E402
import market_odds  # noqa: E402

RAW = Path(__file__).resolve().parents[1] / "data/raw/svenskaspel/stryktipset_4982.json"

API_NAMES = {  # så som The Odds API skriver lagen
    "Brentford": "Brentford", "Manchester City": "Manchester City", "Manchester United": "Manchester United",
    "Coventry": "Coventry City", "Aston Villa": "Aston Villa", "Crystal Palace": "Crystal Palace",
    "Leeds": "Leeds United", "Ipswich": "Ipswich Town", "Nottingham": "Nottingham Forest",
    "Brighton": "Brighton and Hove Albion", "Bournemouth": "AFC Bournemouth", "Hull": "Hull City",
    "Cardiff": "Cardiff City", "Lincoln": "Lincoln City", "Charlton": "Charlton Athletic",
    "Birmingham": "Birmingham City", "Norwich": "Norwich City", "Wrexham": "Wrexham AFC",
    "Portsmouth": "Portsmouth", "West Bromwich": "West Bromwich Albion", "Stoke": "Stoke City",
    "Queens Park Rangers": "Queens Park Rangers", "Wolverhampton": "Wolverhampton Wanderers",
    "Southampton": "Southampton", "Peterborough": "Peterborough United", "Oxford": "Oxford United",
}


def test_name_score():
    assert market_odds.name_score("Sheffield W", "Sheffield Wednesday") == 1
    assert market_odds.name_score("Sheffield W", "Sheffield United") < 0.75
    assert market_odds.name_score("Manchester City", "Manchester United") < 0.75
    assert market_odds.name_score("Bodö/Glimt", "Bodo/Glimt") == 1
    assert market_odds.name_score("Häcken", "BK Hacken") == 1


def test_consensus_prefers_pinnacle_else_average():
    def bm(key, o):
        return {"key": key, "title": key.title(), "markets": [{"key": "h2h", "outcomes": [
            {"name": "A", "price": o[0]}, {"name": "Draw", "price": o[1]}, {"name": "B", "price": o[2]}]}]}
    c = market_odds.consensus([bm("unibet", (2, 3, 4)), bm("pinnacle", (2.1, 3.3, 3.9))], "A", "B")
    assert (c["one"], c["source"]) == (2.1, "Pinnacle")
    c = market_odds.consensus([bm("unibet", (2, 3, 4)), bm("betsson", (2.5, 3, 4))], "A", "B")
    assert c["source"] == "snitt av 2 bolag" and abs(c["one"] - 1 / ((1 / 2 + 1 / 2.5) / 2)) < 1e-3


@pytest.mark.skipif(not RAW.exists(), reason="omgång 4982 inte nedladdad")
def test_add_market_odds_matches_all_13(monkeypatch):
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    raw = raw.get("draw", raw)
    draw = {k: raw.get(k) for k in fetch_live.KEEP}
    draw["drawEvents"] = [fetch_live.slim_event(e) for e in raw["drawEvents"]]
    calls = []

    def fake_get(path, params):
        calls.append(path)
        if path == "/sports":
            return [{"key": k, "active": True} for k in ("soccer_epl", "soccer_efl_champ", "soccer_england_league1")], \
                {"x-requests-remaining": "500", "x-requests-used": "0"}
        events = []
        for e in raw["drawEvents"]:
            ps = {p["type"]: p["name"].strip() for p in e["match"]["participants"]}
            h, a = API_NAMES[ps["home"]], API_NAMES[ps["away"]]
            t = dt.datetime.fromisoformat(e["match"]["matchStart"]).astimezone(dt.timezone.utc)
            events.append({"home_team": h, "away_team": a, "commence_time": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                           "bookmakers": [{"key": "pinnacle", "title": "Pinnacle", "markets": [{"key": "h2h", "outcomes": [
                               {"name": h, "price": 2.0}, {"name": "Draw", "price": 3.5}, {"name": a, "price": 3.8}]}]}]})
        return events, {"x-requests-remaining": "499", "x-requests-used": "1"}

    monkeypatch.setattr(market_odds, "_get", fake_get)
    info = market_odds.add_market_odds(draw, "nyckel")
    assert info["matched"] == 13 and not info["errors"]
    assert calls.count("/sports") == 1 and len(calls) == 4  # en lista + tre ligor
    for e in draw["drawEvents"]:
        home = next(p["name"].strip() for p in e["match"]["participants"] if p["type"] == "home")
        assert e["marketOdds"]["match"].startswith(API_NAMES[home] + " –")


def test_odds_due_saves_credits(monkeypatch):
    monkeypatch.delenv("FORCE_ODDS", raising=False)
    at = lambda s: dt.datetime.fromisoformat(s)  # noqa: E731
    st = {"productName": "Stryktipset", "regCloseTime": "2026-12-05T15:59:00+01:00"}   # lördag 14:59 UTC
    assert fetch_live.odds_due(st, at("2026-12-05T12:07:00+00:00"))      # 3 h kvar
    assert not fetch_live.odds_due(st, at("2026-12-05T10:07:00+00:00"))  # 5 h kvar, mitt på dagen
    assert fetch_live.odds_due(st, at("2026-12-03T06:07:00+00:00"))      # onsdag morgon
    assert not fetch_live.odds_due(st, at("2026-12-03T06:37:00+00:00"))  # bara en morgonkörning
    assert not fetch_live.odds_due(st, at("2026-12-03T12:07:00+00:00"))
    assert not fetch_live.odds_due(st, at("2026-12-05T15:07:00+00:00"))  # efter spelstopp
    et = {"productName": "Europatipset", "regCloseTime": "2026-12-06T14:59:00+01:00"}  # söndag 13:59 UTC
    assert fetch_live.odds_due(et, at("2026-12-06T12:31:00+00:00"))      # 1,5 h kvar
    assert not fetch_live.odds_due(et, at("2026-12-06T11:31:00+00:00"))  # 2,5 h kvar
    assert fetch_live.odds_due(et, at("2026-12-06T06:01:00+00:00"))      # morgonen samma dag
    assert not fetch_live.odds_due(et, at("2026-12-05T06:01:00+00:00"))  # dagen före
    monkeypatch.setenv("FORCE_ODDS", "1")
    assert fetch_live.odds_due(st, at("2026-12-03T12:07:00+00:00"))


def test_carry_over_keeps_previous_odds():
    mo = {"one": 2, "x": 3, "two": 4, "source": "Pinnacle"}
    prev = {"draws": [{"drawNumber": 9, "productName": "Europatipset", "drawEvents": [{"eventNumber": 2, "marketOdds": {"x": 1}}]},
                      {"drawNumber": 1, "oddsApi": {"matched": 2, "fetched_at": "t0"},
                       "drawEvents": [{"eventNumber": 1, "marketOdds": mo}, {"eventNumber": 2, "marketOdds": mo}]}]}
    new_odds = {"one": 2.2, "x": 3, "two": 3.6, "source": "Pinnacle"}
    d = {"drawNumber": 1, "drawEvents": [{"eventNumber": 1, "marketOdds": new_odds}, {"eventNumber": 2}, {"eventNumber": 3}]}
    fetch_live.carry_over(d, prev)
    assert d["drawEvents"][0]["marketOdds"] is new_odds        # nya odds vinner
    assert d["drawEvents"][1]["marketOdds"] == mo              # förra körningens följer med
    assert "marketOdds" not in d["drawEvents"][2]
    assert d["oddsApi"]["fetched_at"] == "t0"
    other = {"drawNumber": 2, "drawEvents": [{"eventNumber": 1}]}
    fetch_live.carry_over(other, prev)                         # ny omgång: inget följer med
    assert "marketOdds" not in other["drawEvents"][0]
