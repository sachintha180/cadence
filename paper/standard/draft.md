# Feasibility and Validity of Offline Wav2Vec 2.0 Acoustic Indicators for Teacher Reflection on a Budget Android Phone

Sachintha Senanayake and Dr. Ama Kulathilake
School of Computing and Engineering, University of West London, Colombo, Sri Lanka
sachinthasenanayake180@gmail.com, amakulathilaka@gmail.com

## Abstract

Teachers have few reflection tools that keep classroom audio private, because cloud speech services send student voices to a third party. This paper presents Cadence, an Android application that runs a 94 million parameter wav2vec 2.0 encoder fully offline on a Samsung Galaxy A06, a budget phone, and stores four scalar acoustic indicators per 10 s chunk. We report the device cost and a validity check of the speech activity, pause and embedding-dispersion indicators against external references on 30 windows from 89 lesson recordings, with decision rules fixed before the full-corpus analysis. Cadence's amplitude gate agreed with Silero VAD, a pre-trained neural voice activity detector, at a frame kappa of 0.956 and a pause event F1 of 0.959, but most frames Silero VAD marked as non-speech were near digital silence, and agreement on the remaining frames fell to a kappa of 0.583. Silero VAD agreed with hand labels at a kappa of 0.899. The embedding-dispersion indicator tracked speech activity and loudness and had a partial correlation of about minus 0.10 with pitch variability. INT8 quantisation gave a median embedding cosine similarity of 0.924. Encoder inference took 15.4 s per 10 s chunk on the CPU, with a peak memory use of 0.79 GB. Neither hardware accelerator path on the phone, the graphics processor or Android's on-device machine-learning interface, gave a speed-up. Offline post-hoc operation is feasible; real-time operation and the prosody indicator are not supported.

**Keywords:** on-device inference, wav2vec 2.0, voice activity detection, model quantisation, classroom audio, teacher reflection

## I. Introduction

Reviewing a recording of one's own lesson is an established route to reflection and change in teaching practice [1], but the review takes as long as the lesson. Automatic speech analytics could shorten it by pointing a teacher to simple delivery indicators: how much of the lesson contained speech, how often pauses occurred, how steady the vocal energy was, and how much the voice varied. Most speech analytics services run in the cloud. A classroom recording contains the voices of students, often minors, and sending it to a remote server raises consent and data-protection problems that a teacher cannot resolve alone. On-device processing keeps the voice data on the phone [2].

However, on-device processing limits the models that can be used: a budget Android phone has a few gigabytes of memory and a mobile-class central processing unit (CPU). The cheap indicators that fit such a device, such as amplitude gates for speech activity and pauses, are rarely validated against a reference. Prior classroom audio systems report agreement with human annotation for a sound-level classifier [3] or recover instructional structure from live audio [4]. A self-supervised speech encoder [5] plus simple indicators, running entirely on a low-cost phone, has not been checked for either cost or validity.

This paper reports a feasibility and validity study of Cadence, an Android application that records or imports a lesson, runs a frozen wav2vec 2.0 encoder on 10 s chunks, and stores four scalar indicators per chunk for post-hoc reflection. The contributions are:

1. A fully offline Android pipeline that runs a 94 million parameter wav2vec 2.0 encoder, quantised to 8-bit integer (INT8) weights, on the CPU of a Samsung Galaxy A06, with a stream-and-discard design that bounds embedding memory to one chunk.
2. A measured account of the cost of that pipeline: time per chunk by stage, peak memory, accelerator delegates (TensorFlow Lite components that hand model execution to the graphics processing unit (GPU) or to Android's on-device Neural Networks API (NNAPI)), and the effect of INT8 quantisation on the encoder output.
3. A validity check of the speech activity, pause and embedding-dispersion indicators on 30 windows from 89 lesson recordings, with decision rules fixed before the full-corpus analysis: speech activity and pauses against a reference voice activity detector (VAD) [6], and the embedding-dispersion indicator against fundamental frequency (F0) variability from Praat [7].

## II. Related Work

### A. Self-Supervised Speech Encoders

wav2vec 2.0 learns speech representations by self-supervised pre-training on unlabelled audio, then fine-tuning on labelled speech [5]. In the pre-trained model, the transformer layers behave like an autoencoder [8]. The layers differ in the acoustic, phonetic and word information they carry. That study did not examine prosody, pauses or energy. Pre-trained wav2vec 2.0 features also capture pitch statistics, such as the semitone standard deviation of pitch [9]. In the 24-layer large model, layer 17 predicted children's oral reading fluency better than the final layer [9]. Continued pre-training on classroom audio improves recognition in classrooms [10]. Cadence uses a frozen public checkpoint and takes the final layer; Section V tests whether its dispersion tracks prosody.

### B. On-Device and Quantised Speech Models

Integer quantisation of weights and activations supports efficient on-device integer inference [11]. Post-training dynamic-range quantisation stores weights as 8-bit integers at conversion, quantises activations at inference, keeps floating-point outputs and needs no calibration data [12]. Cadence applies dynamic-range quantisation to the wav2vec 2.0 base architecture on a phone CPU.

### C. Classroom Audio Analytics and Teacher Voice

Decibel Analysis for Research in Teaching (DART) classifies class time into single voice, multiple voice and no voice from sound level alone, with about 90% agreement with human annotation, and was applied to 1,486 recordings from 67 courses [3]. Audio-only analysis of live classroom recordings can also recover instructional structure [4]. Cadence does not separate speakers, so its speech activity ratio counts any speech. Teachers' voicing at work was measured at $30 \pm 11$% per hour, more than twice the non-occupational rate [13]. The closest prior system, Speecoach, gives pitch variation and speech rate feedback to educators [14].

### D. Voice Activity Detection

VAD is a long-standing front-end problem, and simple energy thresholds are the baseline that statistical-model detectors improve on [15]. Silero VAD is a pre-trained neural detector that outputs a speech probability for each short frame of audio [6]. Cadence uses an adaptive amplitude gate because it costs almost nothing on the device.

## III. System

Cadence is a React Native application. Fig. 1 shows the pipeline.

**Fig. 1.** Cadence pipeline. A recording is decoded to 16 kHz mono, split into 10 s chunks with a zero-padded tail, and passed one chunk at a time through the INT8 wav2vec 2.0 encoder. Four indicators are extracted from the pulse-code modulation (PCM) audio of the chunk and the $500 \times 768$ embedding, one scalar row is written to SQLite, and the embedding is discarded before the next chunk. [research/figures/fig1_pipeline.png]

### A. Pipeline

The recording is decoded, resampled to 16 kHz, averaged to mono and split into consecutive chunks of 160,000 samples (10 s); the final chunk is zero-padded and its true duration is tracked. After each inference the application extracts the four indicators from the PCM chunk and the embedding, writes one row of scalars to SQLite, and releases the embedding. Session aggregates use only retained chunks, those with a true duration of at least 8 s. This removes the near-empty tail chunk. If every chunk is shorter than 8 s, all are retained.

### B. Encoder

The encoder is the facebook/wav2vec2-base-960h checkpoint of wav2vec 2.0 [5]: the 12-layer base model fine-tuned with a connectionist temporal classification (CTC) objective on 960 h of LibriSpeech. The CTC head is dropped and the last hidden state is exported; the remaining model has 94,371,712 parameters. No weight was trained or fine-tuned in this project. The PyTorch model was converted to a TensorFlow Lite flat buffer with dynamic-range quantisation [12]: 8-bit integer weights, 32-bit floating point (float32) input and output, no calibration data. The float32 model is 360.5 MiB and the INT8 model is 91.87 MiB. The input is one chunk of 160,000 float32 samples in $[-1, 1]$ with no normalisation. The model produces 499 frames at a 20 ms step, and the export wrapper pads a zero row at position 500, so the output is $500 \times 768$. The shipped build configures no accelerator delegate, so the model runs on the CPU.

### C. Indicators

All indicators are computed per chunk. The PCM indicators use only the real samples of the chunk; the embedding indicator uses all 500 rows. Let $x[n]$ be the 16 kHz mono signal of one chunk, split into $F$ non-overlapping frames of $N = 512$ samples (32 ms). The last frame may be shorter and uses its true sample count $N_f$. The frame energy is

(1) $$r_f = \sqrt{\frac{1}{N_f} \sum_{n \in f} x[n]^2}$$

With $P_{10}$ the 10th percentile of the set of frame energies $\{r_f\}$ in the chunk by nearest rank (index $\lfloor 0.1F \rfloor$ of the sorted values), the per-chunk silence threshold is

(2) $$\tau = \mathrm{max}\left(0.001,\ 2.5\,P_{10}\right)$$

and a frame is speech when its energy reaches the threshold:

(3) $$s_f = \begin{cases} 1 & r_f \geq \tau \\ 0 & r_f < \tau \end{cases}$$

A pause is a run of at least 8 consecutive silent frames (256 ms); leading and trailing silence in a chunk count, and a pause cannot span a chunk boundary. The chunk speech activity ratio is

(4) $$\mathrm{SAR}_c = \frac{1}{F} \sum_{f} s_f$$

and the session value is weighted by the true durations $D_c$ of the retained chunks:

(5) $$\mathrm{SAR} = \frac{\sum_c D_c\,\mathrm{SAR}_c}{\sum_c D_c}$$

With $\mu_c$ the mean of $r_f$ over chunk $c$, the session energy consistency is the population standard deviation of $\mu_c$ over the $C$ retained chunks,

(6) $$E = \sqrt{\frac{1}{C} \sum_c \left(\mu_c - \bar{\mu}\right)^2}$$

in float amplitude units, so $E$ depends on microphone gain and distance. With $e[t, d]$ the embedding value at time step $t$ (1 to 500) and dimension $d$ (1 to 768), and $\mathrm{sd}_t$ the population standard deviation over the 500 time steps, the chunk acoustic variability is

(7) $$V_c = \frac{1}{768} \sum_{d=1}^{768} \mathrm{sd}_t\left(e[t, d]\right)$$

$V_c$ is an embedding-dispersion measure. It counts the zero padding row and any padded tail audio and is not restricted to speech frames. The session value is the mean of $V_c$ over the retained chunks.

### D. Memory and Privacy

One embedding is $500 \times 768$ float32 values (1.536 MB) and only one is held at a time, so embedding memory does not grow with recording length. The decoded audio is held for the whole run, so its memory grows with recording length. The application makes no network call and has no analytics or export component. The Android manifest sets allowBackup to false, and the external storage and SYSTEM_ALERT_WINDOW permissions are blocked in every build, and the INTERNET permission is blocked in release builds. Audio files and the SQLite database are stored unencrypted in private storage.

## IV. Method

### A. Corpus

The corpus is the first author's own A-level Computer Science lessons, labelled Theory or Practical. It holds 89 recordings, every recording available when sampling ran; some lessons span several recordings. A script drew 30 windows of 10 to 15 min, 15 per lesson type. Thirty windows, about 6 h of audio, fit the compute and labelling budget. Ten windows are the lessons used in the evaluation of the first author's undergraduate project, at their original offsets. The other 20 were drawn at random from the remaining recordings of at least 16 min with a fixed seed. Each window was cut with ffmpeg to 16 kHz mono 16-bit PCM. The 30 windows last 604 to 879 s each (mean 737 s), 6.14 h in total. They split into 2,225 chunks of 10 s, of which 2,204 have a true duration of at least 8 s and are retained.

Students are audible in the recordings, and some may be under 18. They gave the author permission to use the recordings for research and processing on the condition that any published data are anonymised. No formal ethics committee approval was obtained for this secondary analysis. This paper reports aggregate statistics only; no audio, transcript, lesson title, student identifier or file name is released.

### B. References

Speech activity. The reference is Silero VAD [6], version 6.2.3. It gives a speech probability for each 512-sample (32 ms) frame, the same frame grid as the gate. Its internal state is reset at the start of each window and carried across chunk boundaries, and the last partial frame of each chunk is zero-padded. A frame counts as reference speech when its probability is at least 0.5, the detector's default threshold. Reference pauses use the gate's rule: at least 8 consecutive non-speech frames (256 ms) within one chunk.

Hand labels. To check that Silero VAD is a fair reference on this audio, the first author labelled every stretch where anyone spoke, leaving silences of 0.25 s or more unlabelled, in three 2 min segments (minutes 4:00 to 6:00 of one Practical and two Theory windows) fixed before any result was seen. Labelling followed E2, without sight of the detector outputs.

Pitch variability. F0 is extracted with the Praat autocorrelation method [7] (Praat 6.1.38 through Parselmouth [16]) with a 10 ms step and a 75 to 500 Hz range, once per window and sliced per chunk. The pitch variability of a chunk is the population standard deviation of $12 \log_2(F_0 / 100\,\mathrm{Hz})$ over voiced frames, in semitones, undefined below 20 voiced frames.

Encoder output. The reference for the INT8 artefact is the same checkpoint run in PyTorch in float32 on the identical zero-padded chunk, taking the 499-row last hidden state; the INT8 model runs through the TensorFlow Lite interpreter. Fidelity compares the first 499 INT8 rows with the float rows, so the gap includes conversion error as well as quantisation error.

### C. Analyses and Pre-Set Rules

Table I lists the experiments, metrics and decision rules. Decision rules were fixed before the full corpus was analysed. Two were amended: E5, after an early partial run showed the floor binding, checks pause counts only where it does not bind; E8 uses a $V_c$ bound because the device logs no cosine. E2 measures frame agreement with Cohen's kappa $\kappa$ [17], the share of frames on which two labellers agree, corrected for the agreement expected by chance: $\kappa = 1$ is perfect agreement and $\kappa = 0$ is chance level. Its labels are adapted from [18], whose bands are 0.41 to 0.60 moderate, 0.61 to 0.80 substantial and 0.81 to 1.00 almost perfect.

**Table I. Experiments, metrics and decision rules.**

| ID | Question | Metric | Rule |
| --- | --- | --- | --- |
| E1 | INT8 fidelity | Median per-chunk row cosine vs float32; median absolute relative drift of $V_c$ | Preserved: cosine $\geq 0.99$ and drift below 5%; else measured cost |
| E2 | Gate vs Silero VAD | Frame $\kappa$ [17]; pause event F1 at IoU $\geq 0.5$ | $\kappa \geq 0.6$ substantial, 0.4 to 0.6 moderate, else weak (adapted from [18]); pause F1 $\geq 0.7$ acceptable |
| E3 | Silero vs hand labels | Pooled frame $\kappa$ | $\kappa \geq 0.7$: Silero usable; else E2 against hand labels only |
| E4 | $V_c$ vs pitch variability | Partial Spearman $\rho$ with F0 semitone std, given Silero speech ratio and mean RMS | Tracks pitch: $\rho \geq 0.3$ and 95% confidence interval (CI) excludes 0; else negative finding |
| E5 | Gain invariance | PCM scaled by 0.5 and 2 without clipping | Invariant: speech ratio change $< 0.01$ and identical pause counts where the 0.001 floor does not bind |
| E6 | Threshold sensitivity | Frame and pause F1 vs Silero over a 75-cell grid of threshold multiplier, percentile and minimum pause frames | Adequate: within 0.05 F1 of the best cell on both metrics |
| E7 | Theory vs Practical | Window means of the four Table IV measures; Mann-Whitney U, Cliff's $\delta$ [19], Holm over four tests [20] | Difference: corrected $p < 0.05$ and $\lvert\delta\rvert \geq 0.33$ |
| E8 | Device cost | Median stage time per chunk; peak memory; delegate speed-up | Delegate wins: $\geq 1.5\times$ faster than CPU and median $\lvert\Delta V_c\rvert < 0.005$ |
| E9 | App vs Python parity | Per-chunk speech ratio, pause count and $V_c$ on one WAV | Parity: speech ratio difference $< 0.01$, equal pause count on $\geq 95$% of chunks, median $\lvert\Delta V_c\rvert < 0.005$ |

Pause matching uses the intersection over union (IoU) of two pauses: the length of their overlap divided by the length of their combined span. Gate and reference pauses are paired one-to-one, highest IoU first, and a pair with IoU $\geq 0.5$ is a match. Frame metrics pool all frames of the retained chunks. The 95% CIs come from a cluster bootstrap: the 30 windows are resampled with replacement 1,000 times and each statistic is recomputed, so the chunks of one window, which share a speaker, room and microphone, stay together.

### D. Device Protocol

The device is a Samsung Galaxy A06 (SM-A065F) with a MediaTek MT6769V system on chip, 8 CPU cores and 3,720,464 kB of kernel-reported memory (a 4 GB-class phone), running Android 16. The evaluation build is the release build of Section III.D, made debuggable so that test audio could be copied into private storage, with the audio library's missing Oboe native library added by hand; the debuggable flag affects only the Java layer. The phone was in airplane mode.

Each run starts through a private deep link that names the WAV, the delegate, a no-op flag and a chunk limit. The application logs model load, decode and chunking times, and per chunk the inference, PCM indicator, $V_c$ and database write times with the chunk's scalars. At the end of each run a host script reads the peak resident set size (VmHWM), the most physical memory the process held at once, reported here as peak memory use. Three full CPU runs process the same 10 min window (609.6 s, 61 chunks). The first two chunks of every run are excluded as warm-up, and stage times are the median and interquartile range (IQR) over the rest. The real-time factor (RTF) is the total elapsed run time divided by the duration of the processed audio. Then come three 20-chunk trials: the NNAPI delegate, the GPU delegate, and a no-op model that skips the encoder and substitutes an all-zero embedding of the same size, which isolates the cost of everything except the encoder. E9 compares the per-chunk scalars logged by the first CPU run with a Python re-implementation of the application's indicator code (the Python port), run on the same WAV.

## V. Results

All analyses cover the 30 windows and the 2,204 retained chunks. Brackets give 95% cluster-bootstrap CIs.

### A. INT8 Fidelity (E1)

Table II reports the fidelity and parity results. The median per-chunk row cosine between the INT8 and float32 embeddings was below the 0.99 rule, and the 5th percentile shows that some chunks diverge strongly. The INT8 model also lowers $V_c$. Its median absolute relative drift of 9.1% is above the 5% rule. Both measures miss the rule, so the INT8 conversion has a measurable cost. The zero padding row changes $V_c$ by a median of 0.02%, which is negligible. Conversion and quantisation error are not separated.

**Table II. INT8 fidelity (E1) and app versus Python parity (E9).**

| Measure | Value | 95% CI or range |
| --- | --- | --- |
| Median row cosine, INT8 vs float32 | 0.924 | [0.917, 0.930] |
| 5th percentile of per-chunk cosine | 0.601 | [0.515, 0.691] |
| Median relative Frobenius error | 49.7% | [48.8, 50.4] |
| Median relative drift of $V_c$ | -8.1% | IQR -16.3 to -4.0 |
| Median absolute relative drift of $V_c$ | 9.1% | [8.2, 10.4] |
| E9 max abs speech ratio difference | 0.000 | median 0.000 |
| E9 chunks with equal pause count | 100% | 61 of 61 |
| E9 median $\lvert\Delta V_c\rvert$ | 0.0004 | max 0.0019 |

### B. Speech Activity and Pauses (E2, E3, E5, E6)

Table III reports the VAD results. Over 689,535 pooled frames the gate agreed with Silero VAD at $\kappa = 0.956$, above the 0.6 rule. The gate found 7,685 pauses and Silero VAD 7,801, a pause F1 of 0.959.

**Table III. Gate versus Silero VAD (E2) and gain scaling (E5).**

| Analysis | Kappa | Accuracy | Pause F1 |
| --- | --- | --- | --- |
| E2, all retained frames | 0.956 [0.953, 0.960] | 0.979 [0.978, 0.980] | 0.959 [0.953, 0.964] |
| Post-hoc, frames with RMS $\geq 0.0004$ | 0.583 [0.567, 0.600] | 0.967 [0.964, 0.969] | n/a |

| Gain scaling (E5) | Floor binds | Max speech ratio change | Equal pause count | Floor free at both gains |
| --- | --- | --- | --- | --- |
| Gain 0.5 | 2,147 of 2,204 | 0.058 | 86.5% | 57, all equal |
| Gain 2.0 | 2,027 of 2,204 | 0.045 | 86.2% | 84, all equal |

The high frame agreement has a cause the plan did not anticipate. A post-hoc analysis, not pre-registered, counted frames with an RMS below 0.0004, near digital silence. Such frames made up 37.5% [34.3, 41.1] of all retained frames, and 92.0% [90.9, 93.0] of the frames that Silero VAD marked as non-speech. The lessons were recorded in Zoom with its default noise suppression [21], which in this corpus gates the audio to near digital silence at the source. Most reference non-speech is therefore silence that any amplitude threshold detects. On frames at or above 0.0004, only 5.2% were Silero non-speech, and agreement fell to $\kappa = 0.583$, moderate in the Table I bands. The headline $\kappa$ mostly measures agreement on gated silence.

In E3, Silero VAD agreed with the hand labels at a pooled $\kappa = 0.899$ over 11,268 frames, above the 0.7 rule, so it is usable as the reference. Per segment $\kappa$ was 0.918, 0.906 and 0.786, lowest where speech filled 16% of frames; the gate scored $\kappa = 0.896$. The segments also contain gated silence, so E3 does not remove the gating caveat.

E5 scaled the audio by 0.5 and 2. At the original gain, the 0.001 floor in (2) sets the threshold on 96.2% of chunks (2,120 of 2,204). On this corpus the adaptive threshold therefore acts as a fixed 0.001 gate. Scaling changed the speech ratio by up to 0.058, above the 0.01 rule, and changed the pause count on about 14% of chunks, so the gate is not gain-invariant. $V_c$ also moves with gain: on three windows (205 chunks) its median relative change was 2.2% at gain 0.5 and 1.5% at gain 2.0.

E6 swept 75 parameter cells. The default cell gave a frame F1 of 0.982 and a pause F1 of 0.959, against best cells of 0.983 and 0.959, well within the 0.05 rule. The grid is flat because the floor sets the threshold on most chunks.

### C. Embedding Dispersion and Prosody (E4, E7)

Table IV reports the correlations; 2,076 of the 2,204 chunks had a defined F0 standard deviation. The Spearman correlation of $V_c$ with the F0 semitone standard deviation was small and negative ($\rho = -0.089$). The correlations with speech activity and loudness were strong (Table IV; also $\rho = 0.879$ with voiced fraction and $\rho = 0.874$ with gate speech ratio). The partial correlation with F0 variability, controlling for Silero speech ratio and mean RMS, was $\rho = -0.101$, below the 0.3 rule. $V_c$ therefore does not track pitch variability beyond speech activity and loudness. Fig. 2 shows $V_c$ rising with the Silero speech ratio and flat across F0 variability.

**Fig. 2.** $V_c$ against F0 semitone standard deviation per chunk, coloured by Silero speech ratio. [research/figures/fig2b_embedding_vs_f0.png]

**Table IV. $V_c$ correlations (E4) and lesson-type means (E7).**

| E4: Spearman $\rho$ of $V_c$ with | $\rho$ | 95% CI |
| --- | --- | --- |
| F0 semitone std | -0.089 | [-0.152, -0.032] |
| Silero speech ratio | 0.879 | [0.846, 0.907] |
| Mean RMS | 0.812 | [0.769, 0.852] |
| F0 std, partial given speech ratio and RMS | -0.101 | [-0.147, -0.056] |

| E7 measure | Theory | Practical | Cliff's $\delta$ | Holm $p$ |
| --- | --- | --- | --- | --- |
| $V_c$ | 0.113 | 0.121 | -0.244 | 0.794 |
| F0 std (semitones) | 3.41 | 3.52 | -0.182 | 0.814 |
| Silero speech ratio | 0.575 | 0.614 | -0.138 | 0.814 |
| Pauses per minute | 21.1 | 20.6 | 0.280 | 0.794 |

E7 compared the 15 Theory and 15 Practical window means. No measure met the rule (Table IV), so the lesson types did not differ. The evaluation in the first author's undergraduate project had reported a difference on fewer lessons; it is not supported here.

### D. Device Cost and Parity (E8, E9)

Table V and Fig. 3 report the device runs. The three full CPU runs gave median inference times of 15.4 to 15.5 s per 10 s chunk, with IQRs within 15,363 to 15,524 ms, and total run times of 951 to 956 s for 609.6 s of audio. Every other per-chunk stage costs under 0.1 s (Fig. 3).

**Table V. Device cost on the Galaxy A06 (E8).**

| Run | Inference (ms) | RTF | Memory (GB) | Outcome |
| --- | --- | --- | --- | --- |
| CPU 1 (parity) | 15,439 | 1.56 | 0.79 | |
| CPU 2 | 15,424 | 1.56 | 0.75 | |
| CPU 3 | 15,510 | 1.57 | 0.70 | |
| NNAPI | 15,441 | 1.59 | 0.78 | no gain ($1.00\times$) |
| GPU | none | none | 0.43 | failed to load |
| No-op | 0.56 | 0.03 | 0.57 | n/a |

The NNAPI delegate gave a speed-up of exactly $1.00\times$, with outputs that agreed with the CPU runs under the E9 bound, so it brought no gain. A speed-up of exactly $1.00\times$ suggests that NNAPI fell back to the CPU. The GPU delegate did not finish initialising within the 1,200 s run timeout and is reported as failed. The no-op model shows that everything except the encoder costs about 3% of real time; the encoder is the whole bottleneck.

**Fig. 3.** Median time per chunk by stage, the median of the three CPU runs' medians, on a log scale: encoder inference 15,439 ms, acoustic variability 93 ms, database write 17 ms, PCM indicators 14 ms. [research/figures/fig3_stage_costs.png]

E9 matched all 61 chunks of the parity run with the Python port (Table II). Speech ratios and pause counts were equal on every chunk, and the $V_c$ difference was within the bound. The offline results therefore describe the indicators the application computes.

## VI. Discussion and Limitations

### A. What Holds

Offline operation on a budget phone is feasible. A 94 million parameter encoder ran to completion on a 10 min lesson with a peak memory use of 0.79 GB on a 4 GB-class phone, with embedding memory bounded to one chunk. The application and the Python port agree on speech ratio and pause counts, so the validity results transfer to the shipped indicators, and on the noise-gated audio of this corpus the gate and the pause rule match a trained reference closely.

### B. What Fails

Real-time analysis fails. The encoder takes 15.4 s per 10 s chunk on the CPU, the NNAPI delegate gave no speed-up and likely fell back to the CPU, and the GPU delegate did not load. A 60 min lesson needs about 94 min of processing, which post-hoc reflection tolerates.

The embedding-dispersion indicator is not a prosody measure. $V_c$ tracks how much speech is present ($\rho = 0.88$) and how loud it is ($\rho = 0.81$), and has a small negative partial correlation with F0 variability. It should not be presented to teachers as prosody or expressiveness.

The gate is not gain-invariant. The 0.001 floor binds on about 96% of chunks, so the detector is a fixed threshold on this corpus, and halving or doubling the gain shifts the speech ratio by up to 0.058. A quieter microphone or a larger distance changes the indicator.

### C. Why

The encoder's final layer comes from a model fine-tuned for CTC speech recognition, an objective that rewards phonetic content and may discard prosodic detail, consistent with layer 17 of the large model predicting fluency better than its final layer [9]; this was not tested here. Temporal dispersion of such a layer mostly measures the alternation between speech and non-speech frames, which the correlation with speech ratio shows.

The VAD result depends on the noise-gated Zoom audio (Section V.B). The same gating would explain why the floor binds: 2.5 times a near-zero 10th percentile is below 0.001.

### D. Next Steps

A smaller or distilled encoder is needed before the device can approach real time. Intermediate transformer layers should be tested as a prosody source with the same partial-correlation test, and an on-device F0 tracker would give a direct pitch variability measure at a small fraction of the encoder's cost. The corpus should be extended to several teachers, rooms and recording chains without noise gating, with more than one annotator. A teacher-facing evaluation is needed before any claim about reflection.

### E. Limitations

- One teacher, one course and one Zoom setup, whose noise gating inflates frame agreement and makes the adaptive floor bind; the results do not generalise beyond that setting.
- Students are audible, and some may be under 18. Publication is aggregate-only on the basis of participant permission; no ethics committee approved this secondary analysis.
- Energy consistency and the interpreter bands shown to the teacher are not validated, no usability study was run, and the real-time target set for the application is missed.
- Only a 10 min recording was run on the device.
- E3 uses one annotator on three 2 min segments, with no inter-rater measure or CI.

## VII. Conclusion

Cadence shows that a 94 million parameter wav2vec 2.0 encoder can run fully offline on a budget Android phone. The pipeline runs at 1.56 times real time on the CPU and no delegate gave a speed-up, so post-hoc rather than live analysis is the supported mode. Much of the gate's agreement with the reference detector comes from gated silence, the gate shifts with microphone gain, and the embedding-dispersion indicator tracks speech activity and loudness and should not be presented as prosody.

## Acknowledgment

Generative AI (Anthropic's Claude) assisted with the application code, the analysis scripts and drafting the text, which the authors revised and verified. Every reported number comes from the analysis scripts in the project repository.

## References

[1] T. R. Tripp and P. J. Rich, "The influence of video analysis on the process of teacher change," *Teach. Teach. Educ.*, vol. 28, no. 5, pp. 728-739, Jul. 2012. doi: 10.1016/j.tate.2012.01.011.

[2] S. Dutta, S. Chandupatla, and J. Hansen, "Adapting Whisper for lightweight and efficient automatic speech recognition of children for on-device edge applications," arXiv:2507.14451, Jul. 2025. doi: 10.48550/arXiv.2507.14451.

[3] M. T. Owens et al., "Classroom sound can be used to classify teaching practices in college science courses," *Proc. Natl. Acad. Sci. U.S.A.*, vol. 114, no. 12, pp. 3085-3090, Mar. 2017. doi: 10.1073/pnas.1618693114.

[4] P. J. Donnelly, N. Blanchard, B. Samei, A. M. Olney, X. Sun, B. Ward, S. Kelly, M. Nystrand, and S. K. D'Mello, "Automatic teacher modeling from live classroom audio," in *Proc. 24th Conf. User Modeling, Adaptation and Personalization (UMAP)*, Halifax, Canada, 2016, pp. 45-53. doi: 10.1145/2930238.2930250.

[5] A. Baevski, Y. Zhou, A. Mohamed, and M. Auli, "wav2vec 2.0: A framework for self-supervised learning of speech representations," in *Advances in Neural Information Processing Systems*, vol. 33, 2020.

[6] Silero Team, "Silero VAD: Pre-trained enterprise-grade voice activity detector (VAD), number detector and language classifier," GitHub repository, 2024. [Online]. Available: https://github.com/snakers4/silero-vad

[7] P. Boersma and D. Weenink, "Praat: Doing phonetics by computer," computer program, version 6.1.38. Accessed: Oct. 9, 2026. [Online]. Available: https://www.praat.org

[8] A. Pasad, J.-C. Chou, and K. Livescu, "Layer-wise analysis of a self-supervised speech representation model," in *Proc. IEEE Autom. Speech Recognit. Understanding Workshop (ASRU)*, Cartagena, Colombia, 2021, pp. 914-921. doi: 10.1109/ASRU51503.2021.9688093.

[9] M. Vaidya, B. K. Sahoo, and P. Rao, "Deep learning for assessment of oral reading fluency," arXiv:2405.19426, May 2024. doi: 10.48550/arXiv.2405.19426.

[10] A. A. Attia, D. Demszky, T. Ogunremi, J. Liu, and C. Espy-Wilson, "CPT-boosted wav2vec2.0: Towards noise robust speech recognition for classroom environments," in *Proc. IEEE Int. Conf. Acoust., Speech Signal Process. (ICASSP)*, 2025, pp. 1-5. doi: 10.1109/ICASSP49660.2025.10890830.

[11] B. Jacob, S. Kligys, B. Chen, M. Zhu, M. Tang, A. Howard, H. Adam, and D. Kalenichenko, "Quantization and training of neural networks for efficient integer-arithmetic-only inference," in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, Salt Lake City, UT, USA, 2018, pp. 2704-2713. doi: 10.1109/CVPR.2018.00286.

[12] Google AI Edge, "Post-training quantization," LiteRT documentation. Accessed: Oct. 9, 2026. [Online]. Available: https://developers.google.com/edge/litert/models/post_training_quantization


[13] E. J. Hunter and I. R. Titze, "Variations in intensity, fundamental frequency, and voicing for teachers in occupational versus nonoccupational settings," *J. Speech Lang. Hear. Res.*, vol. 53, no. 4, pp. 862-875, Aug. 2010. doi: 10.1044/1092-4388(2009/09-0040).

[14] M. Okrasa, M. P. Wozniak, A. Walczak, N. Bartlomiejczyk, H. Muller, K. Grudzien, and A. Romanowski, "Supporting self-development of speech delivery for education professionals," in *Proc. 21st Int. Conf. Mobile Ubiquitous Multimedia (MUM)*, 2022, pp. 251-253. doi: 10.1145/3568444.3570588.

[15] J. Sohn, N. S. Kim, and W. Sung, "A statistical model-based voice activity detection," *IEEE Signal Process. Lett.*, vol. 6, no. 1, pp. 1-3, Jan. 1999. doi: 10.1109/97.736233.

[16] Y. Jadoul, B. Thompson, and B. de Boer, "Introducing Parselmouth: A Python interface to Praat," *J. Phonetics*, vol. 71, pp. 1-15, Nov. 2018. doi: 10.1016/j.wocn.2018.07.001.

[17] J. Cohen, "A coefficient of agreement for nominal scales," *Educ. Psychol. Meas.*, vol. 20, no. 1, pp. 37-46, Apr. 1960. doi: 10.1177/001316446002000104.

[18] J. R. Landis and G. G. Koch, "The measurement of observer agreement for categorical data," *Biometrics*, vol. 33, no. 1, pp. 159-174, Mar. 1977. doi: 10.2307/2529310.

[19] N. Cliff, "Dominance statistics: Ordinal analyses to answer ordinal questions," *Psychol. Bull.*, vol. 114, no. 3, pp. 494-509, Nov. 1993. doi: 10.1037/0033-2909.114.3.494.

[20] S. Holm, "A simple sequentially rejective multiple test procedure," *Scand. J. Statist.*, vol. 6, no. 2, pp. 65-70, 1979. [Online]. Available: https://www.jstor.org/stable/4615733

[21] Zoom Video Communications, "Changing settings in the Zoom Workplace desktop and mobile app," Zoom Support. Accessed: Oct. 9, 2026. [Online]. Available: https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0060612

## Drafting notes (remove before submission)

### (a) Numbers used and their sources

Rounding: ratios, kappa, rho and CIs to three decimals; ms to the nearest integer; kB to GB divided by 1e6 and shown to two decimals; percentages to one decimal where the source is a fraction.

Sections I to IV:

| Number | Where used | Source |
| --- | --- | --- |
| 94 million / 94,371,712 parameters | Abstract, I, III.B, VI, VII | research/results/environment.md (Model) |
| Samsung Galaxy A06, SM-A065F, MediaTek MT6769V, 8 CPU cores, MemTotal 3,720,464 kB, Android 16 | Abstract, I, IV.D | environment.md (Device); research/results/device/device_info.txt. "Helio G85" and "no NPU" are not in the committed sources and are no longer printed |
| "4 GB-class phone" | IV.D, VI.A | description only, from MemTotal 3,720,464 kB |
| 16 kHz mono, 10 s, 160,000 samples, zero-padded tail | III.A, Fig. 1 | services/audioPreprocessing.ts; constants/recording.ts |
| 8 s minimum chunk for aggregates; fallback keeps all | III.A | src/ml/aggregation.ts |
| 30 windows, 89 recordings | Abstract, I, IV.A | research/README.md; research/corpus/manifest.csv |
| facebook/wav2vec2-base-960h, CTC fine-tuned, 960 h LibriSpeech, 12 layers, last hidden state, head dropped, no fine-tuning | III.B | notes/research/03-notebooks-and-evaluation.md section 1 |
| Dynamic-range quantisation, float32 I/O, no calibration | III.B | 03-notebooks-and-evaluation.md section 1; 08-bibliography.md litert2026 |
| 360.5 MB float32 TFLite file | III.B | environment.md (notebook output line "TFLite saved ... (360.5 MB)") |
| 91.87 MiB INT8 file (96,328,160 bytes) | III.B | environment.md (Model) |
| 499 frames padded to 500, 20 ms step; no normalisation; CPU, no delegate | III.B | 03-notebooks-and-evaluation.md; src/ml/modelLoader.ts |
| 512-sample frames, floor(0.1 F), max(0.001, 2.5 x P10), r_f >= tau, 8 frames | III.C | src/ml/indicatorExtractor.ts |
| Duration-weighted SAR; E as population std; session V as mean | III.C | src/ml/aggregation.ts |
| V_c over 500 x 768 including padding | III.C | indicatorExtractor.ts (computeEmbeddingStd) |
| 1.536 MB per embedding | III.D | 500 x 768 x 4 bytes |
| allowBackup false; blocked permissions; INTERNET blocked in release | III.D | app.json; app.config.js |
| DART 90 percent, 1,486 recordings, 67 courses; teachers 30 +/- 11 percent | II | 08-bibliography.md owens2017, hunter2010 allowed claims |
| Consent terms; no ethics committee approval for this secondary analysis; students may be under 18 | IV.A, VI.E | research/ETHICS.md |
| Seed, 10 originals forced in, 20 random; 16 kHz mono pcm_s16le | IV.A | research/README.md; manifest.csv |
| Windows 604 to 879 s, mean 737 s, 6.14 h; 2,225 chunks, 2,204 kept | IV.A, V | manifest.csv duration_s; summaries line 3 |
| Silero VAD 6.2.3; frame grid; prob >= 0.5; pause rule | IV.B | environment.md (Software); research/README.md |
| Three 2 min hand-label segments at 4:00 to 6:00 | IV.B | research/corpus/label_segments.csv; research/README.md |
| Praat 6.1.38; praat-parselmouth 0.4.7 | IV.B, ref [7] | environment.md (Software) |
| Table I rules; Landis and Koch bands 0.41-0.60, 0.61-0.80, 0.81-1.00 | IV.C | plan E1 to E9; 08-bibliography.md landis1977 |
| Cluster bootstrap 30 windows, 1,000 resamples, fixed seed | IV.C | summaries line 3 |
| debuggable flag; Oboe library added by hand | IV.D | research/README.md (Device evaluation build) |
| Airplane mode | IV.D | device_info.txt airplane_mode_on=1; research/ETHICS.md |
| Deep link, stage logs, VmHWM | IV.D | research/scripts/device/run_device_eval.sh; src/eval/evalLog.ts |
| 3 CPU runs on 609.6 s, 61 chunks; 20-chunk trials; warm-up 2; 1,200 s timeout | IV.D, V.D | device_cost.csv; 05_fidelity_parity_summary.md; run_protocol.sh |

Sections V to VII and Abstract (v2 prints shares and relative changes as percent: 0.375 as 37.5%, 0.0002 as 0.02%, 0.022 as 2.2%, and so on):

| Number | Where used | Source |
| --- | --- | --- |
| Cosine 0.924 [0.917, 0.930]; p5 0.601 [0.515, 0.691]; Frobenius 0.497 [0.488, 0.504] | Table II, Abstract, VI.A | 05_fidelity_parity_summary.md E1; e1_fidelity.csv |
| V_c drift -0.081 (IQR -0.163 to -0.040); abs 0.091 [0.082, 0.104]; "about 8 percent" | Table II, VI.A | 05 summary E1 |
| Zero-row artefact 0.0002 | V.A | 05 summary E1 |
| Pooled frames 689,535; kappa 0.956 [0.953, 0.960]; accuracy 0.979 [0.978, 0.980]; pause F1 0.959 [0.953, 0.964]; pauses 7,685 and 7,801 | V.B, Table III, Abstract | 04_vad_agreement_summary.md E2 |
| Near-silence share 0.375 [0.343, 0.411]; non-speech near silence 0.920 [0.909, 0.930]; kappa 0.583 [0.567, 0.600]; accuracy 0.967 [0.964, 0.969]; prevalence 0.052 | V.B, Table III, VI.C, Abstract | 08_posthoc_gating_summary.md |
| E5 floor binds: original gain 2,120 of 2,204 (96.2 percent); gain 0.5: 2,147; gain 2.0: 2,027 | V.B, Table III, VI.B | 04 summary E5 (changed: the earlier draft printed 2,120 as the gain 2.0 count and "97 percent" as the headline; 2120 / 2204 = 0.962) |
| E5 max abs speech ratio change 0.058 and 0.045; equal pause count 86.5 and 86.2 percent; non-binding n = 57 and 84, all equal | V.B, Table III, VI.B | 04 summary E5 (0.05751, 0.04473, 0.8648, 0.8621) |
| V_c gain change n = 205: 0.022 max 0.803; 0.015 max 0.771 | V.B | 04 summary E5 |
| E6: 75 cells; default 0.982 and 0.959; best 0.983 and 0.959 | V.B | 04 summary E6; e6_sweep_grid.csv (75 rows) |
| F0 defined on 2,076 chunks; rho -0.089 [-0.152, -0.032]; voiced fraction 0.879; Silero 0.879 [0.846, 0.907]; gate 0.874; RMS 0.812 [0.769, 0.852] | V.C, Table IV, VI.B | 06_prosody_stats_summary.md E4 |
| Partial rho -0.101 [-0.147, -0.056]; "about minus 0.10" | Table IV, Abstract | 06 summary E4 |
| E7 rows; smallest Holm p 0.794; largest abs delta 0.280 | Table IV, V.C | 06 summary E7; e7_theory_vs_practical.csv |
| Inference medians 15,439, 15,424, 15,510 ms; "15.4 to 15.5 s"; "15.4 s" | Table V, V.D, Abstract, VI.B | device_cost.csv inferenceMs_median; 05 summary E8 |
| IQRs within 15,363 to 15,524 ms; wall 951 to 956 s; RTF 1.56, 1.56, 1.57 | V.D, Table V, VII | device_cost.csv inferenceMs_q1/q3, total_ms, real_time_factor |
| Stage medians: inference 15,439, V_c 93, DB write 17, PCM 14 ms (pooled over the 3 CPU runs) | Fig. 3 caption | device_cost.csv per-run medians (median of three: 15,439; 92.7 to 93.0; 17.05 to 17.19; 14.02 to 14.16) |
| VmHWM 0.79, 0.75, 0.70 GB (kB x 1024 / 1e9) | Table V, Abstract, VI.A | device_cost.csv vmhwm_kb / 1e6 (max PSS is no longer printed; the PSS-over-time panel was dropped) |
| NNAPI 15,441 ms; RTF 1.59; VmHWM 0.78 GB; 1.00x | Table V, V.D | device_cost.csv nnapi20; 05 summary E8 |
| GPU failed to load; VmHWM 0.43 GB; 1,200 s timeout | Table V, V.D | device_cost.csv gpu20; run_protocol.sh TIMEOUT_S |
| No-op inference 0.56 ms; RTF 0.03; VmHWM 0.57 GB | Table V, V.D | device_cost.csv noop20 (0.561, 0.0297, 559780) |
| E9: 61 chunks; 0.000; 100 percent; 0.0004 max 0.0019 | Table II, V.D | 05 summary E9; e9_parity.csv |
| "about 94 min" for 60 min | VI.B | 60 x 1.56 |
| E3: 11,268 frames; Silero kappa 0.899; gate 0.896; per segment 0.918, 0.906, 0.786; speech share 0.593, 0.621, 0.162 | Abstract, V.B | 04 summary E3; e3_hand_labels.csv |
| Zoom default noise suppression | V.B, VI.C, VI.E | ref [21], fetched 2026-10-09; recording software stated by the author |

### (b) Open items

1. E3 filled on 2026-10-09 from 04_vad_agreement.py; IV.B, VI.D and VI.E updated.
2. Resolved: the build embeds fig2b and fig3 from the caption paths.
3. Ref [18] page range 159-174 is unverified in Crossref (08-bibliography.md); ref [5] has no page range, as instructed by the bibliography.
4. Ref [3] uses "et al." (73 authors); template decision for the student.

### (c) Reference numbering (order of first appearance)

[1] tripp2012, [2] dutta2025, [3] owens2017, [4] donnelly2016, [5] baevski2020, [6] silero2024, [7] boersma_praat, [8] pasad2021, [9] vaidya2024, [10] attia2025cpt, [11] jacob2018, [12] litert2026, [13] hunter2010, [14] okrasa2022, [15] sohn1999, [16] jadoul2018, [17] cohen1960, [18] landis1977, [19] cliff1993, [20] holm1979, [21] zoom_settings.

### (d) Word counts

Stale since the 2026-10-09 v2 revision; recount before relying on these.

Counted on whitespace-separated tokens; headings, keywords, table captions, table separator rows and references excluded. Table cells (including header rows) are counted separately. Figure captions and equations count as prose. The previous pass counted 4,726 prose and 601 table words with a counter that excluded table header rows, so the table columns are not directly comparable.

| Section | Prose | Tables |
| --- | --- | --- |
| Abstract | 199 | 0 |
| I. Introduction | 362 | 0 |
| II. Related Work | 334 | 0 |
| III. System | 822 | 0 |
| IV. Method | 941 | 328 |
| V. Results | 923 | 442 |
| VI. Discussion and Limitations | 701 | 0 |
| VII. Conclusion | 131 | 0 |
| Total | 4413 | 770 |

Space removed this pass: about 310 prose words, the E6 heatmap panel, the PSS-over-time panel (Fig. 2 is now one single-column scatter and Fig. 3 one single-column bar chart), and two shorter tables. Rebuild the docx to confirm the 6-page fit; if it still spills, the next cuts are the E5 V_c gain sentence in V.B and the Next Steps paragraph.
