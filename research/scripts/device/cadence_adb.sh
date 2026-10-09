#!/usr/bin/env bash
# Single gateway for every phone command in the evidence runs. It confines
# actions to com.siby18.cadence and logs each call for later audit.
set -euo pipefail
# Git Bash rewrites /sdcard/... arguments into Windows paths unless disabled.
export MSYS_NO_PATHCONV=1
winpath() { if command -v cygpath >/dev/null; then cygpath -w "$1"; else echo "$1"; fi; }

ADB="${ADB:-/d/Android/platform-tools/adb.exe}"
PKG="com.siby18.cadence"
LOG="$(dirname "$0")/adb_audit.log"
REMOTE_DIR="files/eval"

log() { printf '%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >>"$LOG"; }

focused_pkg() {
  "$ADB" shell dumpsys window | tr -d '\r' \
    | sed -n 's/.*mCurrentFocus=Window{[^ ]* [^ ]* \([^/}]*\).*/\1/p' | head -1
}

require_cadence_focus() {
  local f; f="$(focused_pkg)"
  if [[ "$f" != "$PKG" ]]; then
    log "REFUSED $* (focus=$f)"
    echo "refused: foreground app is '$f', not $PKG" >&2
    exit 3
  fi
}

cmd="${1:-}"; shift || true
case "$cmd" in
  install)     # install|reinstall the Cadence APK only
    apk="$1"
    pkg_in_apk="$("${AAPT:-aapt}" dump badging "$(winpath "$apk")" 2>/dev/null | sed -n "s/package: name='\([^']*\)'.*/\1/p" || true)"
    if [[ "$pkg_in_apk" != "$PKG" ]]; then log "REFUSED install $apk (package '$pkg_in_apk')"; echo "refused: APK package '$pkg_in_apk' is not $PKG" >&2; exit 3; fi
    log "install $apk"; "$ADB" install -r "$(winpath "$apk")" ;;
  launch)      log "launch"; "$ADB" shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null ;;
  stop)        log "force-stop"; "$ADB" shell am force-stop "$PKG" ;;
  tap)         [[ "${1:-}" =~ ^[0-9]+$ && "${2:-}" =~ ^[0-9]+$ ]] || { log "REFUSED tap args '$*'"; echo "refused: tap needs two integers" >&2; exit 3; }
               require_cadence_focus "tap $*"; log "tap $1 $2"; "$ADB" shell input tap "$1" "$2" ;;
  back)        require_cadence_focus "back"; log "back"; "$ADB" shell input keyevent 4 ;;
  ui-dump)     log "ui-dump"; "$ADB" shell uiautomator dump /sdcard/cadence_ui.xml >/dev/null; "$ADB" exec-out cat /sdcard/cadence_ui.xml; "$ADB" shell rm -f /sdcard/cadence_ui.xml ;;
  focus)       focused_pkg ;;
  push-audio)  # stream a file into Cadence's own private files/eval, nowhere else
    name="$(basename "$1")"
    [[ "$name" =~ ^[A-Za-z0-9._-]+$ ]] || { log "REFUSED push $1"; exit 3; }
    log "push $1"
    "$ADB" shell run-as "$PKG" mkdir -p files/eval
    "$ADB" exec-in run-as "$PKG" sh -c "cat > files/eval/$name" <"$1"
    "$ADB" shell run-as "$PKG" ls -l "files/eval/$name" ;;
  reset-external) log "reset-external"; "$ADB" shell rm -rf "/sdcard/Android/data/$PKG" ;;
  ls-external) "$ADB" shell ls -lan "/sdcard/Android/data/$PKG" "/sdcard/Android/data/$PKG/files" 2>&1 || true ;;
  clean-audio) log "clean $REMOTE_DIR"; "$ADB" shell run-as "$PKG" rm -rf "$REMOTE_DIR" ;;
  eval-start)  # args: FILE DELEGATE NOOP MAXCHUNKS RUN; opens only Cadence's own deep link
    for a in "$@"; do [[ "$a" =~ ^[A-Za-z0-9._-]+$ ]] || { log "REFUSED eval-start arg '$a'"; echo "refused: bad arg" >&2; exit 3; }; done
    uri="cadence://eval?file=$1&delegate=$2&noop=$3&maxChunks=$4&run=$5"
    log "eval-start $uri"
    "$ADB" shell am start -W -a android.intent.action.VIEW -d "'$uri'" "$PKG" ;;
  logcat-clear) log "logcat-clear"; "$ADB" logcat -c ;;
  logcat)      log "logcat dump"; "$ADB" logcat -d -v epoch ReactNativeJS:I '*:S' ;;
  pid)         "$ADB" shell pidof "$PKG" || true ;;
  device-info) # read-only global properties used in the paper's method section
    log "device-info"
    for p in ro.product.manufacturer ro.product.model ro.soc.manufacturer ro.soc.model ro.board.platform ro.build.version.release ro.build.version.sdk; do
      printf '%s=%s\n' "$p" "$("$ADB" shell getprop "$p" | tr -d '\r')"
    done
    printf 'MemTotal_kB=%s\n' "$("$ADB" shell cat /proc/meminfo | tr -d '\r' | awk '/MemTotal/{print $2}')"
    printf 'cpu_cores=%s\n' "$("$ADB" shell cat /proc/cpuinfo | tr -d '\r' | grep -c '^processor')"
    printf 'airplane_mode_on=%s\n' "$("$ADB" shell settings get global airplane_mode_on | tr -d '\r')"
    printf 'cadence_version=%s\n' "$("$ADB" shell dumpsys package "$PKG" | tr -d '\r' | awk -F= '/versionName/{print $2; exit}')" ;;
  logcat-app)  # Cadence's own process only, plus the crash buffer lines naming it
    log "logcat-app"; p="$("$ADB" shell pidof "$PKG" | tr -d '\r' || true)"
    if [[ -n "$p" ]]; then "$ADB" logcat -d -v epoch --pid="$p"; fi
    "$ADB" logcat -d -b crash -v epoch | grep -F "$PKG" || true ;;
  meminfo)     "$ADB" shell dumpsys meminfo "$PKG" ;;
  vmhwm)       "$ADB" shell "cat /proc/\$(pidof $PKG)/status" | grep -E 'VmHWM|VmRSS' ;;
  thermal)     "$ADB" shell dumpsys thermalservice | grep -iE 'Current|status' | head -20 ;;
  battery)     "$ADB" shell dumpsys battery | grep -E '^[[:space:]]*(level|temperature):' ;;
  pull-db)     log "pull-db"; out="$1"; mkdir -p "$out"
               for f in cadence.db cadence.db-wal cadence.db-shm; do
                 "$ADB" exec-out run-as "$PKG" cat "files/SQLite/$f" >"$out/$f" 2>/dev/null || true
               done ;;
  *) echo "usage: $0 {install APK|launch|eval-start FILE DELEGATE NOOP MAXCHUNKS RUN|stop|tap X Y|back|ui-dump|focus|pid|device-info|push-audio FILE|clean-audio|reset-external|ls-external|logcat-clear|logcat|logcat-app|meminfo|vmhwm|thermal|battery|pull-db DIR}" >&2; exit 2 ;;
esac
