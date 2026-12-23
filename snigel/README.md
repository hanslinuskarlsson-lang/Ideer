# Snigel

En paus innan distraherande appar öppnas. En snigel kryper över skärmen medan du väntar, och drar in
sig i skalet och vilar om du låter bli. Den blir aldrig ledsen, och inga streaks kan gå sönder.

## Så fungerar det
1. Du väljer en till tre appar och hur länge var och en får vara öppen åt gången (1–60 min).
2. När en av dem öppnas visas pausen. **Låt bli** går alltid att trycka på, **Öppna** först efter väntan.
3. Väntan är 6 s de två första gångerna per dag och app, sedan 2 s längre per gång, högst 15 s.
4. När tiden är slut kommer pausen tillbaka, om appen fortfarande är framme.

## Delar
- `app/src/main/assets/paus.html` – pausskärmen. Samma fil är **webbprototypen**: öppnad i en webbläsare
  visar den en låtsad hemskärm att prova från.
- `Vakt.kt` – tjänst som läser Androids användningslogg och märker vilken app som är framme.
- `PausActivity.kt` – visar `paus.html` och kopplar knapparna.
- `MainActivity.kt` – inställningar. `Minne.kt` – det som sparas.

Appen läser inte skärmens innehåll och har ingen internetbehörighet. Allt sparas på telefonen.

## Installera (Android 10 eller senare)
1. Hämta `snigel-apk` från senaste körningen av **Snigel (Android)** under Actions, packa upp och öppna APK:n på telefonen.
2. Öppna Snigel och ge de två tillstånden: **användningsåtkomst** och **visning över andra appar**.
3. Säger Android att en inställning är begränsad: Inställningar → Appar → Snigel → ⋮ →
   **Tillåt begränsade inställningar**, och gör om steg 2.
4. Välj appar och tider.

Uppdatera genom att installera en ny APK ovanpå. Inställningarna finns kvar.

Snigel använder med flit inte tillgänglighetstjänsten: Play Protect blockerar nedladdade appar som gör det.

Stänger telefonen av Snigel i bakgrunden (vanligt på bl.a. Samsung och Xiaomi): sätt batteri till **Obegränsad**.

## Bygga
```
cd snigel && gradle assembleDebug          # kräver Android SDK 35
test/emulator.sh app/build/outputs/apk/debug/app-debug.apk
```
`app/debug.keystore` är en vanlig debugnyckel med känt lösenord. Den ligger här för att uppdateringar ska kunna
installeras ovanpå varandra. Repot är publikt, så installera bara APK:er du själv hämtat från Actions, och byt till en
hemlig nyckel om appen någon gång ska spridas.
