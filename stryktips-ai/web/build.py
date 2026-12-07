"""Bygg web/dist/index.html med backtestresultaten inbyggda.

    python3 web/build.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "index.html"
DATA = ROOT.parent / "docs" / "backtest_resultat.json"
OUT = ROOT / "dist" / "index.html"

CAVEAT = (
    "Ingen strategi gick med vinst på de här omgångarna. Det faktiska utfallet ligger ändå inom vad "
    "modellen väntar sig, så fem år räcker inte för att avgöra om värdespel lönar sig: en enda "
    "13-rättsträff kan ändra allt. Det som är säkert är att folket överspelar favoriter och "
    "underspelar skrällar. Spela för pengar du har råd att förlora."
)


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    real = data.get("real")
    if real:
        real = {k: real[k] for k in (
            "draws_used", "first_draw", "last_draw", "events_with_pinnacle", "events_total",
            "pool_model_check", "value_bins", "results")}
        for r in real["results"]:
            for k in ("per_year", "hit13_draws"):
                r.pop(k, None)
    reduced = [{k: r[k] for k in ("strategy", "cost", "realized_return", "realized_roi", "expected_roi",
                                  "rounds_with_12plus", "rounds_with_13", "best_win")}
               for r in data.get("reduced") or []]
    payload = {"real": real, "reduced": reduced, "caveat": CAVEAT}
    html = SRC.read_text(encoding="utf-8")
    marker = "/*BACKTEST*/null/*END*/"
    assert marker in html, "markör saknas i index.html"
    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html.replace(marker, f"/*BACKTEST*/{blob}/*END*/"), encoding="utf-8")
    print(f"Skrev {OUT} ({OUT.stat().st_size // 1024} kB)")


if __name__ == "__main__":
    main()
