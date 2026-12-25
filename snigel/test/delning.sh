#!/usr/bin/env bash
# Provar delningsversionen som en ny användare: installera, ge tillstånd, välj en app, få pausen.
# Startas med: delning.sh korren.apk skarmbilder
set -u
APK=$1; UT=${2:-skarmbilder}; mkdir -p "$UT"; FEL=0; ID=se.korren.app
bild() { adb exec-out screencap -p > "$UT/$1.png"; }
ok() { if [ "$1" = 0 ]; then echo "OK   $2"; else echo "FEL  $2"; FEL=1; bild "fel-$RANDOM"; adb logcat -d | grep -iE 'korren|AndroidRuntime' | tail -30 | cut -c1-200 | sed 's/^/DIAG /'; fi; }
var() {
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1 || return
  adb exec-out cat /sdcard/ui.xml | python3 -c '
import re,sys,xml.etree.ElementTree as E
try: rot=E.fromstring(sys.stdin.buffer.read())
except E.ParseError: sys.exit()
for n in rot.iter("node"):
    if any(re.fullmatch(sys.argv[1], n.get(a) or "", re.S) for a in ("text","content-desc")):
        x,y,X,Y=map(int,re.findall(r"\d+",n.get("bounds")))
        if X>x and Y>y: print((x+X)//2,(y+Y)//2); break' "$1"
}
finns() { for _ in 1 2 3 4 5 6 7 8; do P=$(var "$1"); [ -n "$P" ] && return 0; sleep 1; done; return 1; }
tryck() { if finns "$1"; then adb shell input tap $P; sleep 1; else ok 1 "hittar \"$1\""; return 1; fi; }
framme() { adb shell dumpsys activity activities | grep -m1 topResumedActivity; }

# Skärmläsningen väntar på att allt står stilla, och i pausen rör sig ekorren hela tiden. emulator.sh provar med rörelse
for s in window_animation transition_animation animator_duration; do adb shell settings put global ${s}_scale 0; done

adb install "$APK"; ok $? 'installeras'
adb shell pm list packages | tr -d '\r' | grep -qx "package:$ID"; ok $? "paket-id är $ID"
adb shell am start -n $ID/se.snigel.MainActivity >/dev/null; sleep 5
finns 'Inställningar'; ok $? 'startsidan ritas'; bild 1-start
V=$(grep -oP 'versionName = "\K[^"]+' snigel/app/build.gradle.kts)
tryck 'Inställningar'; for _ in 1 2 3; do adb shell input swipe 500 1800 500 400 200; done; sleep 1
finns "Version $V"; ok $? "inställningarna visar version $V"; bild 1b-version
adb logcat -c; tryck 'Se senaste versionen'; sleep 2
adb logcat -d | grep 'START u0' | grep -q 'dat=https://github.com'; ok $? 'länken öppnas i webbläsaren'
adb shell input keyevent HOME; sleep 1; adb shell monkey -p $ID -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 3
framme | grep -q "$ID/se.snigel.MainActivity"; ok $? 'Korren ligger överst när den öppnas igen'
tryck 'Tillbaka'
tryck 'Välj appar som ska få en paus'; finns 'Tillåt användningsåtkomst'; ok $? 'ber om tillstånd'; bild 2-tillstand
adb shell appops set $ID GET_USAGE_STATS allow; adb shell appops set $ID SYSTEM_ALERT_WINDOW allow
adb shell input keyevent HOME; sleep 1; adb shell am start -n $ID/se.snigel.AppvalActivity >/dev/null; sleep 2
tryck 'Clock'; tryck '1 min'; finns '1 min'; ok $? 'appen går att välja'; bild 3-vald
adb shell input keyevent HOME; sleep 2
adb shell monkey -p com.android.deskclock -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
for _ in $(seq 15); do framme | grep -q "$ID/se.snigel.PausActivity" && break; sleep 1; done
framme | grep -q "$ID/se.snigel.PausActivity"; ok $? 'pausen visas'
finns 'Låt bli'; ok $? 'pausen ritas'; [ -n "$P" ] || adb shell uiautomator dump /sdcard/ui.xml 2>&1 | sed 's/^/DIAG /'; bild 4-paus
tryck 'Låt bli'; sleep 10; framme | grep -qE "$ID|deskclock"; [ $? = 1 ]; ok $? 'Låt bli går till hemskärmen'
adb logcat -d -b crash | grep -q "$ID"; [ $? = 1 ]; ok $? 'ingen krasch'
[ $FEL = 0 ] && echo 'ALLT OK' || echo 'NÅGOT FALLERADE'
exit $FEL
