# Medkänsla dagligen – CFT-coach (v0.1)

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

## Plan framåt
- **v0.2** – AI-anpassning i bakgrunden när appen öppnas (ingen schemaläggning).
  Egen Gemini-nyckel sparad lokalt, anonymiserad sammanfattning, svar som vikter + kort notis.
  Regelmotorn är alltid fallback.
- **v0.3** – en lågmäld figur/växt som växer med dina check-ins och aldrig straffar uppehåll.

Appen är ett stöd för daglig träning, inte en ersättning för behandling.
