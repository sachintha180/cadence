# 04 VAD agreement

Windows: 30 (Theory 15, Practical 15). Chunks >= 8000 ms: 2204. Bootstrap: 1000 window-level resamples, seed 20261009.

## E2 frame and pause agreement

Rules: kappa >= 0.6 "substantial", 0.4 to 0.6 "moderate", below 0.4 "weak". Pause F1 (IoU >= 0.5, greedy one-to-one) >= 0.7 "acceptable", else "not acceptable".
Frame level, gate vs Silero (prob >= 0.5), pooled frames 689535:
- Accuracy 0.979 [0.978, 0.980]
- F1 (speech positive) 0.982 [0.981, 0.984]
- Cohen's kappa 0.956 [0.953, 0.960]
Verdict (frame): substantial
Pause events (silent runs >= 8 frames per chunk): app 7685, Silero 7801.
- Pause F1 0.959 [0.953, 0.964]
- Pause-count ratio app/Silero 0.985 [0.976, 0.995]
Verdict (pause): acceptable
Boundary artefact: Silero pauses 7801 with chunk splitting vs 7274 over whole windows; difference 527.0 [431.0, 637.0]. Whole-window runs concatenate frames across chunks, so each chunk end keeps a half-length frame.

## E3 hand-label check

Rule: Silero kappa vs human >= 0.7 -> "usable as reference", else "not usable; report E2 against hand labels only".
Segments: 3 (pooled frames 11268). No CI (3 segments).
Measured: Silero vs human kappa 0.899. Gate vs human kappa 0.896.
Verdict: usable as reference

## E5 gain invariance (PCM)

Rule: "invariant" if speech ratio change < 0.01 (all chunks, max) and pause counts identical on all chunks where the 0.001 floor does not bind.
Gain 0.5 (chunks_gain0.5_pcmonly.csv): chunks 2204. Max abs speech ratio change 0.05751. Chunks with identical pause count 0.8648 (non-binding chunks 1.0000, n=57). Chunks where the 0.001 floor binds at either gain (excluded from the pause rule): 2147; at the original gain: 2120; at gain 0.5: 2147.
Gain 0.5 relative embedding_std change, w01-w03 (n=205): median 0.0217, max 0.8029.
Gain 2.0 (chunks_gain2_pcmonly.csv): chunks 2204. Max abs speech ratio change 0.04473. Chunks with identical pause count 0.8621 (non-binding chunks 1.0000, n=84). Chunks where the 0.001 floor binds at either gain (excluded from the pause rule): 2120; at the original gain: 2120; at gain 2.0: 2027.
Gain 2.0 relative embedding_std change, w01-w03 (n=205): median 0.0149, max 0.7707.
Verdict: not invariant

## E6 threshold sweep

Rule: defaults (2.5, 8, 10) "adequate" if within 0.05 F1 of the best cell on both metrics (best taken per metric); else report the best cell. Reference pauses use the same min pause frames as the cell.
Default cell: frame F1 0.982, pause F1 0.959.
Best frame F1: 0.983 at multiplier 3.0, min pause 8, percentile 5.
Best pause F1: 0.959 at multiplier 4.0, min pause 10, percentile 5.
Verdict: adequate
