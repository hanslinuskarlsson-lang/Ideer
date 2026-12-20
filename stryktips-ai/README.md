# Stryktips-AI

Spelhjälp för Stryktipset och Europatipset. Den jämför **verklig sannolikhet** (från odds, med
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
│   ├── cli.py             Kommandorad
│   ├── reduce.py          Reducerade system (värde, blandat, garanti) och export till Svenska Spel
│   ├── collect/
│   │   └── svenskaspel.py Hämtar omgångar, streck och utdelning från Svenska Spel
│   └── backtest/
│       ├── data.py        Historiska odds och resultat från football-data.co.uk
│       ├── calibration.py Del A: hur träffsäkra är oddsen
│       ├── pool.py        Poolmodell: antal vinnare och utdelning
│       ├── simulate.py    Del B: simulerade omgångar med en folkmodell
│       └── real.py        Del C: riktiga omgångar med faktiska streck och utdelning
├── web/
│   ├── index.html         Webbverktyget (kupong, systembygge, backtest)
│   └── build.py           Bygger web/dist/index.html med backtestresultaten
├── data/exempel/
│   └── omgang_exempel.csv Exempelomgång (påhittade odds och streck)
└── tests/
```

## Kom igång

Analysverktyget har inga beroenden utöver Python 3.10+. Backtestet kräver numpy, testerna pytest.

```bash
cd stryktips-ai
PYTHONPATH=src python3 -m stryktips data/exempel/omgang_exempel.csv \
    --vikter pinnacle=3,unibet=1 --rader 96 --omsattning 60000000
python3 -m pytest -q

# Hämta öppen omgång från Svenska Spel, bygg 1 296-raders grundsystem,
# reducera till 96 rader och skriv fil för Externa systemspel
PYTHONPATH=src python3 -m stryktips --svenskaspel --rader 1296 --reducera blandat --till 96 --fil stryktipset.txt
# Samma för Europatipset
PYTHONPATH=src python3 -m stryktips --svenskaspel --produkt europatipset --rader 648 --reducera blandat --till 48 --fil europatipset.txt

# Backtest
PYTHONPATH=src python3 -m stryktips.collect.svenskaspel 4700 4982   # hämta omgångar (cachas)
PYTHONPATH=src python3 -m stryktips.backtest --ladda-ned           # odds från football-data.co.uk
python3 web/build.py                                               # bygg webbsidan med resultaten
```

Resultaten beskrivs i [docs/backtest.md](docs/backtest.md).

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

## Spela på Svenska Spel

Filen från `--fil` (eller knappen på webbsidan) följer Svenska Spels filspecifikation för
Externa systemspel: första raden `Stryktipset`, sedan `E,1,X,2,...` per enkelrad eller
`M96,1X,2,...` per M-system. Ladda upp den inloggad på
spela.svenskaspel.se/stryktipset/externa-systemspel, granska och betala. Spelet syns sedan
under Mina spel, även i appen. Max 10 000 enkelrader och 20 000 kr per fil.

## Webbsidan med senaste omgången

GitHub Pages publicerar sidan på https://hanslinuskarlsson-lang.github.io/Ideer/stryktips/.
Arbetsflödet `.github/workflows/pages.yml` kör `web/fetch_live.py` var 30:e minut
tisdag–lördag och lägger den öppna omgången (folkets streck och Svenska Spels odds) i
`data/omgang.json` bredvid sidan, som läser in den automatiskt. Knappen
"Hämta senaste omgången" läser om filen. Schemat körs bara på standardgrenen `main`, och
GitHub stänger av schemalagda körningar i publika repon efter 60 dagar utan aktivitet
(starta igen under Actions).

### Aktuella odds från The Odds API

Med en nyckel från the-odds-api.com hämtar jobbet även aktuella odds (`web/market_odds.py`):
Pinnacle om bolaget finns, annars snittet av bolagen i regionen eu. Utan nyckel används Svenska
Spels startodds. Lägg nyckeln som repository secret `ODDS_API_KEY` (Settings → Secrets and
variables → Actions). För att spara krediter (gratisnivån har 500 i månaden, 1 per liga och
hämtning) hämtas odds vid varje körning de sista 3 timmarna före spelstopp för Stryktipset
(2 för Europatipset), en gång på morgonen (Stryktipset varje dag, Europatipset bara
spelstoppsdagen), och alltid när jobbet startas för hand. Ungefär 100 krediter i veckan.

### Europatipset

Sidan har ett val mellan Stryktipset och Europatipset (länk: `?spel=europatipset`). Europatipset
har två omgångar i veckan, lägre omsättning (4–11 mkr) och en annan fördelning av potten:
13 rätt 39 %, 12 rätt 22 %, 11 rätt 12 %, 10 rätt 25 % (kontrollerat mot omgång 2560–2634).
15-kronorsregeln gäller också. Backtesten är bara gjord på Stryktipset.
