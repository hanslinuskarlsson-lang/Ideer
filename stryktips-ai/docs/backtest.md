# Backtest

Körd 7 december 2026: `PYTHONPATH=src python3 -m stryktips.backtest --sims 3000`.
Alla siffror finns i [`backtest_resultat.json`](backtest_resultat.json).

## Slutsatser

1. **Folket överspelar favoriter och underspelar skrällar, tydligt och stabilt.** På 257
   riktiga omgångar och 10 000 tecken: tecken med värdekvot under 0,80 streckades till 51 %
   men slog in i 39 % av fallen. Tecken med värdekvot över 1,50 streckades till 11 % men slog
   in i 17 %. Oddsen förutsåg utfallet väl i alla grupper. Det är grunden för värdetänket.
2. **Poolmodellen stämmer.** Med Svenska Spels 15-kronorsregel förutsäger den utdelningen
   per rad inom 1–5 % för 10–12 rätt. Den förutser rätt när en vinstgrupp blir 0 kr i
   98–100 % av omgångarna.
3. **Ingen strategi gick med vinst på de här omgångarna.** Värdestrategierna fick tillbaka
   dubbelt så mycket som det säkra systemet (35 % mot 17 % av insatsen), men ingen kom i
   närheten av 100 %.
4. **Fem år räcker inte för att avgöra lönsamheten.** Enligt modellen har värdestrategierna
   positivt förväntat värde (138–213 %), men medianutfallet över 257 omgångar är bara
   34–66 %, eftersom vinsten kommer från sällsynta storvinster. Det faktiska utfallet ligger
   inom modellens spridning (9:e–46:e percentilen). Det är förenligt med att strategin
   fungerar men haft otur, och med att modellen är för optimistisk.

## Del A: oddsens träffsäkerhet

9 389 matcher från Premier League, Championship och League One 2019/20–2025/26.

| Källa | Metod | Log loss | Brier |
|---|---|---|---|
| Pinnacle stängning | power | **1,0079** | **0,6028** |
| Pinnacle stängning | Shin | 1,0080 | 0,6028 |
| Pinnacle stängning | proportionell | 1,0081 | 0,6029 |
| Snitt alla bolag, stängning | power | 1,0080 | 0,6028 |
| Pinnacle tidiga odds | power | 1,0106 | 0,6048 |
| Bet365 tidiga odds | proportionell | 1,0112 | 0,6050 |

- Stängningsodds slår tidiga odds tydligt. Analysen bör alltså köras så nära spelstopp som möjligt.
- Metoden för att ta bort marginalen spelar mindre roll. Power är marginellt bäst.
- Kryss med 30–40 % sannolikhet slog in något mer sällan än förväntat (28 % mot 31 %, z = −2,1).

## Del B: simulerade omgångar

178 lördagar med 13 matcher klockan 15:00, med en påhittad folkmodell. Del B är ett test av
mekaniken: resultatet beror helt på hur folkmodellen är vald och ersätts av del C. Den visar
att värdestrategier bara lönar sig när folket faktiskt streckar fel. Med ett neutralt folk
ger de ungefär samma som det säkra systemet.

## Del C: riktiga omgångar

257 Stryktipsomgångar (nr 4700–4982, augusti 2021 till december 2026) från Svenska Spels
API: folkets slutliga streck, rätt rad och faktisk utdelning. 57 % av matcherna kopplades
till Pinnacles stängningsodds via football-data.co.uk. Resten (cuper, landskamper, svenska
och spanska ligor, uppskjutna matcher) använder Svenska Spels startodds.

### Folkets streck mot utfallet

| Värdekvot | Tecken | Folkets streck | Odds | Utfall |
|---|---|---|---|---|
| under 0,80 | 441 | 51 % | 39 % | 39 % |
| 0,80–0,95 | 2 697 | 50 % | 44 % | 44 % |
| 0,95–1,05 | 2 218 | 36 % | 36 % | 34 % |
| 1,05–1,20 | 2 222 | 26 % | 29 % | 30 % |
| 1,20–1,50 | 1 791 | 18 % | 24 % | 25 % |
| över 1,50 | 654 | 11 % | 18 % | 17 % |

### Strategier, högst 96 rader per omgång

| Strategi | Insats | Vinst | Faktisk | Modell, medel | Modell, median (10–90 %) | 12+ rätt | 13 rätt |
|---|---|---|---|---|---|---|---|
| Säker (värdevikt 0) | 20 532 | 3 572 | 17 % | 46 % | 40 % (18–84 %) | 15 | 0 |
| Balans (värdevikt 1) | 20 319 | 7 239 | 36 % | 138 % | 66 % (30–259 %) | 7 | 0 |
| Värde (värdevikt 2) | 20 973 | 7 348 | 35 % | 202 % | 58 % (22–315 %) | 2 | 0 |
| Hårt värde (värdevikt 3) | 21 252 | 6 353 | 30 % | 213 % | 34 % (10–229 %) | 1 | 1 |

Faktisk och modell anges som andel av insatsen som kom tillbaka. Hårt värde fick 13 rätt
en gång (omgång 4742), men på en rad som 1 713 andra också hade, så den gav bara 3 419 kr.

## Antaganden och begränsningar

- Verklig sannolikhet = Pinnacles stängningsodds. Stryktipset stänger 15:59, alltså strax
  före de flesta avsparkar, så stängningsodds är i stort sett tillgängliga vid spelstopp.
  Startodds från Svenska Spel är sämre (sätts tidigt i veckan).
- Folkets slutliga streck används. I praktiken måste man spela före spelstopp, när strecken
  fortfarande rör sig lite.
- Poolmodellen antar att folkets rader är oberoende mellan matcherna. Antalet vinnare stämmer
  ändå väl i kontrollen.
- Fulla system. Reducerade system och val av omgångar med jackpott är inte testade.
- Egna raders påverkan på utdelningen räknas i modellen men inte i det faktiska utfallet
  (försumbar effekt med 96 rader).

## Del D: reducerade system

Samma 257 omgångar. Ett grundsystem på upp till 1 296 rader (värdevikt 1) reduceras till
96 rader och jämförs med ett fullt system på 96 rader. Faktisk vinst = Svenska Spels
verkliga utdelning. Kör: `PYTHONPATH=src python3 -m stryktips.backtest`.

| Variant | Insats | Vinst | Faktisk | Modell | 11+ | 12+ | 13 | Största vinst |
|---|---|---|---|---|---|---|---|---|
| Fullt system, 96 rader | 20 319 | 7 239 | 36 % | 125 % | 30 | 7 | 0 | 2 915 kr |
| Värde: 96 av ~1 300 | 24 672 | 15 700 | 64 % | 206 % | 18 | 6 | 1 | 4 085 kr |
| Blandat 0,5: 96 av ~1 300 | 24 672 | 16 590 | 67 % | 176 % | 33 | 6 | 1 | 3 863 kr |
| Blandat 0,8: 96 av ~1 300 | 24 672 | 12 256 | 50 % | 148 % | 45 | 8 | 0 | 1 315 kr |
| Garanti 12 rätt av ~650 | 20 270 | 6 844 | 34 % | 134 % | 29 | 5 | 0 | 1 105 kr |

- Värdeviktad reducering ger nästan dubbelt så mycket tillbaka som ett fullt system med
  samma antal rader. Ingen enskild vinst förklarar skillnaden: den största var 4 085 kr.
- Klassisk garantireducering ger inget utöver det fulla systemet. Garantin gäller bara
  när alla matcher hamnar inom grundsystemet, och den väljer rader efter täckning, inte värde.
- Fortfarande under 100 %. 13-rättsträffen (omgång 4742) var en folklig rad med låg utdelning.

### Hur reduceringen fungerar

Se `src/stryktips/reduce.py`. Förväntad utdelning per rad räknas exakt för 13 och 12 rätt
(raden och dess 26 grannar som utfall, med folkets antal vinnare och 15-kronorsregeln) och
med Monte Carlo för 10 och 11 rätt. En första version räknade allt med Monte Carlo. Den
valde systematiskt rader som råkade sammanfalla med ett sällsynt dragit utfall, vilket
gav orimliga värden på 5 kr per krona.
