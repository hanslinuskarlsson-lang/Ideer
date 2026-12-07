"""Kör backtest:  PYTHONPATH=src python3 -m stryktips.backtest [--ladda-ned] [--sims 4000]

Skriver resultat till docs/backtest_resultat.json och en sammanfattning i terminalen.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .calibration import calibration_table, outcome_shares, scores
from .data import DEFAULT_LEAGUES, DEFAULT_SEASONS, RAW_DIR, download, load_matches
from .pool import PoolParams
from .real import load_draws, run_real
from .reduced import run_reduced
from .simulate import FOLK_SCENARIOS, build_rounds, run

OUT = Path(__file__).resolve().parents[3] / "docs" / "backtest_resultat.json"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Backtest på football-data.co.uk")
    ap.add_argument("--ladda-ned", action="store_true", help="Hämta CSV-filer (annars används cache)")
    ap.add_argument("--sims", type=int, default=4000, help="Simuleringar per omgång för förväntat värde")
    ap.add_argument("--omsattning", type=float, default=45_000_000)
    ap.add_argument("--ut", type=Path, default=OUT)
    args = ap.parse_args(argv)

    paths = [RAW_DIR / f"{l}_{s}.csv" for s in DEFAULT_SEASONS for l in DEFAULT_LEAGUES]
    if args.ladda_ned or not all(p.exists() for p in paths):
        print("Laddar ned från football-data.co.uk ...")
        paths = download()
    matches = load_matches(paths)
    all_matches = load_matches(sorted(RAW_DIR.glob("*.csv")))  # även E3/SC0 för kopplingen i del C
    print(f"{len(matches)} matcher med Pinnacles stängningsodds\n")

    print("Del A: oddsens träffsäkerhet (lägre = bättre)")
    sc = scores(matches)
    for s in sc:
        print(f"  {s['source']:<15} {s['method']:<13} log loss {s['logloss']:.4f}  Brier {s['brier']:.4f}  (n={s['n']})")
    cal = calibration_table(matches)
    print("\n  Kalibrering kryss (Pinnacle stängning, power):")
    for row in cal["X"]:
        print(f"    {row['bin']:<9} n={row['n']:>5}  förutsagt {row['predicted']:.3f}  utfall {row['actual']:.3f}  z={row['z']:+.1f}")
    shares = outcome_shares(matches)
    print(f"  Utfall totalt: 1 {shares['1']:.1%}  X {shares['X']:.1%}  2 {shares['2']:.1%}")

    rounds = build_rounds(matches)
    print(f"\nDel B: {len(rounds)} simulerade omgångar, {args.sims} simuleringar per omgång")
    results = run(rounds, params=PoolParams(turnover_sek=args.omsattning), sims=args.sims)
    print(f"  {'Folkmodell':<25} {'Strategi':<26} {'Kostnad':>8} {'Utfall':>10} {'Faktisk':>8} {'Förväntad':>9} {'därav 13':>8} {'10+':>5} {'11+':>4} {'12+':>4} {'13':>3}")
    for r in results:
        d = r.as_dict()
        print(f"  {d['folk']:<25} {d['strategy']:<26} {d['cost']:>8,.0f} {d['realized_return']:>10,.0f} "
              f"{d['realized_roi']:>7.0%} {d['expected_roi']:>9.0%} {d['expected_roi_13']:>8.0%} {d['rounds_with_10plus']:>5} "
              f"{d['rounds_with_11plus']:>4} {d['rounds_with_12plus']:>4} {d['rounds_with_13']:>3}")

    draws = load_draws()
    real = None
    if draws:
        print(f"\nDel C: riktiga omgångar från Svenska Spel ({len(draws)} i cache)")
        real = run_real(draws, all_matches, sims=args.sims)
        print(f"  {real['draws_used']} omgångar användes, {real['events_with_pinnacle']}/{real['events_total']} matcher med Pinnacle-odds")
        print("  Poolmodellen, faktiskt/förutsagt antal vinnare (median):",
              {k: round(v["median_actual_over_predicted"] or 0, 2) for k, v in real["pool_model_check"].items()})
        print("  Poolmodellen, faktisk/förutsagd utdelning (median):",
              {k: round(v["payout_median_actual_over_predicted"] or 0, 2) for k, v in real["pool_model_check"].items()})
        print("  Rätt förutsagt om gruppen blir 0 kr:",
              {k: f"{v['zero_payout_agreement']:.0%}" for k, v in real["pool_model_check"].items()})
        print("  Värdekvot  antal   streck  verklig  utfall")
        for b in real["value_bins"]:
            print(f"  {b['range']:<10} {b['n']:>5}   {b['p_folk']:.3f}   {b['p_true']:.3f}    {b['actual']:.3f}")
        print(f"  {'Strategi':<26} {'Kostnad':>8} {'Vinst':>10} {'Faktisk':>8} {'10-12':>6} {'Modell':>7} {'10-12':>6} {'13':>5} {'10+':>5} {'11+':>4} {'12+':>4} {'13':>3}")
        for d in real["results"]:
            print(f"  {d['strategy']:<26} {d['cost']:>8,.0f} {d['realized_return']:>10,.0f} {d['realized_roi']:>7.0%} "
                  f"{d['realized_roi_10_12']:>6.0%} {d['expected_roi']:>7.0%} {d['expected_roi_10_12']:>6.0%} "
                  f"{d['expected_roi_13']:>5.0%} {d['rounds_with_10plus']:>5} {d['rounds_with_11plus']:>4} "
                  f"{d['rounds_with_12plus']:>4} {d['rounds_with_13']:>3}")

    reduced = None
    if draws:
        print("\nDel D: reducerade system på riktiga omgångar")
        reduced = run_reduced(draws, all_matches)
        for r in reduced:
            print(f"  {r['strategy']:<28} insats {r['cost']:>7,.0f} vinst {r['realized_return']:>8,.0f} "
                  f"faktisk {r['realized_roi']:>4.0%} modell {r['expected_roi']:>5.0%}  11+ {r['rounds_with_11plus']:>3} "
                  f"12+ {r['rounds_with_12plus']:>2} 13 {r['rounds_with_13']}  största vinst {r['best_win']:,.0f} kr")

    payload = {
        "matches": len(matches),
        "rounds": len(rounds),
        "first_round": rounds[0].date.isoformat() if rounds else None,
        "last_round": rounds[-1].date.isoformat() if rounds else None,
        "turnover_sek": args.omsattning,
        "sims": args.sims,
        "scores": sc,
        "calibration": cal,
        "outcome_shares": shares,
        "folk_models": [vars(f) for f in FOLK_SCENARIOS],
        "results": [r.as_dict() for r in results],
        "real": real,
        "reduced": reduced,
    }
    args.ut.parent.mkdir(parents=True, exist_ok=True)
    args.ut.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nSparat: {args.ut}")


if __name__ == "__main__":
    main()
