# 06 Prosody statistics

Windows: 30 (Theory 15, Practical 15). Chunks >= 8000 ms: 2204. Bootstrap: 1000 window-level resamples, seed 20261009.

## E4 embedding_std vs pitch variability

Rule: "tracks pitch variability" if partial Spearman rho >= 0.3 and its CI excludes 0; else "negative finding: does not track pitch variability beyond speech activity and loudness".
Chunks: 2204; chunks with defined F0 semitone std: 2076. Spearman rho of embedding_std (INT8, 500 rows):
- f0_semitone_std: -0.089 [-0.152, -0.032]
- voiced_fraction: 0.879 [0.847, 0.905]
- silero_speech_ratio: 0.879 [0.846, 0.907]
- gate_speech_ratio: 0.874 [0.839, 0.903]
- mean_rms: 0.812 [0.769, 0.852]
- Partial Spearman with F0 semitone std, controlling for Silero speech ratio and mean RMS: -0.101 [-0.147, -0.056]
- Sensitivity, controlling for the app's gate speech ratio and mean RMS instead: -0.110 [-0.156, -0.062]
Sensitivity, voiced fraction >= 0.2 (n=1942): partial rho -0.113 [-0.160, -0.066]; rho with F0 semitone std -0.118 [-0.181, -0.061].
Verdict: negative finding: does not track pitch variability beyond speech activity and loudness

## E7 Theory vs Practical

Rule: "difference" only if Holm-corrected p < 0.05 (4 tests) and abs(Cliff's delta) >= 0.33, else "no supported difference". Delta is positive when Theory is higher.
- embedding_std: Theory mean 0.1130, Practical mean 0.1213, p 0.2628, Holm p 0.7940, delta -0.244. Verdict: no supported difference
- f0_semitone_std: Theory mean 3.4072, Practical mean 3.5218, p 0.4068, Holm p 0.8136, delta -0.182. Verdict: no supported difference
- silero_speech_ratio: Theory mean 0.5748, Practical mean 0.6140, p 0.5338, Holm p 0.8136, delta -0.138. Verdict: no supported difference
- pauses_per_minute: Theory mean 21.1385, Practical mean 20.6215, p 0.1985, Holm p 0.7940, delta 0.280. Verdict: no supported difference
