import math

import numpy as np

FRAME_SIZE = 512
SAMPLE_RATE = 16000
MIN_SILENCE_THRESHOLD = 0.001


def frame_rms(pcm, real_samples):
    x = np.asarray(pcm[:real_samples], dtype=np.float64)
    n_full, tail = divmod(len(x), FRAME_SIZE)
    out = np.sqrt((x[: n_full * FRAME_SIZE].reshape(n_full, FRAME_SIZE) ** 2).mean(axis=1))
    if tail:
        out = np.append(out, np.sqrt((x[n_full * FRAME_SIZE :] ** 2).mean()))
    return out


def pcm_indicators(rms, multiplier=2.5, percentile=0.1, min_pause_frames=8):
    """Mirrors src/ml/indicatorExtractor.ts. Returns (metrics dict, per-frame speech gate)."""
    n = len(rms)
    if n == 0:
        floor = 0.0
    else:
        floor = float(np.sort(rms)[min(math.floor(n * percentile), n - 1)])
    threshold = max(MIN_SILENCE_THRESHOLD, floor * multiplier)
    speech = rms >= threshold

    pauses = []
    run = 0
    for s in speech:
        if s:
            if run >= min_pause_frames:
                pauses.append(run)
            run = 0
        else:
            run += 1
    if run >= min_pause_frames:
        pauses.append(run)

    ms = FRAME_SIZE * 1000 / SAMPLE_RATE
    return {
        "frame_count": n,
        "noise_floor": floor,
        "silence_threshold": threshold,
        "mean_rms": float(rms.mean()) if n else 0.0,
        "std_rms": float(rms.std()) if n else 0.0,
        "min_rms": float(rms.min()) if n else 0.0,
        "max_rms": float(rms.max()) if n else 0.0,
        "speech_ratio": float(speech.sum() / n) if n else 0.0,
        "pause_count": len(pauses),
        "total_pause_ms": sum(pauses) * ms,
        "longest_pause_ms": max(pauses, default=0) * ms,
    }, speech


if __name__ == "__main__":
    n = 160000
    m, sp = pcm_indicators(frame_rms(np.zeros(n, np.float32), n))
    assert m["speech_ratio"] == 0 and m["pause_count"] == 1 and m["frame_count"] == 313 and not sp.any()
    assert m["total_pause_ms"] == m["longest_pause_ms"] == 313 * 32
    m, _ = pcm_indicators(frame_rms(np.full(n, 0.5, np.float32), n))
    assert m["speech_ratio"] == 0 and m["pause_count"] == 1
    x = np.zeros(n, np.float32)
    x[n // 2 :] = 0.5
    m, _ = pcm_indicators(frame_rms(x, n))
    assert 0.3 < m["speech_ratio"] < 0.7 and m["pause_count"] == 1
    m, _ = pcm_indicators(frame_rms(x, 5000))
    assert m["frame_count"] == 10
    print("pcm self-check ok")
