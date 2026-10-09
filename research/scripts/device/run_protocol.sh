#!/usr/bin/env bash
# E8/E9 device protocol: 3 full CPU runs (run 1 doubles as the parity run),
# then 20-chunk delegate and no-op trials. Order is fixed so thermal drift is
# visible in the battery and thermal snapshots.
set -uo pipefail
cd "$(dirname "$0")"
./run_device_eval.sh parity_cpu1 w01.wav cpu 0 999 2400
./run_device_eval.sh cpu_run2 w01.wav cpu 0 999 2400
./run_device_eval.sh cpu_run3 w01.wav cpu 0 999 2400
./run_device_eval.sh nnapi20 w01.wav nnapi 0 20 1200
./run_device_eval.sh gpu20 w01.wav android-gpu 0 20 1200
./run_device_eval.sh noop20 w01.wav cpu 1 20 600
./cadence_adb.sh pull-db ../../results/device/db
echo PROTOCOL_DONE
