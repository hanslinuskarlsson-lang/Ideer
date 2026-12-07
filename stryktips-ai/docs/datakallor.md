# Datakällor

Läget december 2026. Mycket av detta ändras snabbt. Kontrollera villkor, priser och
användarvillkor hos respektive tjänst innan något byggs på dem. Flera av källorna
nedan är leverantörers egna jämförelser och därför inte neutrala.

## 1. Stryktipset: matcher, streck, omsättning, utdelning

Testat 7 december 2026. Svenska Spel har två varianter av sitt JSON-API:

| Ändpunkt | Nyckel | Svar |
|---|---|---|
| `https://api.www.svenskaspel.se/draw/1/stryktipset/draws` | Nej | Öppna omgångar (tom lista när ingen omgång är öppen) |
| `https://api.www.svenskaspel.se/draw/1/stryktipset/draws/{nr}` | Nej | En omgång: 13 matcher med lag, liga, avspark, `svenskaFolket` (streck, både slutligt och en tidigare referens), `startOdds` (Svenska Spels odds), `tioTidningarsTips`, omsättning |
| `https://api.www.svenskaspel.se/draw/1/stryktipset/draws/{nr}/result` | Nej | Rätt rad, resultat och `distribution`: antal vinnare och utdelning per rad för 13, 12, 11 och 10 rätt |
| `https://api.www.svenskaspel.se/external/1/draw/stryktipset/draws` | Ja (`accesskey`) | Svarar 401 Not authenticated utan nyckel. Den officiella partnervarianten. |

- Historiken går tillbaka till åtminstone 2017 (omgång 4500 = juli 2021, 4982 = 5 december 2026).
- Hämtaren finns i `src/stryktips/collect/svenskaspel.py`. Den cachar varje omgång som en fil och väntar mellan anropen.
- Fältet `svenskaFolket` har två värden: `one/x/two` (senaste) och `refOne/refX/refTwo` (en tidigare tidpunkt samma dag). Vid hämtning efter spelstopp är `one/x/two` folkets slutliga streck.
- Ändpunkterna utan nyckel är inofficiella och odokumenterade. Webbplatsen själv använder dem, men de kan ändras utan förvarning, och det finns ingen uttrycklig tillåtelse att använda dem. För privat analys med få anrop är risken låg. För något som delas eller körs i större skala: be Svenska Spel om nyckel till `external`-varianten, som enligt [pot-bot](https://github.com/kotlinski/pot-bot) fås genom att mejla dem.
- Exemplet [Stryktipset-Website-API-Integration](https://github.com/lagerqvisst/Stryktipset-Website-API-Integration) som brukar nämnas är en skoluppgift som hämtar från en egen tjänst på Heroku, inte från Svenska Spel, och går inte att använda.

## 2. Odds

Skarpa marknader (Pinnacle, Betfair Exchange) är de viktigaste, eftersom deras odds
ligger närmast verklig sannolikhet.

| Källa | Vad | Kostnad | Kommentar |
|---|---|---|---|
| Pinnacle eget API | Skarpaste oddsen | Stängt för allmänheten sedan 23 juli 2025 | Bara skräddarsydd åtkomst för utvalda storspelare och partner (api@pinnacle.com). [Pinnacles dokumentation](https://github.com/pinnacleapi/pinnacleapi-documentation) |
| Betfair Exchange API | Börsodds, marknadens pris | Gratis utvecklarnyckel, kräver konto | Betfair har ingen svensk licens. Kontrollera om det går att få konto och nyckel från Sverige. |
| The Odds API | Många bolag, 1X2 för fotboll | Gratis ca 500 krediter/månad enligt jämförelsesidor | Enligt konkurrenters jämförelser saknas Pinnacle i listan eller hämtas från publik webb med fördröjning. Räcker för en omgång i veckan. |
| OddsPapi, SportsGameOdds, odds-api.io | Aggregatorer med Pinnacle och Betfair | Gratisnivåer finns enligt egna uppgifter | Leverantörernas egna sidor. Jämför själv. ([OddsPapi](https://oddspapi.io/blog/?p=2498), [SportsGameOdds](https://sportsgameodds.com/blog/alternatives-to-the-odds-api), [odds-api.io](https://odds-api.io/blog/pinnacle-api-shutdown-alternatives)) |
| PinnWire, PinnFeed, pinnapi m.fl. | Återförsäljer Pinnacle-odds | Gratisnivå ca 100 anrop/dag, betalt från ca 99 USD/mån | Tredjepart, okänd tillförlitlighet. ([genomgång](https://dev.to/ryankr/pinnacle-killed-its-public-api-heres-how-to-get-pinnacle-odds-in-2026-with-code-39pe)) |
| Svenska bolag (Unibet, Svenska Spel Oddset m.fl.) | Mjukare odds, ofta högre marginal | Via aggregator | Bra som komplement med lägre vikt. |

**Förslag:** börja med en aggregator med gratisnivå som har Pinnacle. En omgång i
veckan med 13 matcher är bara några anrop.

## 3. Historik för backtest

| Källa | Vad | Kommentar |
|---|---|---|
| [football-data.co.uk](https://www.football-data.co.uk/) | CSV per liga och säsong: resultat, odds från flera bolag, Pinnacles stängningsodds | Gratis. Kolumner PSCH/PSCD/PSCA = Pinnacle stängning 1/X/2 ([exempel](https://dm13450.github.io/2019/01/10/Odds-and-Winning.html)). Täcker engelska ligor och de flesta stora europeiska. Kontrollera rubrikerna i en aktuell fil. |
| Python-paketet [soccerdata](https://soccerdata.readthedocs.io/en/latest/datasources/MatchHistory.html) | Läser football-data.co.uk m.fl. | Smidigt för att hämta många säsonger. |
| Historiska Stryktipsomgångar | Rätt rad, streck, utdelning | Via Svenska Spels API (nyckel). Utan streckhistorik går det inte att backtesta värdedelen. |

## 4. Statistik (egen modell)

| Källa | Vad | Kommentar |
|---|---|---|
| FBref | Resultat, tabeller | Avancerad statistik (xG m.m.) borttagen sedan 20 januari 2026 efter att Opta avslutat avtalet ([Awful Announcing](https://awfulannouncing.com/soccer/sports-reference-pulls-advanced-data-agreement-violation-dispute.html)). |
| Understat | xG/xA för de största europeiska ligorna | Gratis, men täcker inte Championship och lägre ligor, som ofta finns på kupongen. |
| Sofascore, FotMob | xG på matchsidor | Inget officiellt öppet API. |
| clubelo.com | Elo-tal för europeiska klubbar | Gratis CSV-API, bra baslinje. |
| Betalda API:er (Sportmonks, API-Football m.fl.) | Startelvor, skador, statistik | Kostar, men täcker lägre ligor. |

## 5. Nyheter och skador (AI-lagret)

- Klubbarnas officiella kanaler och presskonferenser inför matchen.
- Nyhetssajter och lokalpress, särskilt för lägre engelska ligor.
- Startelvor publiceras ca 1 timme före avspark. Stryktipsets spelstopp är oftast
  före första avspark, så det är förväntade startelvor som gäller.

En språkmodell kan sammanfatta nyhetsläget per match och föreslå en justering av
sannolikheten. Viktigt: oddsen på skarpa marknader reagerar redan på nyheter, så
värdet ligger främst i att **folket** inte hunnit reagera, inte i att slå oddsen.

## Prioritering

1. Mejla Svenska Spel om API-nyckel (streck är kärnan).
2. Välj en oddsaggregator med Pinnacle och gratisnivå.
3. Ladda ned football-data.co.uk för backtest av sannolikheterna.
4. Clubelo som enkel egen modell att jämföra mot oddsen.
