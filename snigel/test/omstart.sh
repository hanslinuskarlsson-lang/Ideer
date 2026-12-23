#!/usr/bin/env bash
# Installerar om och startar appen flera gånger: startsidan ska ritas varje gång.
set -u
APK=$1; UT=${2:-skarmbilder}; mkdir -p "$UT"; FEL=0
adb install -r "$APK" >/dev/null || exit 1
for i in 1 2 3 4 5 6 7 8; do
  adb uninstall se.snigel >/dev/null; adb install "$APK" >/dev/null; adb logcat -c
  T=$SECONDS; adb shell am start -W -n se.snigel/.MainActivity 2>&1 | grep -E 'Status|TotalTime' | tr '\r\n' '  '; echo
  RITAD=
  for _ in $(seq 12); do
    adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
    adb exec-out cat /sdcard/ui.xml | grep -q 'text="Inställningar"' && { RITAD=1; break; }; sleep 1
  done
  adb shell rm -f /sdcard/ui.xml
  if [ -n "$RITAD" ]; then echo "OK   start $i efter $((SECONDS - T)) s"; continue; fi
  echo "FEL  start $i ritades inte på $((SECONDS - T)) s"; FEL=1
  adb exec-out screencap -p > "$UT/fel-$i.png"
  P=$(adb shell pidof se.snigel | tr -d '\r'); echo "DIAG pid $P"
  adb shell ps -A | grep -iE 'snigel|webview' | sed 's/^/DIAG /'
  adb shell su 0 debuggerd -b "$P" 2>&1 | grep -A25 '"se.snigel"' | sed 's/^/DIAG /'
  adb shell dumpsys activity activities | grep -E 'topResumed|snigel' | head -8 | sed 's/^/DIAG /'
  adb logcat -d | grep -iE 'snigel|webview|chromium|ANR|cr_' | tail -50 | cut -c1-220 | sed 's/^/DIAG /'
  break
done
[ -n "$(ls "$UT")" ] || adb exec-out screencap -p > "$UT/start.png"
[ $FEL = 0 ] && echo 'ALLT OK' || echo 'NÅGOT FALLERADE'
exit $FEL
