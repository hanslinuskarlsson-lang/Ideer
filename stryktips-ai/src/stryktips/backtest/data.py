"""Hämta och läs historiska matcher från football-data.co.uk.

Filerna sparas i data/raw/football-data/ (ignoreras av git).
Kolumner som används:
    Date, Time, HomeTeam, AwayTeam, FTR (H/D/A)
    PSH/PSD/PSA     Pinnacle, tidiga odds (när filen samlades in, ofta fredag)
    PSCH/PSCD/PSCA  Pinnacle, stängningsodds
    B365H/D/A       Bet365, tidiga odds (mjukt bolag, används som bas för folkmodellen)
    AvgCH/D/A       snitt av alla bolag vid stängning
"""

from __future__ import annotations

import csv
import datetime as dt
import urllib.request
from dataclasses import dataclass
from pathlib import Path

BASE_URL = "https://www.football-data.co.uk/mmz4281/{season}/{league}.csv"
DEFAULT_LEAGUES = ("E0", "E1", "E2")  # Premier League, Championship, League One
DEFAULT_SEASONS = ("1920", "2021", "2122", "2223", "2324", "2425", "2526")
RAW_DIR = Path(__file__).resolve().parents[3] / "data" / "raw" / "football-data"

LEAGUE_NAMES = {"E0": "Premier League", "E1": "Championship", "E2": "League One", "E3": "League Two"}
_SIGN = {"H": 0, "D": 1, "A": 2}

ODDS_SETS = {
    "pinnacle_close": ("PSCH", "PSCD", "PSCA"),
    "pinnacle_open": ("PSH", "PSD", "PSA"),
    "b365_open": ("B365H", "B365D", "B365A"),
    "avg_close": ("AvgCH", "AvgCD", "AvgCA"),
}


@dataclass
class HistMatch:
    league: str
    season: str
    date: dt.date
    time: str
    home: str
    away: str
    result: int                     # 0 = 1, 1 = X, 2 = 2
    odds: dict[str, list[float]]    # nyckel från ODDS_SETS


def download(
    leagues=DEFAULT_LEAGUES, seasons=DEFAULT_SEASONS, dest: Path = RAW_DIR, force: bool = False
) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    paths = []
    for season in seasons:
        for league in leagues:
            path = dest / f"{league}_{season}.csv"
            if force or not path.exists():
                url = BASE_URL.format(season=season, league=league)
                req = urllib.request.Request(url, headers={"User-Agent": "stryktips-backtest"})
                with urllib.request.urlopen(req, timeout=60) as resp:
                    path.write_bytes(resp.read())
            paths.append(path)
    return paths


def _parse_date(s: str) -> dt.date:
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Okänt datumformat: {s}")


def _odds(row: dict, cols) -> list[float] | None:
    try:
        vals = [float(row[c]) for c in cols]
    except (KeyError, ValueError, TypeError):
        return None
    return vals if all(v > 1.0 for v in vals) else None


def load_matches(paths) -> list[HistMatch]:
    out = []
    for path in paths:
        path = Path(path)
        league, season = path.stem.split("_")
        with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
            for row in csv.DictReader(fh):
                if row.get("FTR") not in _SIGN or not row.get("Date"):
                    continue
                odds = {k: o for k, cols in ODDS_SETS.items() if (o := _odds(row, cols))}
                if "pinnacle_close" not in odds:
                    continue
                out.append(
                    HistMatch(
                        league=league,
                        season=season,
                        date=_parse_date(row["Date"]),
                        time=row.get("Time", ""),
                        home=row["HomeTeam"],
                        away=row["AwayTeam"],
                        result=_SIGN[row["FTR"]],
                        odds=odds,
                    )
                )
    out.sort(key=lambda m: (m.date, m.league, m.home))
    return out
