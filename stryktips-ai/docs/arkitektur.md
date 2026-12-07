# Arkitektur och datamodell

## Grundprincip

Stryktipset är en pool. Utdelningen för en rätt rad delas med alla andra som har
samma rad. Fördelen finns därför i tecken där **verklig sannolikhet** (från skarpa
odds) är högre än **folkets sannolikhet** (streckprocent):

```
värdekvot(tecken) = p_verklig / p_folk
värdekvot(rad)    = produkten av radens tecken-värdekvoter
```

Förväntad 13-rättsutdelning för en rad är ungefär proportionell mot radens
värdekvot. Systemets uppgift är att väga **träffchans** mot **värde**.

## Flöde

```
                ┌───────────────────────────── insamling ────────────────────────────┐
 Svenska Spel ─►│ omgång, matcher, streck (flera gånger fram till spelstopp),        │
                │ omsättning, jackpott, rätt rad och utdelning efteråt               │
 Oddskällor  ──►│ 1X2-odds per bolag, med tidsstämpel (öppning → stängning)          │
 Lag/nyheter ──►│ skador, avstängningar, startelvor, spelschema                      │
 Statistik   ──►│ resultat, xG, Elo                                                  │
                └───────────────────────────────┬────────────────────────────────────┘
                                                ▼
                                   databas (db/schema.sql)
                                                ▼
                ┌──────────────────────── analys ───────────────────────────────────┐
                │ 1. odds → rättvisa sannolikheter (odds.py)                         │
                │ 2. konsensus över bolag, skarpa bolag viktas tyngre                │
                │ 3. (senare) justering från egen modell / nyheter via AI            │
                │ 4. värdekvot per tecken mot streck (value.py)                      │
                │ 5. systembygge inom budget (build_system)                          │
                └───────────────────────────────┬────────────────────────────────────┘
                                                ▼
                       kupong/system + förklaring ("varför X i match 4?")
                                                ▼
                     uppföljning: logga förslag, utfall, utdelning, resultat
```

## Moduler

| Modul | Status | Ansvar |
|---|---|---|
| `odds.py` | klar | Marginal bort (proportionell, power, Shin), konsensus över bolag |
| `value.py` | klar | Värdekvot, radvärde, utdelningsestimat, systembyggare |
| `io.py` | klar | Läs omgång från CSV |
| `cli.py` | klar | Kommandorad |
| `collect/` | planerad | Hämtare per källa (Svenska Spel, odds, statistik) |
| `model/` | planerad | Egen modell (Elo/Poisson/xG) som komplement till oddsen |
| `ai/` | planerad | LLM som läser nyheter och föreslår justeringar, förklarar förslag |
| `reduce/` | planerad | Reducerade system (R-system) |
| `backtest/` | planerad | Testa strategin på historiska omgångar |

## Datamodell

Se [`db/schema.sql`](../db/schema.sql) för SQL. Kort:

- **draw**: en omgång (spelnummer, spelstopp, omsättning, jackpott, rätt rad).
- **draw_event**: en av de 13 matcherna i omgången (nr, lag, liga, avspark).
- **streck_snapshot**: folkets streck per match vid en viss tidpunkt. Spara flera,
  eftersom strecken rör sig mycket sista timmarna.
- **odds_snapshot**: odds per match, bolag och tidpunkt. Möjliggör stängningsodds
  och att se hur oddsen rört sig.
- **team_news**: fritext/strukturerad info om skador, avstängningar, rotation,
  med källa och tidpunkt.
- **prediction**: den sannolikhet systemet använde per match och tecken, med
  modellversion. Viktigt för uppföljning.
- **bet_system**: det system som spelades (tecken per match, antal rader, kostnad).
- **payout**: utdelning per vinstgrupp (13, 12, 11, 10 rätt) och antal vinnare.

Principen är att allt sparas **med tidsstämpel och källa**, så att det går att
återskapa exakt vad som var känt vid spelstopp. Annars blir backtester för optimistiska.

## Begränsningar i nuvarande version

- Bara 13-rättsutdelning räknas. 10–12 rätt ger också pengar och kan påverka valet.
- Matcherna antas oberoende, och folkets streck antas spegla hur raderna faktiskt är
  spelade. I verkligheten är folkets rader korrelerade (favoritrader är vanligare
  än streckprocenten antyder), vilket gör skrällrader ännu lite mer värda.
- Fulla system. Reducerade system ger fler garderingar för samma pengar men med
  garanti för t.ex. 12 rätt i stället för 13.
- Vinstfördelningen (andel till 13 rätt, återbetalningsgrad) är antaganden och ska
  kontrolleras mot Svenska Spels aktuella regler.

## Nästa steg, föreslagen ordning

1. **Historik för backtest**: football-data.co.uk har stängningsodds från Pinnacle
   (kolumner PSCH/PSCD/PSCA) för engelska ligor. Matcha mot historiska
   Stryktipsomgångar med streck och utdelning.
2. **Hämtare för aktuell omgång**: streck och matcher från Svenska Spel, odds från
   en oddstjänst.
3. **Backtest** av `build_system` med olika `värdevikt` och budget.
4. **AI-lager**: låt en språkmodell läsa nyheter (skador, rotation) och föreslå
   justeringar av sannolikheterna, med motivering. Logga justeringarna så att man
   kan mäta om de förbättrar eller försämrar.
5. **Reducerade system** och enkelt webbgränssnitt.
