#!/usr/bin/env bash
# Runs one on-device evaluation through the guarded gateway and saves logcat,
# memory samples, and peak RSS. Usage:
#   run_device_eval.sh RUN_LABEL WAV_NAME DELEGATE NOOP MAX_CHUNKS [TIMEOUT_S]
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
G="$HERE/cadence_adb.sh"
OUT="$HERE/../../results/device"
mkdir -p "$OUT"

run="$1"; wav="$2"; delegate="$3"; noop="$4"; max="$5"; timeout_s="${6:-3600}"
log="$OUT/$run.logcat.txt"
mem="$OUT/$run.meminfo.csv"

"$G" stop
"$G" logcat-clear
"$G" battery >"$OUT/$run.battery_before.txt"
"$G" thermal >"$OUT/$run.thermal_before.txt" || true
start_epoch=$(date +%s)
"$G" eval-start "$wav" "$delegate" "$noop" "$max" "$run" >/dev/null

echo "t_s,total_pss_kb" >"$mem"
peak=""
while :; do
  now=$(( $(date +%s) - start_epoch ))
  pss=$("$G" meminfo 2>/dev/null | tr -d '\r' | awk '/TOTAL PSS:/{print $3; exit} /^ *TOTAL /{print $2; exit}') || true
  [[ -n "$pss" ]] && echo "$now,$pss" >>"$mem"
  hw=$("$G" vmhwm 2>/dev/null | tr -d '\r' | awk '/VmHWM/{print $2}') || true
  [[ -n "$hw" ]] && peak="$hw"
  if ("$G" logcat 2>/dev/null || true) | grep -q "\"event\":\"eval_run_done\""; then break; fi
  if (( now > timeout_s )); then echo "timeout" >"$OUT/$run.timeout"; break; fi
  sleep 2
done

"$G" logcat >"$log"
echo "${peak:-unknown}" >"$OUT/$run.vmhwm_kb.txt"
"$G" battery >"$OUT/$run.battery_after.txt"
"$G" thermal >"$OUT/$run.thermal_after.txt" || true
grep -o '\[CadenceEval\] .*' "$log" | sed 's/^\[CadenceEval\] //' >"$OUT/$run.events.jsonl" || true
echo "$run done: $(wc -l <"$OUT/$run.events.jsonl") events, peak VmHWM ${peak:-unknown} kB"
