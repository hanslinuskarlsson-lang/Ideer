#!/usr/bin/env bash
# Provar hela kedjan i en emulator: vakten märker appen, pausen visas, båda knapparna och tiden fungerar.
set -u
APK=$1; UT=${2:-skarmbilder}; mkdir -p "$UT"; FEL=0
framme() { adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity'; }
bild() { adb exec-out screencap -p > "$UT/$1.png"; }
# Vad som hände i appen och hur belastad maskinen var
diag() {
  adb shell cat /proc/loadavg | sed 's/^/DIAG last /'
  adb shell top -b -n1 -m 8 | tail -8 | sed 's/^/DIAG top /'
  P=$(adb shell pidof se.snigel | tr -d '\r')
  adb shell su 0 debuggerd -b "$P" 2>&1 | grep -A22 '"se.snigel"' | cut -c1-170 | sed 's/^/DIAG stack /'
  adb logcat -d -v time | grep -E 'Korren|Choreographer|Displayed|ANR in|Slow|START u0|WebViewFactory|cr_' | grep -vE 'gms|vending' | tail -45 | cut -c1-210 | sed 's/^/DIAG /'
  echo 'DIAG ----'
}
# vanta <mönster> <sekunder> <vad>
vanta() {
  for _ in $(seq "$2"); do framme | grep -qE "$1" && { echo "OK   $3"; return; }; sleep 1; done
  echo "FEL  $3 (framme: $(framme))"; FEL=1
  diag
}
APP=
for a in com.google.android.deskclock com.android.deskclock com.google.android.contacts com.android.contacts com.android.settings; do
  adb shell pm path $a >/dev/null 2>&1 && { APP=$a; break; }
done
echo "Provapp: $APP"
starta() { adb shell monkey -p "$APP" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; }

adb install -r "$APK" || exit 1
adb shell "run-as se.snigel sh -c 'mkdir -p shared_prefs && cat > shared_prefs/snigel.xml'" <<XML
<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map><int name="minuter_$APP" value="1" /><set name="valda"><string>$APP</string></set></map>
XML
adb shell am start -n se.snigel/.MainActivity >/dev/null; sleep 9; bild 0a-start
adb shell am start -n se.snigel/.AppvalActivity >/dev/null; sleep 3; bild 0b-tillstand
adb shell appops set se.snigel GET_USAGE_STATS allow
adb shell appops set se.snigel SYSTEM_ALERT_WINDOW allow
adb shell input keyevent HOME; sleep 1
adb shell am start -n se.snigel/.AppvalActivity >/dev/null; sleep 10; bild 0c-appval
adb shell input keyevent HOME; sleep 2

starta; vanta 'se.snigel/.PausActivity' 15 'pausen visas när appen öppnas'
sleep 1; bild 1-paus
adb shell input keyevent SLEEP; sleep 2; adb shell input keyevent WAKEUP; adb shell wm dismiss-keyguard
vanta 'PausActivity' 10 'pausen finns kvar efter att skärmen släckts'
sleep 2; framme | grep -q PausActivity || { echo 'FEL  pausen försvann efter upplåsning'; FEL=1; }
sleep 1; adb shell input keyevent BACK; sleep 2
framme | grep -qE "snigel|$APP" && { echo "FEL  bakåt går till hemskärmen ($(framme))"; FEL=1; } || echo 'OK   bakåt går till hemskärmen'

# Knapparna ligger längst ner: mät från skärmens storlek och täthet (56 + 8 + 64 dp, 28 dp marginal)
read -r B H <<<"$(adb shell wm size | tail -1 | grep -oE '[0-9]+x[0-9]+' | tr x ' ')"
D=$(adb shell wm density | tail -1 | grep -oE '[0-9]+')
NAV=$(adb shell dumpsys window | grep -oE 'type=navigationBars.*frame=\[0,[0-9]+\]' | head -1 | grep -oE '[0-9]+\]$' | tr -d ']')
BOTTEN=${NAV:-$((H - 48 * D / 160))}
[ "$BOTTEN" -gt $((H / 2)) ] || BOTTEN=$((H - 48 * D / 160))
tryck() { adb shell input tap $((B / 2)) $((BOTTEN - $1 * D / 160)); }
echo "Skärm ${B}x$H täthet $D botten $BOTTEN"

starta; vanta 'PausActivity' 10 'pausen visas igen'
sleep 1; tryck 56; sleep 1
framme | grep -q PausActivity && echo 'OK   Öppna är låst under väntan' || { echo 'FEL  Öppna är låst under väntan'; FEL=1; }
sleep 8; bild 2-redo; tryck 56
vanta "$APP" 5 'Öppna släpper in i appen'
T=$SECONDS; sleep 2; bild 3-appen
adb shell input keyevent HOME; sleep 2; starta; sleep 3
framme | grep -q "$APP" && echo 'OK   ingen ny paus inom tiden' || { echo "FEL  ingen ny paus inom tiden ($(framme))"; FEL=1; }
vanta 'PausActivity' 70 'pausen kommer tillbaka när tiden är slut'
echo "     efter $((SECONDS - T)) s"
sleep 9; bild 4-slut
tryck 120; sleep 1; bild 5-vilar; sleep 9
framme | grep -qE "snigel|$APP" && { echo "FEL  Klart för nu går till hemskärmen ($(framme))"; FEL=1; } || echo 'OK   Klart för nu går till hemskärmen'

starta; vanta 'PausActivity' 10 'tredje pausen visas'; sleep 1; tryck 120; sleep 2; bild 6-citat; sleep 8
adb shell run-as se.snigel cat shared_prefs/snigel.xml | tee "$UT/minne.xml"
grep -q "name=\"forsok:.*$APP\" value=\"3\"" "$UT/minne.xml" && echo 'OK   släckt skärm räknas inte som försök' || { echo 'FEL  släckt skärm räknas inte som försök'; FEL=1; diag; }
grep -q "name=\"oppnat:.*$APP\" value=\"1\"" "$UT/minne.xml" && echo 'OK   bara öppningen förlänger väntan' || { echo 'FEL  bara öppningen förlänger väntan'; FEL=1; }
grep -q 'name="notter" value="1"' "$UT/minne.xml" && echo 'OK   Låt bli ger en nöt' || { echo 'FEL  Låt bli ger en nöt'; FEL=1; }

adb shell am start --activity-clear-top -n se.snigel/.MainActivity >/dev/null
vanta 'se.snigel/.MainActivity' 5 'startsidan visas'
sleep 5; bild 7-start-med-not
adb shell input keyevent BACK; sleep 2
framme | grep -q snigel && { echo 'FEL  bakåt stänger startsidan'; FEL=1; } || echo 'OK   bakåt stänger startsidan'
adb install -r "$APK" >/dev/null; sleep 4; adb shell input keyevent HOME; sleep 1
starta; vanta 'PausActivity' 10 'pausen fungerar efter uppdatering utan att appen öppnats'
adb shell input keyevent BACK; sleep 1

adb root >/dev/null 2>&1; adb wait-for-device; sleep 2
starta; sleep 3; adb shell input keyevent HOME; sleep 2
P1=$(adb shell pidof se.snigel | tr -d '\r'); adb shell kill -9 $P1; starta
vanta 'PausActivity' 60 'pausen kommer tillbaka när Android avslutat appen'
P2=$(adb shell pidof se.snigel | tr -d '\r'); [ -n "$P2" ] && [ "$P1" != "$P2" ] && echo "OK   appen startades om ($P1 -> $P2)" || { echo "FEL  appen startades om ($P1 -> $P2)"; FEL=1; }

adb logcat -d -b crash | grep -A15 se.snigel && { echo 'FEL  krasch i loggen'; FEL=1; }
[ $FEL = 0 ] && echo 'ALLT OK' || echo 'NÅGOT FALLERADE'
exit $FEL
