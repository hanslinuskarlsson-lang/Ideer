# Korren (tidigare Snigel)

Ekorren Korren är en liten kompis med två sidor:
- **Startsidan** är CFT-coachen från `cft-coach/`: check-in, övningar, andning och historik. En check-in ger tre nötter.
- **Pausen** visas innan distraherande appar öppnas. Korren andas med dig medan du väntar. Låter du bli får du dagens
  citat och en nöt till förrådet. Appar och tider väljs under Inställningar → Appar och tider.

Korren blir aldrig ledsen och nötterna kan bara bli fler.

Mappen, paketnamnet `se.snigel` och debugnyckeln heter som förut i testversionen, så att den kan uppdateras ovanpå den gamla.

## Så fungerar pausen
1. Du väljer en till tre appar och hur länge var och en får vara öppen åt gången (1–60 min).
2. När en av dem öppnas visas pausen. **Låt bli** går alltid att trycka på, **Öppna** först efter väntan.
3. Väntan är 6 s för de två första öppningarna per dag och app, sedan 2 s längre per öppning, högst 15 s. Att låta bli eller ta mer tid gör inte väntan längre.
4. Första gången per dag man låter bli visas dagens citat, sedan ekorrens egna ord (från övningarna i `cft-coach`).
   Båda listorna ligger i `paus.html`. Citaten är egna översättningar, utom Karin Boye.
5. När tiden är slut kommer pausen tillbaka, om appen fortfarande är framme.

## Delar
- `app/src/main/assets/paus.html` – pausskärmen. Samma fil är **webbprototypen**: öppnad i en webbläsare
  visar den en låtsad hemskärm att prova från.
- `Vakt.kt` – tjänst som läser Androids användningslogg och märker vilken app som är framme.
- `PausActivity.kt` – visar `paus.html` och kopplar knapparna.
- `MainActivity.kt` – startsidan. Visar filerna i `cft-coach/`, som läggs in i APK:n vid bygget. `js/companion.js` där
  byter växten mot ekorren, och `assets/korren.css` byter utseende. Webbversionen har kvar växten.
  AI-anpassningen är avstängd här, eftersom appen saknar internet.
- `AppvalActivity.kt` – appar, tider och namn. `Minne.kt` – det som sparas.

Appen läser inte skärmens innehåll och har ingen internetbehörighet. Allt sparas på telefonen.

## Installera (Android 10 eller senare)
1. Öppna [korren.apk](https://github.com/hanslinuskarlsson-lang/ideer/releases/latest/download/korren.apk) på telefonen och installera.
2. Öppna Korren → **Välj appar som ska få en paus** och ge de två tillstånden: **användningsåtkomst** och **visning över andra appar**.
3. Säger Android att en inställning är begränsad: Inställningar → Appar → Korren → ⋮ →
   **Tillåt begränsade inställningar**, och gör om steg 2.
4. Välj appar och tider.

Uppdatera genom att installera en ny APK ovanpå. Inställningarna finns kvar.

Appen använder med flit inte tillgänglighetstjänsten: Play Protect blockerar nedladdade appar som gör det.

Stänger telefonen av appen i bakgrunden (vanligt på bl.a. Samsung och Xiaomi): sätt batteri till **Obegränsad**.

## Bygga
```
cd snigel && gradle assembleDebug          # kräver Android SDK 35
test/emulator.sh app/build/outputs/apk/debug/app-debug.apk   # pausen
test/coach.sh app/build/outputs/apk/debug/app-debug.apk
```
### Två versioner
- **Delningsversionen** (`se.korren.app`) är den man installerar. Den signeras med en hemlig nyckel som bara finns som
  hemligheten `KORREN_NYCKEL` i repots inställningar och hos ägaren. Höj `versionName` i `app/build.gradle.kts` och pusha:
  när testerna är godkända skapas en ny release. Tappas nyckeln bort går appen inte längre att uppdatera.
- **Testversionen** (`se.snigel`, `snigel-apk` under Actions) är för tester och äldre installationer.

`app/debug.keystore` är en vanlig debugnyckel med känt lösenord. Den ligger här för att uppdateringar ska kunna
installeras ovanpå varandra. Repot är publikt, så installera bara APK:er du själv hämtat från Actions.
