# Stryktips-AI

Spelhjälp för Stryktipset. Den jämför **verklig sannolikhet** (från odds, med
bolagens marginal borträknad) med **folkets streck** för att hitta underspelade
tecken, och föreslår ett system inom en budget.

> Stryktipset betalar tillbaka ungefär 65 % av insatserna, så i snitt förlorar man
> pengar. Verktyget kan förbättra oddsen för den som ändå spelar, men garanterar
> ingen vinst. Spela för pengar du har råd att förlora.

## Struktur

```
stryktips-ai/
├── docs/
│   ├── arkitektur.md      Flöde, moduler, datamodell, nästa steg
│   └── datakallor.md      Var odds, streck och statistik kan hämtas
├── db/
│   └── schema.sql         Databasschema (omgång, matcher, streck, odds, system, utdelning)
├── src/stryktips/
│   ├── odds.py            Odds → rättvisa sannolikheter (proportionell, power, Shin)
│   ├── value.py           Värdekvot, radvärde, utdelningsestimat, systembyggare
│   ├── io.py              Läs omgång från CSV
│   └── cli.py             Kommandorad
├── data/exempel/
│   └── omgang_exempel.csv Exempelomgång (påhittade odds och streck)
└── tests/
```

## Kom igång

Inga beroenden utöver Python 3.10+ (pytest för tester).

```bash
cd stryktips-ai
PYTHONPATH=src python3 -m stryktips data/exempel/omgang_exempel.csv \
    --vikter pinnacle=3,unibet=1 --rader 96 --omsattning 60000000
python3 -m pytest -q
```

### Inparametrar

| Flagga | Standard | Betydelse |
|---|---|---|
| `--metod` | `power` | Hur marginalen räknas bort: `proportional`, `power`, `shin` |
| `--vikter` | lika | Vikt per bolag, t.ex. `pinnacle=3,unibet=1` |
| `--rader` | 96 | Max antal rader i systemet |
| `--vardevikt` | 1.0 | 0 = maximera träffchans, högre = jaga underspelade tecken |
| `--min-varde` | 0.85 | Gardera inte med tecken som har lägre värdekvot än så |
| `--omsattning` | 0 | Omsättning i kr, för att uppskatta utdelning |

### CSV-format

```
nr,hemma,borta,odds_pinnacle_1,odds_pinnacle_x,odds_pinnacle_2,odds_unibet_1,...,streck_1,streck_x,streck_2
```

Ett bolag går också: `odds_1,odds_x,odds_2`. Streck anges i procent.

## Så läser du resultatet

- **Värdekvot** = verklig sannolikhet / folkets streck. Över 1 betyder att tecknet är
  underspelat. Stjärna (`*`) vid 1,15 eller mer.
- **Chans till 13 rätt**: sannolikheten att systemet innehåller rätt rad.
- **Förväntad värdekvot för vinnande rad**: om systemet träffar, hur mycket bättre
  eller sämre än snittet utdelningen blir. Över 1 är bra.

Läs mer i [docs/arkitektur.md](docs/arkitektur.md) och [docs/datakallor.md](docs/datakallor.md).
