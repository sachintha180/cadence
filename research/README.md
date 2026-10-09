# Research evidence pipeline

Purpose: build a 30-window audio corpus from the lesson recordings in `gs://a2-cs-2025` for the paper's evidence.

## Reproduce the corpus

Requirements: Python 3.11, `ffmpeg` and `ffprobe` on PATH, `gcloud` authenticated for project `portfolio-492410`.

1. `python research/scripts/01_build_manifest.py` selects 30 lessons (the 10 dissertation windows plus random fill to 15 Theory and 15 Practical, seed 20261009) and writes `research/corpus/manifest.csv`. It downloads candidate MP4s to `data/mp4/` to read their durations.
2. `python research/scripts/02_fetch_and_cut.py` cuts each window to `data/wav/<window_id>.wav` (16 kHz, mono, pcm_s16le), checks each file with `ffprobe`, and cuts three 120 s label segments to `data/labels_audio/`. It lists them in `research/corpus/label_segments.csv`.

`data/` is git-ignored.

## Anonymisation rule

The manifest column `source_object` holds full object names, which include lesson topics. The manifest stays in the repo only. The paper must never print `source_object` or any lesson topic. Refer to a lesson by `window_id`, index, date, and type.

## Original windows

The dissertation notebook printed window starts and durations in minutes with two decimals. The manifest holds those values multiplied by 60, so original offsets are accurate to about 0.3 s.

## Feature extraction (03_features.py)

`python research/scripts/03_features.py [--windows w01 ...] [--skip-float] [--pcm-only] [--gain G] [--threads N]` writes `research/results/chunks.csv` and `research/results/frames/<window_id>.npz`. Runs are resumable per window. A non-default gain or flag adds a suffix (`_gain0.5`, `_nofloat`, `_pcmonly`) to the output names.

- PCM indicators follow `src/ml/indicatorExtractor.ts` (`scripts/lib/pcm.py`).
- INT8 embeddings come from `assets/models/encoder_wav2vec2_int8.tflite`. Float embeddings come from `facebook/wav2vec2-base-960h` (`last_hidden_state`, 499 rows) with the same raw padded chunk and no normalisation. Fidelity compares the first 499 INT8 rows to the float rows.
- Silero VAD runs per 512-sample frame on each chunk's frame grid. The model state is reset once per window and carried across chunks. The last partial frame of a chunk (128 samples) is zero-padded to 512. Speech is probability >= 0.5.
- F0 uses Praat autocorrelation (time step 0.01 s, 75 to 500 Hz), computed once per window and sliced per chunk. Semitone std is the population std of 12*log2(F0/100) over voiced frames and is NaN below 20 voiced frames.
- `--gain` scales the PCM without clipping before every computation.

## Hand labels for E3 (about 1 hour, done by the author)

Three 2-minute clips are in `data/labels_audio/`: `w01_240-360.wav`,
`w04_240-360.wav`, `w07_240-360.wav`. They were chosen before any results
were seen. For each clip:

1. Open the WAV in Audacity. Select Tracks > Add New > Label Track.
2. Listen through. Select each stretch where anyone is speaking (teacher or
   student) and press Ctrl+B, then type `s`. Leave silence, typing, and
   background noise unlabelled. Gaps shorter than about a quarter second
   inside a sentence can stay inside one label.
3. File > Export > Export Labels. Save as `research/labels/<clip name>.txt`,
   for example `research/labels/w01_240-360.txt`. Times are relative to the
   clip start, which is what `04_vad_agreement.py` expects.
4. Rerun `python -I research/scripts/04_vad_agreement.py`. The E3 section of
   `results/04_vad_agreement_summary.md` then fills in.

## Device evaluation build (E8, E9)

The phone runs a release build of the app with two build-time flags:
`CADENCE_EVAL=1` (enables the `cadence://eval` deep link and `[CadenceEval]`
JSON stage logs) and `CADENCE_RELEASE=1` (removes the INTERNET permission).
Deviations from a store release, all disclosed in the paper:

- `debuggable true` on the release build type, so `adb run-as` can stream
  audio into the app's private storage. Java code runs without AOT
  optimisation; TFLite and Hermes are native and unaffected.
- `liboboe.so` (Oboe 1.9.3, from the `com.google.oboe:oboe` AAR) is copied
  into `android/app/src/main/jniLibs/arm64-v8a/`, because the release native
  build of react-native-audio-api did not package it.
- Built on Windows from a short-path copy of the repo (Windows path length
  limit in the native C++ build), with JDK 17, Android SDK 36, NDK
  27.1.12297006 and Node 20.19.5.

All phone actions go through `scripts/device/cadence_adb.sh`, which can only
act on `com.siby18.cadence` and logs every call to
`scripts/device/adb_audit.log`. The protocol is `scripts/device/run_protocol.sh`.

## Corpus size

At sampling time the bucket held 89 MP4 lesson recordings (asserted in
`scripts/01_build_manifest.py`). Some lessons span several recordings
("Part 1", "Part 2"), so 89 counts recordings, not distinct lessons.
