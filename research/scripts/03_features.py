import argparse
import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.pcm import FRAME_SIZE, SAMPLE_RATE, frame_rms, pcm_indicators  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "research/corpus/manifest.csv"
WAV_DIR = ROOT / "data/wav"
RESULTS = ROOT / "research/results"
INT8_MODEL = ROOT / "assets/models/encoder_wav2vec2_int8.tflite"
CHUNK = 160000
STEPS, DIMS = 500, 768
MIN_VOICED_FRAMES = 20


def embedding_std(emb):
    return float(np.std(emb.astype(np.float64), axis=0).mean())


def fidelity(q, f):
    qn, fn = np.linalg.norm(q, axis=1), np.linalg.norm(f, axis=1)
    cos = (q * f).sum(axis=1) / np.maximum(qn * fn, 1e-12)
    return float(np.median(cos)), float(cos.min()), float(np.linalg.norm(q - f) / np.linalg.norm(f))


class Int8:
    def __init__(self, threads):
        import tensorflow as tf

        self.it = tf.lite.Interpreter(model_path=str(INT8_MODEL), num_threads=threads)
        self.it.allocate_tensors()
        self.i = self.it.get_input_details()[0]["index"]
        self.o = self.it.get_output_details()[0]["index"]

    def __call__(self, chunk):
        self.it.set_tensor(self.i, chunk.reshape(1, CHUNK))
        self.it.invoke()
        emb = self.it.get_tensor(self.o)[0]
        assert emb.shape == (STEPS, DIMS)
        return emb.copy()


class Float:
    def __init__(self):
        import torch
        from transformers import Wav2Vec2Model

        self.torch = torch
        self.m = Wav2Vec2Model.from_pretrained("facebook/wav2vec2-base-960h").eval()

    def __call__(self, chunk):
        with self.torch.no_grad():
            out = self.m(input_values=self.torch.from_numpy(chunk).reshape(1, CHUNK)).last_hidden_state
        emb = out[0].numpy()
        assert emb.shape == (STEPS - 1, DIMS)
        return emb


def f0_per_chunk(pcm, n_chunks, true_ms):
    import parselmouth

    pitch = parselmouth.Sound(pcm.astype(np.float64), sampling_frequency=SAMPLE_RATE).to_pitch_ac(
        time_step=0.01, pitch_floor=75.0, pitch_ceiling=500.0
    )
    t = pitch.xs()
    f0 = pitch.selected_array["frequency"]
    out = []
    for k in range(n_chunks):
        sel = (t >= k * 10.0) & (t < k * 10.0 + true_ms[k] / 1000.0)
        f = f0[sel]
        v = f[f > 0]
        out.append(
            {
                "f0_voiced_fraction": len(v) / len(f) if len(f) else np.nan,
                "f0_semitone_std": float(np.std(12 * np.log2(v / 100.0))) if len(v) >= MIN_VOICED_FRAMES else np.nan,
                "f0_median_hz": float(np.median(v)) if len(v) else np.nan,
            }
        )
    return out


def silero_probs(model, chunks_real):
    import torch

    probs = []
    for real in chunks_real:
        n = -(-len(real) // FRAME_SIZE)
        buf = np.zeros(n * FRAME_SIZE, np.float32)
        buf[: len(real)] = real
        p = np.empty(n, np.float32)
        with torch.no_grad():
            for i in range(n):
                p[i] = model(torch.from_numpy(buf[i * FRAME_SIZE : (i + 1) * FRAME_SIZE]), SAMPLE_RATE).item()
        probs.append(p)
    return probs


def process_window(wid, args, suffix, int8, flt, silero, pool):
    pcm, sr = sf.read(WAV_DIR / f"{wid}.wav", dtype="float32", always_2d=False)
    assert sr == SAMPLE_RATE and pcm.ndim == 1, (wid, sr, pcm.shape)
    pcm = (pcm * np.float32(args.gain)).astype(np.float32)
    n_chunks = -(-len(pcm) // CHUNK)
    chunks, reals = [], []
    for k in range(n_chunks):
        real = pcm[k * CHUNK : (k + 1) * CHUNK]
        buf = np.zeros(CHUNK, np.float32)
        buf[: len(real)] = real
        chunks.append(buf)
        reals.append(real)
    true_ms = [len(r) / SAMPLE_RATE * 1000 for r in reals]

    futs = [pool.submit(int8, c) for c in chunks] if int8 else None
    rows = [{"window_id": wid, "chunk_index": k, "true_duration_ms": true_ms[k]} for k in range(n_chunks)]
    frames = {"frame_rms": [], "gate_speech": [], "chunk_index": []}
    for k in range(n_chunks):
        rms = frame_rms(chunks[k], len(reals[k]))
        m, gate = pcm_indicators(rms)
        rows[k].update(m)
        frames["frame_rms"].append(rms.astype(np.float32))
        frames["gate_speech"].append(gate)
        frames["chunk_index"].append(np.full(len(rms), k, np.int32))

    if silero:
        silero.reset_states()
        probs = silero_probs(silero, reals)
        for k in range(n_chunks):
            rows[k]["silero_speech_ratio"] = float((probs[k] >= 0.5).mean())
        frames["silero_prob"] = probs
        for k, r in enumerate(f0_per_chunk(pcm, n_chunks, true_ms)):
            rows[k].update(r)

    for k in range(n_chunks):
        q = futs[k].result() if int8 else None
        if q is not None:
            rows[k]["emb_std_int8_500"] = embedding_std(q)
            rows[k]["emb_std_int8_499"] = embedding_std(q[: STEPS - 1])
        if flt:
            f = flt(chunks[k])
            rows[k]["emb_std_float_499"] = embedding_std(f)
            rows[k]["cos_median"], rows[k]["cos_min"], rows[k]["rel_frobenius"] = fidelity(q[: STEPS - 1], f)

    (RESULTS / "frames").mkdir(parents=True, exist_ok=True)
    (RESULTS / "partial").mkdir(exist_ok=True)
    np.savez_compressed(
        RESULTS / "frames" / f"{wid}{suffix}.npz", **{k: np.concatenate(v) for k, v in frames.items()}
    )
    pd.DataFrame(rows).to_csv(RESULTS / "partial" / f"{wid}{suffix}.csv", index=False)
    return n_chunks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", nargs="+")
    ap.add_argument("--skip-float", action="store_true")
    ap.add_argument("--pcm-only", action="store_true")
    ap.add_argument("--gain", type=float, default=1.0)
    ap.add_argument("--threads", type=int, default=8)
    args = ap.parse_args()

    suffix = "" if args.gain == 1.0 else f"_gain{args.gain:g}"
    if args.pcm_only:
        suffix += "_pcmonly"
    elif args.skip_float:
        suffix += "_nofloat"
    RESULTS.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(message)s",
        handlers=[logging.FileHandler(RESULTS / "03_features.log"), logging.StreamHandler()],
    )
    log = logging.getLogger()

    ids = list(pd.read_csv(MANIFEST)["window_id"])
    wins = args.windows or ids
    assert set(wins) <= set(ids), set(wins) - set(ids)
    todo = [
        w
        for w in wins
        if not ((RESULTS / "partial" / f"{w}{suffix}.csv").exists() and (RESULTS / "frames" / f"{w}{suffix}.npz").exists())
    ]
    log.info("suffix=%r windows=%d todo=%d args=%s", suffix, len(wins), len(todo), vars(args))

    int8 = flt = silero = pool = None
    if not args.pcm_only:
        import torch

        torch_threads = max(1, args.threads // 2)
        torch.set_num_threads(torch_threads)
        int8 = Int8(max(1, args.threads - torch_threads))
        pool = ThreadPoolExecutor(1)
        if not args.skip_float:
            flt = Float()
        from silero_vad import load_silero_vad

        silero = load_silero_vad()

    t_start = time.time()
    for n, w in enumerate(todo):
        t0 = time.time()
        c = process_window(w, args, suffix, int8, flt, silero, pool)
        dt = time.time() - t0
        log.info("%s chunks=%d %.1fs (%.2fs/chunk)", w, c, dt, dt / c)
        if n == 0:
            log.info("estimate: ~%.0f min for %d windows at this rate", dt * len(todo) / 60, len(todo))

    parts = [RESULTS / "partial" / f"{w}{suffix}.csv" for w in wins]
    df = pd.concat([pd.read_csv(p) for p in parts if p.exists()], ignore_index=True)
    df.to_csv(RESULTS / f"chunks{suffix}.csv", index=False)
    log.info("wrote chunks%s.csv rows=%d total %.1f min", suffix, len(df), (time.time() - t_start) / 60)


if __name__ == "__main__":
    main()
