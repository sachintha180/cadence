"""Post-hoc sensitivity (not pre-registered): how much of the E2 frame
agreement comes from source-side noise gating, i.e. frames near digital
silence that any detector classifies as non-speech."""
import numpy as np
import pandas as pd
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.common import MANIFEST, RESULTS, boot_ci, load_chunks

vad = importlib.import_module("04_vad_agreement")

GATED_RMS = 0.0004
SILERO_P = 0.5


def load_frames():
    kept = load_chunks(False).groupby("window_id")["chunk_index"].apply(set)
    out = []
    for w in pd.read_csv(MANIFEST)["window_id"]:
        z = np.load(RESULTS / "frames" / f"{w}.npz")
        m = np.isin(z["chunk_index"], list(kept[w]))
        out.append((w, z["frame_rms"][m], z["gate_speech"].astype(bool)[m], (z["silero_prob"] >= SILERO_P)[m]))
    assert len(out) == 30, len(out)
    return out


def stats(units):
    rms = np.concatenate([u[1] for u in units])
    gate = np.concatenate([u[2] for u in units])
    sil = np.concatenate([u[3] for u in units])
    gated = rms < GATED_RMS
    keep = ~gated
    return np.array([
        gated.mean(),
        (gated & ~sil).sum() / max((~sil).sum(), 1),
        vad.frame_stats(vad.counts(gate[keep], sil[keep]))[2],
        (gate[keep] == sil[keep]).mean(),
        (~sil[keep]).mean(),
    ])


def main():
    units = load_frames()
    point = stats(units)
    lo, hi = boot_ci(units, stats)
    names = [
        "share of frames near digital silence (rms < 0.0004)",
        "share of Silero non-speech frames that are near digital silence",
        "kappa gate vs Silero on frames above 0.0004",
        "accuracy gate vs Silero on frames above 0.0004",
        "Silero non-speech prevalence on frames above 0.0004",
    ]
    rows = [{"metric": n, "value": v, "ci_lo": a, "ci_hi": b} for n, v, a, b in zip(names, point, lo, hi)]
    pd.DataFrame(rows).to_csv(RESULTS / "e2_posthoc_gating.csv", index=False)
    md = ["# 08 Post-hoc: noise-gating sensitivity of E2 (not pre-registered)", ""]
    md += [f"- {r['metric']}: {r['value']:.3f} [{r['ci_lo']:.3f}, {r['ci_hi']:.3f}]" for r in rows]
    (RESULTS / "08_posthoc_gating_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
