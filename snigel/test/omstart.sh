#!/usr/bin/env bash
# Installerar om och startar appen flera gånger: startsidan ska ritas varje gång.
set -u
APK=$1; UT=${2:-skarmbilder}; mkdir -p "$UT"; FEL=0
steg() { local t=$1 vad=$2; shift 2; timeout "$t" "$@"; local r=$?; [ $r = 124 ] && echo "FEL  $vad hängde sig i $t s"; return $r; }
timeout 60 adb root; timeout 60 adb wait-for-device; sleep 2
for i in $(seq 8); do
  timeout 40 adb uninstall se.snigel >/dev/null 2>&1
  # Android städar efter den gamla installationen i ungefär tio sekunder och kan då avsluta den nya
  [ $i = 1 ] || sleep 15
  steg 60 "installation $i" adb install "$APK" >/dev/null || { FEL=1; break; }
  timeout 10 adb logcat -c
  T=$SECONDS
  steg 40 "start $i" adb shell am start -W -n se.snigel/.MainActivity > /tmp/start.txt; R=$?
  RITAD=
  [ $R = 0 ] && for _ in $(seq 8); do
    timeout 20 adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
    timeout 10 adb exec-out cat /sdcard/ui.xml | grep -q 'text="Inställningar"' && { RITAD=1; break; }; sleep 1
  done
  timeout 10 adb shell rm -f /sdcard/ui.xml
  if [ -n "$RITAD" ]; then echo "OK   start $i ritad ($(grep -oE 'TotalTime: [0-9]+' /tmp/start.txt) ms)"; continue; fi
  echo "FEL  start $i ritades inte på $((SECONDS - T)) s"; FEL=1
  timeout 10 adb exec-out screencap -p > "$UT/fel-$i.png"
  timeout 10 adb shell cat /proc/loadavg | sed 's/^/DIAG last /'
  timeout 10 adb shell ps -A | grep -iE 'snigel|webview' | sed 's/^/DIAG /'
  P=$(timeout 10 adb shell pidof se.snigel | tr -d '\r'); echo "DIAG pid $P"
  [ -n "$P" ] && timeout 30 adb shell debuggerd -b "$P" > /tmp/stack.txt 2>&1
  awk '/sysTid='"${P:-x}"'$/{p=1} p{print} /^$/{if(p)exit}' /tmp/stack.txt | head -45 | cut -c1-190 | sed 's/^/DIAG stack /'
  timeout 10 adb shell dumpsys activity activities | grep -E 'topResumed|snigel' | head -8 | sed 's/^/DIAG /'
  timeout 20 adb logcat -d -v time | grep -vE 'nativeloader|ziparchive' | grep -E 'se\.snigel|WebView|chromium|cr_|ANR|Displayed|am_|lowmem|Zygote|DEBUG' | tail -60 | cut -c1-210 | sed 's/^/DIAG /'
  break
done
[ -n "$(ls "$UT")" ] || timeout 10 adb exec-out screencap -p > "$UT/start.png"
[ $FEL = 0 ] && echo 'ALLT OK' || echo 'NÅGOT FALLERADE'
exit $FEL
