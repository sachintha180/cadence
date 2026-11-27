# Feasibility and Validity of Offline Wav2Vec 2.0 Acoustic Indicators for Teacher Reflection on a Budget Android Phone

Sachintha Senanayake and Dr. Ama Kulathilake
School of Computing and Engineering, University of West London, Colombo, Sri Lanka
sachinthasenanayake180@gmail.com, amakulathilaka@gmail.com

## Abstract

Cloud speech services send classroom audio, with its student voices, to a third party. Cadence, an Android application, runs a 94 million parameter wav2vec 2.0 encoder fully offline on a Samsung Galaxy A06, a budget phone, and stores four acoustic indicators per 10 s chunk. Decision rules were fixed before the full-corpus analysis of 30 windows from 89 lesson recordings. The amplitude gate agreed with the Silero voice activity detector at a frame kappa of 0.956, but most reference non-speech was near digital silence, and kappa fell to 0.583 on the other frames. An embedding-dispersion indicator tracked speech activity and loudness and had a partial correlation of about minus 0.10 with pitch variability. Inference took 15.4 s per 10 s chunk on the CPU with 0.77 GB peak memory, and neither the graphics processor nor the neural network interface gave a speed-up. Offline post-hoc operation is feasible; real-time operation and the prosody indicator are not supported.

**Keywords:** on-device inference, wav2vec 2.0, voice activity detection, model quantisation, classroom audio, teacher reflection

## I. Introduction

Reviewing a recording of one's own lesson is an established route to reflection and change in teaching practice [1], but it takes as long as the lesson. Speech analytics could shorten it, but sending classroom audio, which holds the voices of students who are often minors, to a cloud server raises consent and data-protection problems a teacher cannot resolve alone. On-device processing keeps the voice data on the phone [2], but must fit a budget phone's few gigabytes of memory and mobile-class central processing unit (CPU). Cheap indicators that fit such a device, such as amplitude gates, are rarely validated against a reference. Prior classroom audio systems report agreement with human annotation for a sound-level classifier [3] or recover instructional structure from live audio [4]. A self-supervised speech encoder [5] with simple indicators on a low-cost phone has not been checked for cost or validity. This paper studies Cadence, an Android application that stores four scalar indicators per 10 s lesson chunk. Its contributions are:

1. A fully offline pipeline running a 94 million parameter wav2vec 2.0 encoder with 8-bit integer (INT8) weights on a Samsung Galaxy A06 CPU, with embedding memory bounded to one chunk.
2. A measured account of its stage times, peak memory, INT8 quantisation effect and accelerator delegates, the TensorFlow Lite components that hand execution to the graphics processing unit (GPU) or Android's Neural Networks API (NNAPI).
3. A validity check of three indicators on 30 windows from 89 lesson recordings against a reference voice activity detector (VAD) [6] and Praat fundamental frequency (F0) variability [7].

## II. Related Work

wav2vec 2.0 is pre-trained self-supervised on unlabelled audio, then fine-tuned on labelled speech [5]. Pre-trained features capture pitch statistics, and in the 24-layer large model, layer 17 predicted children's oral reading fluency better than the final layer [8]. Dynamic-range quantisation stores weights as 8-bit integers, quantises activations at inference and needs no calibration data [9]. Decibel Analysis for Research in Teaching sorts class time into single, multiple and no voice from sound level alone, with about 90% agreement with human annotation [3], and audio-only analysis can recover instructional structure [4]. The closest prior system, Speecoach, gives pitch variation and speech rate feedback to educators [10]. Silero VAD is a pre-trained neural detector that outputs a speech probability per short frame [6].

## III. System

Fig. 1 shows the React Native application's pipeline. Session aggregates use only retained chunks, with a true duration of at least 8 s, or all chunks if none qualifies.

**Fig. 1.** Cadence pipeline. Audio at 16 kHz mono, split into 10 s chunks with a zero-padded tail, passes one chunk at a time through the INT8 encoder; four indicators per chunk are written to SQLite as one scalar row, and the $500 \times 768$ embedding is discarded before the next chunk. [research/figures/fig1_pipeline.png]

**Encoder.** The encoder is the facebook/wav2vec2-base-960h checkpoint [5], fine-tuned with connectionist temporal classification (CTC) on 960 h of LibriSpeech; without the CTC head it has 94,371,712 parameters, none trained here. Dynamic-range quantisation [9] converted it to TensorFlow Lite with INT8 weights and 32-bit float (float32) input and output, from 360.5 MiB to 91.87 MiB. A chunk of 160,000 float32 samples yields 499 frames at a 20 ms step plus a zero padding row, a $500 \times 768$ output. The shipped build configures no delegate, so the model runs on the CPU.

**Indicators.** The real pulse-code modulation (PCM) samples $x[n]$ of a chunk are split into $F$ frames of $N = 512$ samples (32 ms); frame $f$ has $N_f$ samples, fewer in the last frame. The frame energy is

(1) $$r_f = \sqrt{\frac{1}{N_f} \sum_{n \in f} x[n]^2}$$

With $P_{10}$ the nearest-rank 10th percentile of $\{r_f\}$ (index $\lfloor 0.1F \rfloor$ of the sorted values), the silence threshold is

(2) $$\tau = \mathrm{max}\left(0.001,\ 2.5\,P_{10}\right)$$

A frame is speech when $r_f \geq \tau$, and a pause is a run of at least 8 silent frames (256 ms) within one chunk, edges included. The speech activity ratio is the fraction of speech frames, averaged over retained chunks weighted by true duration. Energy consistency $E$ is the population standard deviation of the chunk mean of $r_f$, in float amplitude units, so it depends on microphone gain and distance. With $e[t, d]$ the embedding at time step $t$ and dimension $d$, and $\mathrm{sd}_t$ the population standard deviation over the 500 steps, the acoustic variability is

(3) $$V_c = \frac{1}{768} \sum_{d=1}^{768} \mathrm{sd}_t\left(e[t, d]\right)$$

$V_c$ is an embedding-dispersion measure over all 500 rows, including the padding row and padded tail audio, and is not restricted to speech frames; its session value is the mean over retained chunks.

**Memory and privacy.** One 1.536 MB embedding is held at a time, so embedding memory is bounded, but the decoded audio is held for the whole run. The application makes no network call, sets allowBackup to false, blocks the external storage and SYSTEM_ALERT_WINDOW permissions in every build and INTERNET in release builds, and stores audio and the SQLite database unencrypted in private storage.

## IV. Method

**Corpus.** The corpus holds 89 recordings of the first author's A-level Computer Science lessons, labelled Theory or Practical. A script drew 30 windows of 10 to 15 min, 15 per type, a number that fit the compute and labelling budget. Ten are the lessons from the first author's undergraduate project, and 20 are seeded random windows from recordings of at least 16 min. They total 6.14 h, with 2,225 chunks, 2,204 retained. Students are audible, and some may be under 18; they permitted research use if published data are anonymised. No ethics committee approved this secondary analysis, and only aggregate statistics are reported.

**Reference measures.** Silero VAD [6] version 6.2.3 scores each 512-sample frame of the gate's grid; frames at or above its default threshold of 0.5 are reference speech, and reference pauses use the gate's rule. The first author hand-labelled all speech, leaving silences of 0.25 s or more unlabelled, in three 2 min segments fixed before any result was seen, blind to detector outputs. F0 comes from Praat autocorrelation [7] (6.1.38 via Parselmouth [11]; 10 ms step, 75 to 500 Hz). Chunk pitch variability is the population standard deviation of $12 \log_2(F_0 / 100\,\mathrm{Hz})$ over voiced frames, in semitones, undefined below 20 voiced frames. The INT8 reference is the same checkpoint in float32 PyTorch, so fidelity includes conversion as well as quantisation error.

**Analyses and pre-set rules.** Table 1 lists the experiments, metrics and decision rules, which were fixed before the full corpus was analysed. Two were amended: E5, after an early partial run showed the floor binding, checks pause counts only where it does not bind; E8 uses a $V_c$ bound because the device logs no cosine. E2 measures frame agreement with Cohen's kappa $\kappa$ [12], the share of frames on which two labellers agree, corrected for the agreement expected by chance: $\kappa = 1$ is perfect agreement and $\kappa = 0$ is chance level. Its labels are adapted from [13], whose bands are 0.41 to 0.60 moderate, 0.61 to 0.80 substantial and 0.81 to 1.00 almost perfect. Pauses are paired one-to-one by highest intersection over union (IoU), the overlap of two pauses divided by their combined span, and a pair with IoU $\geq 0.5$ is a match.

**Table 1. Experiments, metrics and decision rules.**

| ID | Question | Metric | Rule |
| --- | --- | --- | --- |
| E1 | INT8 fidelity | Median per-chunk row cosine vs float32; median absolute relative drift of $V_c$ | Preserved: cosine $\geq 0.99$ and drift below 5%; else measured cost |
| E2 | Gate vs Silero VAD | Frame $\kappa$ [12]; pause event F1 at IoU $\geq 0.5$ | $\kappa \geq 0.6$ substantial, 0.4 to 0.6 moderate, else weak (adapted from [13]); pause F1 $\geq 0.7$ acceptable |
| E3 | Silero vs hand labels | Pooled frame $\kappa$ | $\kappa \geq 0.7$: Silero usable; else E2 against hand labels only |
| E4 | $V_c$ vs pitch variability | Partial Spearman $\rho$ with F0 semitone std, given Silero speech ratio and mean RMS | Tracks pitch: $\rho \geq 0.3$ and 95% confidence interval (CI) excludes 0; else negative finding |
| E5 | Gain invariance | PCM scaled by 0.5 and 2 without clipping | Invariant: speech ratio change $< 0.01$ and identical pause counts where the 0.001 floor does not bind |
| E6 | Threshold sensitivity | Frame and pause F1 vs Silero over a 75-cell grid of threshold multiplier, percentile and minimum pause frames | Adequate: within 0.05 F1 of the best cell on both metrics |
| E7 | Theory vs Practical | Window means of four measures (Section V.C); Mann-Whitney U, Cliff's $\delta$ [14], Holm over four tests [15] | Difference: corrected $p < 0.05$ and $\lvert\delta\rvert \geq 0.33$ |
| E8 | Device cost | Median stage time per chunk; peak memory; delegate speed-up | Delegate wins: $\geq 1.5\times$ faster than CPU and median $\lvert\Delta V_c\rvert < 0.005$ |
| E9 | App vs Python parity | Per-chunk speech ratio, pause count and $V_c$ on one WAV | Parity: speech ratio difference $< 0.01$, equal pause count on $\geq 95$% of chunks, median $\lvert\Delta V_c\rvert < 0.005$ |

The 95% CIs in brackets come from a cluster bootstrap: the 30 windows are resampled with replacement 1,000 times, so the chunks of one window, which share a speaker, room and microphone, stay together.

**Device protocol.** A Samsung Galaxy A06 (SM-A065F; MediaTek MT6769V, 8 CPU cores, 3,720,464 kB of memory, a 4 GB-class phone) ran Android 16 in airplane mode. Three CPU runs processed one 10 min window (609.6 s, 61 chunks); stage times are medians and interquartile ranges (IQR) without the first two warm-up chunks. Peak memory is the peak resident set size (VmHWM), the most physical memory the process held at once. The real-time factor (RTF) is run time divided by audio duration. Three 20-chunk trials used the NNAPI delegate, the GPU delegate and a no-op model with an all-zero embedding in place of the encoder. E9 compares the first CPU run's per-chunk scalars with a Python re-implementation of the application's indicator code (the Python port).

## V. Results



### A. INT8 Fidelity (E1)

INT8 missed both fidelity rules. The median per-chunk row cosine was 0.924 [0.917, 0.930], below 0.99, and its 5th percentile of 0.601 [0.515, 0.691] shows that some chunks diverge strongly. The median absolute relative drift of $V_c$ was 9.1% [8.2, 10.4], above 5% (median relative drift -8.1%, IQR -16.3 to -4.0). The conversion therefore has a measurable cost. Conversion and quantisation error are not separated, and the zero padding row changes $V_c$ by a negligible median of 0.02%.

### B. Speech Activity and Pauses (E2, E3, E5, E6)

The gate agreed with Silero VAD at $\kappa = 0.956$ over 689,535 pooled frames, above the 0.6 rule, with 7,685 gate and 7,801 Silero pauses and a pause F1 of 0.959 (Table 2).

**Table 2. Gate versus Silero VAD (E2).**

| Analysis | Kappa | Accuracy | Pause F1 |
| --- | --- | --- | --- |
| E2, all retained frames | 0.956 [0.953, 0.960] | 0.979 [0.978, 0.980] | 0.959 [0.953, 0.964] |
| Post-hoc, frames with RMS $\geq 0.0004$ | 0.583 [0.567, 0.600] | 0.967 [0.964, 0.969] | n/a |

A post-hoc analysis, not pre-registered, found a cause the plan did not anticipate: 37.5% [34.3, 41.1] of retained frames, and 92.0% [90.9, 93.0] of Silero non-speech frames, had an RMS below 0.0004, near digital silence. The lessons were recorded in Zoom with its default noise suppression [16], which in this corpus gates the audio to near digital silence at the source, so most reference non-speech is silence that any amplitude threshold detects. On frames at or above 0.0004, only 5.2% were Silero non-speech, and $\kappa$ fell to 0.583, moderate in the Table 1 bands; the headline $\kappa$ mostly measures agreement on gated silence.

In E3, Silero VAD agreed with the hand labels at a pooled $\kappa = 0.899$ over 11,268 frames, above the 0.7 rule, so it is a usable reference. Per segment $\kappa$ was 0.918, 0.906 and 0.786, lowest where speech filled 16% of frames, and the gate scored 0.896 against the hand labels. The segments also contain gated silence, so E3 does not remove the gating caveat.

In E5, the 0.001 floor in (2) set the threshold on 96.2% of chunks (2,120 of 2,204) at the original gain. On this corpus the adaptive threshold therefore acts as a fixed 0.001 gate. At gain 0.5 the floor bound on 2,147 chunks, the speech ratio changed by up to 0.058 and 86.5% of pause counts stayed equal. At gain 2.0 the figures were 2,027, 0.045 and 86.2%. Both changes exceed the 0.01 rule, so the gate is not gain-invariant. Where the floor was free at both gains (57 and 84 chunks), all pause counts were equal. On three windows (205 chunks), $V_c$ also changed by a median of 2.2% at gain 0.5 and 1.5% at gain 2.0.

In E6, the default was within 0.05 of the best of 75 cells (frame and pause F1 0.982 and 0.959; best 0.983 and 0.959); the grid is flat because the floor sets most thresholds.

### C. Embedding Dispersion and Prosody (E4, E7)

On the 2,076 chunks with defined F0, $V_c$ correlated weakly and negatively with F0 variability and strongly with speech activity and loudness (Table 3; also 0.879 with voiced fraction and 0.874 with gate speech ratio). Its partial correlation of $\rho = -0.101$ is below the 0.3 rule, so $V_c$ does not track pitch variability beyond speech activity and loudness (Fig. 2).

**Fig. 2.** $V_c$ against F0 semitone standard deviation per chunk, coloured by Silero speech ratio. [research/figures/fig2b_embedding_vs_f0.png]

**Table 3. $V_c$ correlations (E4).**

| E4: Spearman $\rho$ of $V_c$ with | $\rho$ | 95% CI |
| --- | --- | --- |
| F0 semitone std | -0.089 | [-0.152, -0.032] |
| Silero speech ratio | 0.879 | [0.846, 0.907] |
| Mean RMS | 0.812 | [0.769, 0.852] |
| F0 std, partial given speech ratio and RMS | -0.101 | [-0.147, -0.056] |

In E7, no Theory versus Practical window mean of $V_c$, F0 std, Silero speech ratio or pauses per minute met the rule (largest absolute Cliff's $\delta$ 0.280, smallest Holm $p$ 0.794), so the lesson types did not differ. The difference the first author's undergraduate project reported on fewer lessons is not supported here.

### D. Device Cost and Parity (E8, E9)

The CPU runs gave median inference times of 15.4 to 15.5 s per 10 s chunk (IQRs within 15,363 to 15,524 ms) and took 951 to 956 s for 609.6 s of audio (Table 4); every other per-chunk stage costs under 0.1 s (Fig. 3).

**Table 4. Device cost on the Galaxy A06 (E8).**

| Run | Inference (ms) | RTF | Memory (GB) | Outcome |
| --- | --- | --- | --- | --- |
| CPU, 3 runs | 15,424 to 15,510 | 1.56 to 1.57 | 0.69 to 0.77 | |
| NNAPI | 15,441 | 1.59 | 0.76 | no gain ($1.00\times$) |
| GPU | none | none | 0.42 | failed to load |
| No-op | 0.56 | 0.03 | 0.56 | n/a |

NNAPI gave exactly $1.00\times$ with outputs within the E9 bound, which suggests that it fell back to the CPU; the GPU delegate did not initialise within the 1,200 s run timeout. The no-op model puts everything except the encoder at about 3% of real time, so the encoder is the whole bottleneck.

**Fig. 3.** Median time per chunk by stage, three CPU runs, log scale: inference 15,439 ms, acoustic variability 93 ms, database write 17 ms, PCM indicators 14 ms. [research/figures/fig3_stage_costs.png]

E9 matched the Python port on all 61 chunks of the first CPU run. The speech ratio difference was 0.000 at its maximum and median, pause counts were equal on 100% of chunks, and the median $\lvert\Delta V_c\rvert$ was 0.0004 (maximum 0.0019). The offline results therefore describe the application's indicators.

## VI. Discussion and Limitations

### A. What Holds and What Fails

Offline operation on a budget phone is feasible, and the validity results transfer to the shipped indicators because the application and the Python port agree. Real-time analysis fails, but a 60 min lesson needs about 94 min, which post-hoc reflection tolerates. $V_c$ is not a prosody measure: it tracks how much speech is present and how loud it is, and should not be presented to teachers as prosody or expressiveness.

### B. Causes

The final layer comes from a model fine-tuned for CTC speech recognition, an objective that rewards phonetic content and may discard prosodic detail. This is consistent with layer 17 of the large model predicting fluency better than its final layer [8], but it was not tested here. Its temporal dispersion mostly measures the alternation of speech and non-speech frames, as the speech ratio correlation shows. The VAD result depends on the noise-gated Zoom audio (Section V.B), which would also explain why the floor binds: 2.5 times a near-zero 10th percentile is below 0.001.


### C. Limitations

- One teacher, one course and one Zoom setup, whose noise gating inflates frame agreement and makes the adaptive floor bind; the results do not generalise beyond that setting.
- Students are audible, and some may be under 18. Publication is aggregate-only on the basis of participant permission; no ethics committee approved this secondary analysis.
- Energy consistency and the interpreter bands shown to the teacher are not validated, no usability study was run, and the real-time target set for the application is missed.
- Only a 10 min recording was run on the device.
- E3 uses one annotator on three 2 min segments, with no inter-rater measure or CI.

## VII. Conclusion

A 94 million parameter wav2vec 2.0 encoder can run fully offline on a budget Android phone, at 1.56 times real time on the CPU; no delegate gave a speed-up, so post-hoc analysis is the supported mode. Much of the gate's agreement with the reference detector comes from gated silence, the gate shifts with microphone gain, and the embedding-dispersion indicator tracks speech activity and loudness rather than prosody. Next steps are a smaller or distilled encoder, intermediate layers as a prosody source, and a multi-teacher corpus without noise gating. A teacher-facing evaluation is needed before any claim about reflection.

## Acknowledgment

Generative AI (Anthropic's Claude) assisted with the application code, the analysis scripts and drafting the text, which the authors revised and verified. Every reported number comes from the analysis scripts in the project repository.

## References

[1] T. R. Tripp and P. J. Rich, "The influence of video analysis on the process of teacher change," *Teach. Teach. Educ.*, vol. 28, no. 5, pp. 728-739, Jul. 2012.

[2] S. Dutta, S. Chandupatla, and J. Hansen, "Adapting Whisper for lightweight and efficient automatic speech recognition of children for on-device edge applications," arXiv:2507.14451, Jul. 2025.

[3] M. T. Owens et al., "Classroom sound can be used to classify teaching practices in college science courses," *Proc. Natl. Acad. Sci. U.S.A.*, vol. 114, no. 12, pp. 3085-3090, Mar. 2017.

[4] P. J. Donnelly et al., "Automatic teacher modeling from live classroom audio," in *Proc. 24th Conf. User Modeling, Adaptation and Personalization (UMAP)*, Halifax, Canada, 2016, pp. 45-53.

[5] A. Baevski et al., "wav2vec 2.0: A framework for self-supervised learning of speech representations," in *Advances in Neural Information Processing Systems*, vol. 33, 2020.

[6] Silero Team, "Silero VAD: Pre-trained enterprise-grade voice activity detector (VAD), number detector and language classifier," GitHub repository, 2024. [Online]. Available: https://github.com/snakers4/silero-vad

[7] P. Boersma and D. Weenink, "Praat: Doing phonetics by computer," computer program, version 6.1.38. Accessed: Oct. 9, 2026. [Online]. Available: https://www.praat.org

[8] M. Vaidya, B. K. Sahoo, and P. Rao, "Deep learning for assessment of oral reading fluency," arXiv:2405.19426, May 2024.

[9] Google AI Edge, "Post-training quantization," LiteRT documentation. Accessed: Oct. 9, 2026. [Online]. Available: https://developers.google.com/edge/litert/models/post_training_quantization

[10] M. Okrasa et al., "Supporting self-development of speech delivery for education professionals," in *Proc. 21st Int. Conf. Mobile Ubiquitous Multimedia (MUM)*, 2022, pp. 251-253.

[11] Y. Jadoul, B. Thompson, and B. de Boer, "Introducing Parselmouth: A Python interface to Praat," *J. Phonetics*, vol. 71, pp. 1-15, Nov. 2018.

[12] J. Cohen, "A coefficient of agreement for nominal scales," *Educ. Psychol. Meas.*, vol. 20, no. 1, pp. 37-46, Apr. 1960.

[13] J. R. Landis and G. G. Koch, "The measurement of observer agreement for categorical data," *Biometrics*, vol. 33, no. 1, pp. 159-174, Mar. 1977.

[14] N. Cliff, "Dominance statistics: Ordinal analyses to answer ordinal questions," *Psychol. Bull.*, vol. 114, no. 3, pp. 494-509, Nov. 1993.

[15] S. Holm, "A simple sequentially rejective multiple test procedure," *Scand. J. Statist.*, vol. 6, no. 2, pp. 65-70, 1979.

[16] Zoom Video Communications, "Changing settings in the Zoom Workplace desktop and mobile app," Zoom Support. Accessed: Oct. 9, 2026. [Online]. Available: https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0060612

## Drafting notes (remove before submission)

### (a) Numbers used and their sources

Rounding: ratios, kappa, rho and CIs to three decimals; ms to the nearest integer; kB to GB divided by 1e6 and shown to two decimals; percentages to one decimal where the source is a fraction.

Sections I to IV:

| Number | Where used | Source |
| --- | --- | --- |
| 94 million / 94,371,712 parameters | Abstract, I, III, VII | research/results/environment.md (Model) |
| Samsung Galaxy A06, SM-A065F, MediaTek MT6769V, 8 CPU cores, MemTotal 3,720,464 kB, Android 16 | Abstract, I, IV | environment.md (Device); research/results/device/device_info.txt. "Helio G85" and "no NPU" are not in the committed sources and are no longer printed |
| "4 GB-class phone" | IV | description only, from MemTotal 3,720,464 kB |
| 16 kHz mono, 10 s, 160,000 samples, zero-padded tail | III, Fig. 1 | services/audioPreprocessing.ts; constants/recording.ts |
| 8 s minimum chunk for aggregates; fallback keeps all | III (opening paragraph) | src/ml/aggregation.ts |
| 30 windows, 89 recordings | Abstract, I, IV | research/README.md; research/corpus/manifest.csv |
| facebook/wav2vec2-base-960h, CTC fine-tuned, 960 h LibriSpeech, 12 layers, last hidden state, head dropped, no fine-tuning | III | notes/research/03-notebooks-and-evaluation.md section 1 |
| Dynamic-range quantisation, float32 I/O, no calibration | II, III | 03-notebooks-and-evaluation.md section 1; 08-bibliography.md litert2026 (ref [9]) |
| 360.5 MB float32 TFLite file | III | environment.md (notebook output line "TFLite saved ... (360.5 MB)") |
| 91.87 MiB INT8 file (96,328,160 bytes) | III | environment.md (Model) |
| 499 frames padded to 500, 20 ms step; CPU, no delegate | III | 03-notebooks-and-evaluation.md; src/ml/modelLoader.ts |
| 512-sample frames, floor(0.1 F), max(0.001, 2.5 x P10), r_f >= tau, 8 frames | III, eq. (1) and (2) | src/ml/indicatorExtractor.ts |
| Duration-weighted SAR; E as population std; session V as mean | III | src/ml/aggregation.ts |
| V_c over 500 x 768 including padding | III, eq. (3) | indicatorExtractor.ts (computeEmbeddingStd) |
| 1.536 MB per embedding | III | 500 x 768 x 4 bytes |
| allowBackup false; blocked permissions; INTERNET blocked in release | III | app.json; app.config.js |
| DART 90 percent | II | 08-bibliography.md owens2017 allowed claims |
| Consent terms; no ethics committee approval for this secondary analysis; students may be under 18 | IV, VI.C | research/ETHICS.md |
| Seed, 10 originals forced in, 20 random | IV | research/README.md; manifest.csv |
| 6.14 h; 2,225 chunks, 2,204 kept | IV, V | manifest.csv duration_s; summaries line 3 |
| Silero VAD 6.2.3; frame grid; prob >= 0.5; pause rule | IV | environment.md (Software); research/README.md |
| Three 2 min hand-label segments at 4:00 to 6:00 | IV | research/corpus/label_segments.csv; research/README.md |
| Praat 6.1.38; praat-parselmouth 0.4.7 | IV, refs [7] and [11] | environment.md (Software) |
| Table 1 rules; Landis and Koch bands 0.41-0.60, 0.61-0.80, 0.81-1.00 | IV, Table 1 | plan E1 to E9; 08-bibliography.md landis1977 (ref [13]) |
| Cluster bootstrap 30 windows, 1,000 resamples, fixed seed | IV | summaries line 3 |
| Airplane mode | IV | device_info.txt airplane_mode_on=1; research/ETHICS.md |
| VmHWM | IV | research/scripts/device/run_device_eval.sh; src/eval/evalLog.ts |
| 3 CPU runs on 609.6 s, 61 chunks; 20-chunk trials; warm-up 2; 1,200 s timeout | IV, V.D | device_cost.csv; 05_fidelity_parity_summary.md; run_protocol.sh |

Sections V to VII and Abstract (shares and relative changes print as percent: 0.375 as 37.5%, 0.0002 as 0.02%, 0.022 as 2.2%, and so on):

| Number | Where used | Source |
| --- | --- | --- |
| Cosine 0.924 [0.917, 0.930]; p5 0.601 [0.515, 0.691] | V.A | 05_fidelity_parity_summary.md E1; e1_fidelity.csv. Frobenius 0.497 is no longer printed |
| V_c drift -0.081 (IQR -0.163 to -0.040); abs 0.091 [0.082, 0.104] | V.A | 05 summary E1 |
| Zero-row artefact 0.0002 | V.A | 05 summary E1 |
| Pooled frames 689,535; kappa 0.956 [0.953, 0.960]; accuracy 0.979 [0.978, 0.980]; pause F1 0.959 [0.953, 0.964]; pauses 7,685 and 7,801 | Abstract (kappa only), V.B, Table 2 | 04_vad_agreement_summary.md E2 |
| Near-silence share 0.375 [0.343, 0.411]; non-speech near silence 0.920 [0.909, 0.930]; kappa 0.583 [0.567, 0.600]; accuracy 0.967 [0.964, 0.969]; prevalence 0.052 | Abstract, V.B, Table 2, VI.B | 08_posthoc_gating_summary.md |
| E5 floor binds: original gain 2,120 of 2,204 (96.2 percent); gain 0.5: 2,147; gain 2.0: 2,027 | V.B | 04 summary E5 (2120 / 2204 = 0.962) |
| E5 max abs speech ratio change 0.058 and 0.045; equal pause count 86.5 and 86.2 percent; non-binding n = 57 and 84, all equal | V.B | 04 summary E5 (0.05751, 0.04473, 0.8648, 0.8621) |
| V_c gain change n = 205: 0.022 max 0.803; 0.015 max 0.771 | V.B | 04 summary E5 |
| E6: 75 cells; default 0.982 and 0.959; best 0.983 and 0.959 | V.B | 04 summary E6; e6_sweep_grid.csv (75 rows) |
| F0 defined on 2,076 chunks; rho -0.089 [-0.152, -0.032]; voiced fraction 0.879; Silero 0.879 [0.846, 0.907]; gate 0.874; RMS 0.812 [0.769, 0.852] | V.C, Table 3 | 06_prosody_stats_summary.md E4 |
| Partial rho -0.101 [-0.147, -0.056]; "about minus 0.10" | Abstract, V.C, Table 3 | 06 summary E4 |
| E7: smallest Holm p 0.794; largest abs delta 0.280 | V.C | 06 summary E7; e7_theory_vs_practical.csv. The per-measure E7 rows are no longer printed |
| Inference medians 15,424 to 15,510 ms; "15.4 to 15.5 s"; "15.4 s" | Abstract, V.D, Table 4 | device_cost.csv inferenceMs_median; 05 summary E8 |
| IQRs within 15,363 to 15,524 ms; wall 951 to 956 s; RTF 1.56 to 1.57 | V.D, Table 4, VII | device_cost.csv inferenceMs_q1/q3, total_ms, real_time_factor |
| Stage medians: inference 15,439, V_c 93, DB write 17, PCM 14 ms (median of the 3 CPU-run medians) | Fig. 3 caption | device_cost.csv per-run medians (median of three: 15,439; 92.7 to 93.0; 17.05 to 17.19; 14.02 to 14.16) |
| VmHWM 0.69 to 0.77 GB | Abstract (0.77), Table 4 | device_cost.csv vmhwm_kb / 1e6 |
| NNAPI 15,441 ms; RTF 1.59; VmHWM 0.76 GB; 1.00x | V.D, Table 4 | device_cost.csv nnapi20; 05 summary E8 |
| GPU failed to load; VmHWM 0.42 GB; 1,200 s timeout | V.D, Table 4 | device_cost.csv gpu20; run_protocol.sh TIMEOUT_S |
| No-op inference 0.56 ms; RTF 0.03; VmHWM 0.56 GB | V.D, Table 4 | device_cost.csv noop20 (0.561, 0.0297, 559780) |
| E9: 61 chunks; 0.000; 100 percent; 0.0004 max 0.0019 | V.D | 05 summary E9; e9_parity.csv |
| "about 94 min" for 60 min | VI.A | 60 x 1.56 |
| E3: 11,268 frames; Silero kappa 0.899; gate 0.896; per segment 0.918, 0.906, 0.786; speech share 0.593, 0.621, 0.162 | V.B | 04 summary E3; e3_hand_labels.csv |
| Zoom default noise suppression | V.B, VI.B, VI.C | ref [16], fetched 2026-10-09; recording software stated by the author |

### (b) Open items

1. E3 filled on 2026-10-09 from 04_vad_agreement.py; IV, VI.B and VI.C updated.
2. Resolved: the build embeds fig2b and fig3 from the caption paths.
3. Ref [13] page range 159-174 is unverified in Crossref (08-bibliography.md); ref [5] has no page range, as instructed by the bibliography.
4. Ref [3] uses "et al." (73 authors); template decision for the student.
5. Resolved: Table 1 row E7 now reads "four measures (Section V.C)". The INT8 fidelity table was folded into V.A, so the later tables are now Tables 2 to 4. DOI suffixes were dropped from the references.
6. After three approved cut rounds, the Word render is 5 pages: the body ends on page 4, and the tail of the reference list fills about 0.3 of the page 5 left column. Round 3 moved Next Steps into VII and replaced the III and IV subsection headings with bold run-in labels.

### (c) Reference numbering (order of first appearance)

[1] tripp2012, [2] dutta2025, [3] owens2017, [4] donnelly2016, [5] baevski2020, [6] silero2024, [7] boersma_praat, [8] vaidya2024, [9] litert2026, [10] okrasa2022, [11] jadoul2018, [12] cohen1960, [13] landis1977, [14] cliff1993, [15] holm1979, [16] zoom_settings.

Removed in the 4-page cut: pasad2021, attia2025cpt, jacob2018, hunter2010, sohn1999.

### (d) Word counts

Counted on whitespace-separated tokens; headings, keywords, table captions, table separator rows and references excluded. Table cells (including header rows) are counted separately. Figure captions and equations count as prose.

| Section | Prose before | Prose after | Tables before | Tables after |
| --- | --- | --- | --- | --- |
| Abstract | 249 | 170 | 0 | 0 |
| I. Introduction | 389 | 249 | 0 | 0 |
| II. Related Work | 313 | 121 | 0 | 0 |
| III. System | 741 | 456 | 0 | 0 |
| IV. Method | 959 | 468 | 266 | 265 |
| V. Results | 848 | 737 | 256 | 106 |
| VI. Discussion and Limitations | 512 | 407 | 0 | 0 |
| VII. Conclusion | 81 | 71 | 0 | 0 |
| Total | 4092 | 2679 | 522 | 371 |
