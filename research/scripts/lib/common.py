import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "research/results"
MANIFEST = ROOT / "research/corpus/manifest.csv"
SEED = 20261009
N_BOOT = 1000
MIN_MS = 8000
N_WINDOWS = 30
NAN_OK = ("f0_semitone_std", "f0_median_hz")


def parse_args(desc):
    ap = argparse.ArgumentParser(description=desc)
    ap.add_argument("--allow-partial", action="store_true", help="lower only the 30-window count assertion")
    return ap.parse_args().allow_partial


def load_chunks(partial, name="chunks.csv", expect_windows=None):
    df = pd.read_csv(RESULTS / name)
    man = pd.read_csv(MANIFEST)[["window_id", "lesson_type"]]
    assert set(df["window_id"]) <= set(man["window_id"]), name
    assert not df.duplicated(["window_id", "chunk_index"]).any(), name
    for w, g in df.groupby("window_id"):
        assert sorted(g["chunk_index"]) == list(range(len(g))), (name, w)
    n = df["window_id"].nunique()
    if expect_windows is not None:
        assert sorted(df["window_id"].unique()) == sorted(expect_windows), f"{name}: windows {sorted(df['window_id'].unique())}, expected {sorted(expect_windows)}"
    else:
        assert n >= 1 and (partial or n == N_WINDOWS), f"{name}: {n} windows, expected {N_WINDOWS}"
    df = df.merge(man, on="window_id")
    types = df.drop_duplicates("window_id")["lesson_type"].value_counts()
    assert partial or expect_windows is not None or (types.get("Theory") == 15 and types.get("Practical") == 15), (name, dict(types))
    bad = [c for c in df.columns if c not in NAN_OK and df[c].isna().any()]
    assert not bad, f"{name}: unexpected NaN in {bad}"
    return df[df["true_duration_ms"] >= MIN_MS].reset_index(drop=True)


def boot_ci(units, stat):
    rng = np.random.default_rng(SEED)
    k = len(units)
    vals = np.asarray([stat([units[i] for i in rng.integers(0, k, k)]) for _ in range(N_BOOT)], float)
    lo, hi = np.nanpercentile(vals, [2.5, 97.5], axis=0)
    return lo, hi


def holm(p):
    p = np.asarray(p, float)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(np.argsort(p)):
        run = max(run, (m - r) * p[i])
        adj[i] = min(1.0, run)
    return adj


def ci_str(v, lo, hi, nd=3):
    return f"{v:.{nd}f} [{lo:.{nd}f}, {hi:.{nd}f}]"


def window_line(df, partial):
    n = df["window_id"].nunique()
    t = df.drop_duplicates("window_id")["lesson_type"].value_counts()
    tag = "PARTIAL (--allow-partial). " if partial else ""
    return (
        f"{tag}Windows: {n} (Theory {t.get('Theory', 0)}, Practical {t.get('Practical', 0)}). "
        f"Chunks >= {MIN_MS} ms: {len(df)}. Bootstrap: {N_BOOT} window-level resamples, seed {SEED}."
    )


def write_csv(df, name, partial):
    df = df.copy()
    if partial:
        df["partial"] = True
    df.to_csv(RESULTS / name, index=False)
    print("wrote", RESULTS / name)


def write_md(name, title, header, lines, partial):
    head = ["# " + title, ""] + (["**PARTIAL**", ""] if partial else []) + [header, ""]
    (RESULTS / name).write_text("\n".join(head + lines) + "\n", encoding="utf8")
    print(("PARTIAL: " if partial else "") + title, "->", RESULTS / name)
