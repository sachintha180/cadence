# 05 Fidelity and parity

Windows: 30 (Theory 15, Practical 15). Chunks >= 8000 ms: 2204. Bootstrap: 1000 window-level resamples, seed 20261009.

## E1 INT8 fidelity

Rule: "preserved" if median cosine >= 0.99 and median abs relative drift < 0.05, else "measured cost".
- Median of per-chunk median row cosine (INT8 vs float, 499 rows): 0.9243 [0.9165, 0.9302]
- 5th percentile of per-chunk median row cosine: 0.6010 [0.5148, 0.6905]
- Median relative Frobenius error: 0.4972 [0.4876, 0.5035]
- embedding_std drift INT8 499 vs float 499, absolute: median -0.0121 (IQR -0.0224 to -0.0059)
- embedding_std drift, relative: median -0.0806 (IQR -0.1627 to -0.0403)
- Median abs relative drift: 0.0909 [0.0819, 0.1038]
- Zero-row artefact (INT8 500-row vs 499-row embedding_std), relative: median 0.0002 (IQR -0.0001 to 0.0008); median abs 0.0002 [0.0002, 0.0003]
Verdict: measured cost

## E9 app vs Python parity

Rule: "parity" if max abs speech ratio diff < 0.01, equal pause count on >= 95% of chunks, and median abs embedding_std diff < 0.005; else "divergent".
Run parity_cpu1: matched 61 chunks. Max abs speech ratio diff 0.00000 (median 0.00000). Equal pause count on 1.000 of chunks. Median abs embedding_std diff 0.00038 (max 0.00185). Verdict: parity

## E8 device cost

Rules: stage statistics exclude the first 2 chunks. Real-time factor = total ms / audio duration of processed chunks. Delegate verdict: "wins" if median inferenceMs is at least 1.5x faster than the cpu runs (median of cpu run medians) and outputs agree (median abs embeddingStd diff vs cpu < 0.005, the E9 bound; cosine is not logged on device), else "no gain"; "failed" if eval_delegate_failed was logged or the model never loaded before the run timeout (delegate then taken from the guard audit log). No-op runs (label contains noop) get no verdict.
- cpu_run2 (delegate cpu): inferenceMs median 15424; RTF 1.56; VmHWM 730504.0 kB; max PSS 649234 kB. 
- cpu_run3 (delegate cpu): inferenceMs median 15510; RTF 1.57; VmHWM 685868.0 kB; max PSS 604529 kB. 
- gpu20 (delegate android-gpu): no steady-state chunks; RTF nan; VmHWM 423328.0 kB; max PSS 338931 kB. failed: model did not load before the run timeout
- nnapi20 (delegate nnapi): inferenceMs median 15441; RTF 1.59; VmHWM 758616.0 kB; max PSS 677563 kB. no gain (speedup 1.00x, outputs agree)
- noop20 (delegate cpu): inferenceMs median 1; RTF 0.03; VmHWM 559780.0 kB; max PSS 374081 kB. 
- parity_cpu1 (delegate cpu): inferenceMs median 15439; RTF 1.56; VmHWM 772624.0 kB; max PSS 687371 kB. 
- smoke1 (delegate cpu): inferenceMs median 15517; RTF 1.68; VmHWM 713916.0 kB; max PSS 632214 kB. 
