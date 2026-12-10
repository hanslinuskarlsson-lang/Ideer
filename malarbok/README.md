# Målarboken

Ladda upp foton på en eller flera personer och skriv några rader om vad boken ska handla om.
Appen ritar en målarbok i enkel barnstil (svarta linjer, vit bakgrund) med personerna i,
färdig att skriva ut på A4 eller spara som PDF.

## Flöde
1. **Personer** – namn, valfri kort beskrivning ("5 år, alltid keps") och 1–3 foton var.
2. **Beskrivning** – vad boken ska handla om, och antal sidor (4–12, plus omslag).
3. **Planering** (`planBook` i `js/gemini.js`) – en textmodell tittar på fotona och beskrivningen och
   returnerar JSON: titel, tema, en utseendebeskrivning per person och en scen + bildtext per sida.
4. **Omslaget ritas först** med fotona som referens. Varje följande sida får både fotona och omslaget,
   så att personerna ritas likadant på alla sidor.
5. **Rena linjer** (`cleanLines` i `js/images.js`) – bilden skalas upp 2× och grått/färgstick tas bort,
   så att papperet blir vitt och linjerna svarta.
6. **Skriv ut** – `window.print()` med `@page A4`: ett ark per sida, bildtext under bilden.
   Titel och bildtexter går att ändra direkt i förhandsvisningen, och varje sida kan ritas om
   (även med ändrad scen).

## Om Googles filter stoppar fotona
Bildmodeller vägrar ibland att utgå från foton på riktiga personer, särskilt barn. Då ritar appen
samma sida igen utan foton, utifrån den skrivna utseendebeskrivningen från planeringen, och visar
en notis om att likheten blir lägre.

## Nyckel och integritet
Ingen egen server: allt körs i webbläsaren och anropar Gemini direkt med användarens egen nyckel
(aistudio.google.com). Bildgenerering kräver i regel fakturering på nyckeln. Nyckeln sparas i
localStorage; foton och böcker sparas inte alls. Modeller kan bytas under *Gemini-nyckel → Modeller*,
standard är `gemini-flash-latest` för text och `gemini-2.5-flash-image` för bild (med reserver i koden).

## Köra lokalt
```
cd malarbok
python3 -m http.server 8000
```
Öppna http://localhost:8000. Inget byggsteg.

## Nästa steg, om det blir en riktig tjänst
- En liten backend som håller API-nyckeln, tar betalt per bok och skapar PDF på servern.
- Spara böcker (kräver samtycke och radering av foton efter X dagar).
- Fler stilar (t.ex. "mandala", "tecknad serie") och svårighetsgrad efter ålder.
