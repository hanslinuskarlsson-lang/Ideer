#!/usr/bin/env bash
# Provar startsidan i en emulator: namnbyte, check-in, export, ominstallation med import, och stödlinjens länk.
set -u
APK=$1; UT=${2:-skarmbilder}; mkdir -p "$UT"; FEL=0
bild() { adb exec-out screencap -p > "$UT/$1.png"; }
ok() { if [ "$1" = 0 ]; then echo "OK   $2"; else echo "FEL  $2"; FEL=1; bild "fel-$FEL-$RANDOM"; fi; }
# Mitten av första elementet vars text matchar, eller inget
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
minne() { adb shell run-as se.snigel cat shared_prefs/snigel.xml; }
start() { adb shell am start -n se.snigel/.MainActivity >/dev/null; sleep 6; }

adb install -r "$APK" || exit 1
start
tryck 'Byt namn'; adb shell input keyevent KEYCODE_MOVE_END; for _ in 1 2 3 4 5 6 7 8; do adb shell input keyevent DEL; done
adb shell input text Nisse; tryck '(?i)spara'
finns 'Nisse'; ok $? 'namnbytet syns på startsidan'; bild 1-namn

tryck 'Starta check-in.*'; tryck 'Hot.*'; tryck 'orolig'; tryck 'Börja'
for _ in $(seq 12); do finns 'Hjälpte|Nästa|Klar|Hoppa vidare' || break; adb shell input tap $P; sleep 1; [ -n "$(var 'Jag tänkte på det')" ] && break; done
tryck 'Jag tänkte på det'
finns 'Nisse gömde 3 nötter.*'; ok $? 'hel check-in ger 3 nötter'; bild 2-klart
tryck 'Till start'

adb shell input swipe 500 1800 500 600; tryck 'Behöver du stöd nu\?'; tryck '90101'; sleep 2
adb shell dumpsys activity activities | grep topResumedActivity | grep -qi dialer; ok $? 'stödlinjens nummer öppnar telefonen'; bild 3-telefon
adb shell am force-stop se.snigel; start

adb shell input swipe 500 1800 500 600; tryck 'Inställningar'; tryck 'Exportera \(JSON\)'; sleep 2; bild 4-export
tryck '(?i)save|spara'; sleep 3
FIL=$(adb shell 'ls /sdcard/Download/ | grep cft-coach' | tr -d '\r' | head -1)
[ -n "$FIL" ] && adb exec-out cat "/sdcard/Download/$FIL" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["korren"]=={"notter":3,"namn":"Nisse"} and len(d["checkins"])==1'
ok $? "exporten innehåller check-in, nötter och namn ($FIL)"

adb uninstall se.snigel >/dev/null; adb install "$APK" >/dev/null; adb logcat -c; start
sleep 5
if ! finns 'Inställningar'; then
  echo 'DIAG startsidan ritas inte'
  P=$(adb shell pidof se.snigel | tr -d '\r'); echo "DIAG pid $P"
  adb shell ps -A | grep -iE 'snigel|webview' | sed 's/^/DIAG /'
  adb shell su 0 debuggerd -b $P 2>&1 | grep -A28 '"se.snigel"' | sed 's/^/DIAG /'
  adb shell dumpsys activity activities | grep -E 'topResumed|snigel' | head -12 | sed 's/^/DIAG /'
  adb logcat -d | grep -iE 'snigel|webview|chromium|ANR|cr_' | tail -60 | sed 's/^/DIAG /'
fi
adb shell input swipe 500 1800 500 600; tryck 'Inställningar'; tryck 'Importera'; sleep 3; bild 5-import
tryck "${FIL//./\\.}.*"; sleep 3; bild 6-aterstalld
finns 'Ni har 3 nötter i förrådet\.' && finns 'Nisse' && finns 'Du har checkat in idag.*'
ok $? 'importen återställer allt efter ominstallation'
minne | grep -q 'name="notter" value="3"'; ok $? 'nötterna sparas i appen'

adb logcat -d -b crash | grep -A15 se.snigel && ok 1 'krasch i loggen'
[ $FEL = 0 ] && echo 'ALLT OK' || echo 'NÅGOT FALLERADE'
exit $FEL
