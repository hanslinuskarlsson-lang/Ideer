# Medkänsla dagligen – CFT-coach (v0.3)

En liten PWA för daglig träning i compassion focused therapy. En check-in tar 2–3 minuter.

## Flöde
1. **Läge** – vilket känslosystem dominerar: hot, driv eller lugn (+ valfritt känsloord).
2. **Mikroövning** – 60–90 s, vald ur ett kuraterat bibliotek (`js/library.js`).
3. **Hjälpte det?** – ett tryck; appen lär sig vad som fungerar för dig.
4. **Reflektion** – en fråga, svara med några ord eller bara tänk.

## Principer
- **Veckorytm i stället för streak.** Vilodagar bryter ingenting, och efter ett uppehåll välkomnas du tillbaka utan skam.
- **All data lokalt** (localStorage). Exportera/importera JSON under Inställningar.
- **Säkerhet:** stödresurser (112, Mind 90101, 1177) finns alltid och visas automatiskt om en reflektion tyder på kris.

## Hur övningar väljs (`js/planner.js`)
Regelbaserat: dagens system ger grundvikter per kategori, senaste veckans mönster justerar
(t.ex. mycket hot → mer arbete med inre kritikern), och din feedback per övning höjer/sänker den.
Nyligen gjorda övningar undviks. Appen visar kort *varför* övningen valdes.

`state.plan.weights` är kroken för v0.2: en AI-plan som multiplicerar kategorivikterna.

## Köra lokalt
```
cd cft-coach
python3 -m http.server 8000
```
Öppna http://localhost:8000. Inget byggsteg.

## Publicera
Vilken statisk hosting som helst, t.ex. GitHub Pages. Öppna sidan i mobilen och välj
"Lägg till på hemskärmen". Höj `VERSION` i `sw.js` när filer ändras.

## Andning
Andningsövningar visas som en cirkel som växer på inandning och krymper på utandning, med
nedräkning per fas. De ingår i biblioteket och finns också fristående via **Bara andas en stund**
på startsidan (räknas inte som check-in).

Mönster kan ha paus uppe (håll) och nere (vila). *Vila i botten* (4 in · 6 ut · 2 vila) ligger nära
CFT:s lugnande andningsrytm och finns i biblioteket. *Fyrkant* (4-4-4-4) kommer från stresshantering
snarare än CFT och finns därför bara i Bara andas, med en notis om att hålla kan kännas obekvämt.

## Växten (v0.3, `js/plant.js`)
En lågmäld växt i kruka som ritas som SVG utifrån antalet **dagar med check-in** (inte en obruten kedja).
Den får blad, knopp vid 21 dagar och blommor från 30 dagar. Den vissnar aldrig och pratar inte.
Klar-skärmen visar det nya tillskottet och en kort rad vid milstolpar. Bilden lånar CFT:s egen
trädgårdsmetafor: man väljer vad man vill odla och tar hand om det.

## Korren (`js/companion.js`)
Samma filer används som startsida i Android-appen i `snigel/`. Där finns `window.Korren`, och då ersätts växten av
ekorren och nötförrådet. På webben ändras inget.

## AI-anpassning (v0.2, `js/ai.js`)
Aktiveras under Inställningar med en egen Gemini-nyckel (aistudio.google.com).
- Körs **i bakgrunden när appen öppnas eller efter en check-in** – ingen schemaläggning behövs.
- Ny plan hämtas när det finns minst 3 nya check-ins, eller planen är ≥3 dagar gammal och något nytt hänt.
  Efter ett misslyckat försök väntar appen 6 timmar.
- Skickar en sammanfattning av senaste 14 dagarna: läge, känsloord, övning, feedback.
  Reflektionstexter skickas bara om du slår på det.
- Svaret (strukturerad JSON) ger kategorivikter 0.5–2, upp till 5 favoritövningar ur biblioteket,
  ett kort fokus och en förklaring. Allt valideras; okända övningar ignoreras.
- Fokus visas på startsidan. Regelmotorn är alltid grunden – AI:n justerar bara.
- Nyckeln sparas lokalt och exporteras aldrig. Den skickas direkt till Google från telefonen.

## Plan framåt
- AI-förslag på nya övningar som du själv godkänner in i biblioteket.

Appen är ett stöd för daglig träning, inte en ersättning för behandling.
