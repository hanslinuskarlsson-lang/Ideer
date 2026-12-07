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
    "Ett par hundra omgångar räcker inte för att säga om en strategi går med vinst: en enda "
    "13-rättsträff avgör hela resultatet. Kolumnen Faktisk är därför mest slump. Det säkra resultatet "
    "är att folket systematiskt överspelar favoriter och underspelar skrällar, vilket är grunden för "
    "värdetänket. Spela för pengar du har råd att förlora."
)


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    real = data.get("real")
    if real:
        real = {k: real[k] for k in (
            "draws_used", "first_draw", "last_draw", "events_with_pinnacle", "events_total",
            "pool_model_check", "value_bins", "results")}
        for r in real["results"]:
            r.pop("per_year", None)
    payload = {"real": real, "caveat": CAVEAT}
    html = SRC.read_text(encoding="utf-8")
    marker = "/*BACKTEST*/null/*END*/"
    assert marker in html, "markör saknas i index.html"
    blob = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html.replace(marker, f"/*BACKTEST*/{blob}/*END*/"), encoding="utf-8")
    print(f"Skrev {OUT} ({OUT.stat().st_size // 1024} kB)")


if __name__ == "__main__":
    main()
