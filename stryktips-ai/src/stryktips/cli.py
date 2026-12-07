"""Kommandorad: analysera en omgång och föreslå ett system.

    python -m stryktips data/exempel/omgang_exempel.csv --rader 96
"""

from __future__ import annotations

import argparse

from .io import load_round
from .odds import METHODS
from .value import (
    SIGNS,
    build_system,
    estimated_13_payout,
    row_probability,
    row_value,
    system_expected_13_return,
    system_hit_probability,
    system_value,
)


def _pct(x: float) -> str:
    return f"{100 * x:5.1f}"


def _parse_weights(s: str | None) -> dict[str, float]:
    if not s:
        return {}
    out = {}
    for part in s.split(","):
        name, _, w = part.partition("=")
        out[name.strip().lower()] = float(w)
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Värdeanalys för Stryktipset")
    ap.add_argument("csv", help="CSV med odds och streck för omgången")
    ap.add_argument("--metod", choices=METHODS, default="power", help="Metod för att ta bort marginal")
    ap.add_argument("--vikter", help="Vikt per bolag, t.ex. pinnacle=3,unibet=1")
    ap.add_argument("--rader", type=int, default=96, help="Max antal rader i systemet")
    ap.add_argument("--min-varde", type=float, default=0.85, help="Lägsta värdekvot för att gardera med ett tecken")
    ap.add_argument("--vardevikt", type=float, default=1.0, help="0 = maximera träffchans, högre = jaga värde")
    ap.add_argument("--omsattning", type=float, default=0, help="Uppskattad omsättning i kr (för utdelningsestimat)")
    args = ap.parse_args(argv)

    matches = load_round(args.csv, method=args.metod, weights=_parse_weights(args.vikter))

    print(f"{'Nr':>2}  {'Match':<34} {'Verklig % (1/X/2)':<19} {'Folket % (1/X/2)':<19} Värdekvot (1/X/2)")
    for m in matches:
        name = f"{m.home} - {m.away}"[:34]
        true = "/".join(_pct(p).strip() for p in m.p_true)
        folk = "/".join(_pct(p).strip() for p in m.p_folk)
        vals = "  ".join(
            f"{v:4.2f}{'*' if v >= 1.15 else ' '}" for v in m.values
        )
        print(f"{m.nr:>2}  {name:<34} {true:<19} {folk:<19} {vals}")
    print("  * = värdekvot >= 1.15 (tydligt underspelat)\n")

    likely = "".join(SIGNS[max(range(3), key=lambda i: m.p_true[i])] for m in matches)
    popular = "".join(SIGNS[max(range(3), key=lambda i: m.p_folk[i])] for m in matches)
    print(f"Mest sannolika raden: {likely}  P(13)={row_probability(matches, likely):.2e}  värdekvot={row_value(matches, likely):.2f}")
    print(f"Folkets favoritrad:  {popular}  P(13)={row_probability(matches, popular):.2e}  värdekvot={row_value(matches, popular):.2f}")

    system = build_system(
        matches, max_rows=args.rader, min_value=args.min_varde, value_weight=args.vardevikt
    )
    print(f"\nFöreslaget system ({system.rows} rader, max {args.rader}):")
    for m, picks in zip(matches, system.picks):
        signs = "".join(s for s in SIGNS if s in picks)
        kind = {1: "spik", 2: "halvgardering", 3: "helgardering"}[len(picks)]
        print(f"  {m.nr:>2}  {signs:<3}  {kind:<14} {m.home} - {m.away}")
    print(f"  Chans till 13 rätt: {system_hit_probability(matches, system):.2%}")
    print(f"  Förväntad värdekvot för vinnande rad: {system_value(matches, system):.2f}  (>1 = bättre än snittet)")

    if args.omsattning > 0:
        ret = system_expected_13_return(matches, system, args.omsattning)
        print(f"  Förväntad återbetalning från 13 rätt: {ret:,.0f} kr för {system.rows} kr insats"
              " (10-12 rätt ej inräknat)")
        print(f"  Uppskattad 13-rättsutdelning, mest sannolika raden: {estimated_13_payout(matches, likely, args.omsattning):,.0f} kr")
        if popular != likely:
            print(f"  Uppskattad 13-rättsutdelning, folkets favoritrad:  {estimated_13_payout(matches, popular, args.omsattning):,.0f} kr")


if __name__ == "__main__":
    main()
