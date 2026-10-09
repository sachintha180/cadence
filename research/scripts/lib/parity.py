"""Compares per-window session summaries from chunks.csv with the saved eval_pipeline.ipynb summaries."""
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]


def notebook_summaries():
    nb = json.load(open(ROOT / "notebooks/eval_pipeline.ipynb", encoding="utf8"))
    text = None
    for c in nb["cells"]:
        for o in c.get("outputs", []):
            t = "".join(o.get("data", {}).get("text/plain", []))
            if "total_session_duration_s" in t:
                text = t
    blocks = [b for b in text.split("\n\n")]
    rows = {}
    for b in blocks:
        lines = b.strip("\n").splitlines()
        names = lines[0].replace("\\", "").split()
        try:
            parsed = {int(ln.split()[0]): dict(zip(names, map(float, ln.replace("\\", "").split()[1:]))) for ln in lines[1:]}
        except ValueError:
            continue
        for i, v in parsed.items():
            rows.setdefault(i, {}).update(v)
    return pd.DataFrame.from_dict(rows, orient="index")


def window_summary(df):
    inc = df[df["true_duration_ms"] >= 8000]
    return {
        "total_session_duration_s": df["true_duration_ms"].sum() / 1000,
        "chunk_count": len(df),
        "aggregate_chunk_count": len(inc),
        "total_pause_count": int(inc["pause_count"].sum()),
        "total_pause_duration_s": inc["total_pause_ms"].sum() / 1000,
        "mean_rms_mean": inc["mean_rms"].mean(),
        "std_rms_mean": inc["std_rms"].mean(),
        "speech_activity_ratio_mean": inc["speech_ratio"].mean(),
        "embedding_std_mean": inc["emb_std_int8_500"].mean(),
    }


if __name__ == "__main__":
    nb = notebook_summaries()
    chunks = pd.read_csv(ROOT / "research/results/chunks.csv")
    man = pd.read_csv(ROOT / "research/corpus/manifest.csv")
    pd.set_option("display.width", 200)
    for wid in sys.argv[1:]:
        sid = man.loc[man.window_id == wid, "original_sample_id"].iloc[0]
        ref = nb.loc[int(sid.split("_")[1]) - 1]
        ours = window_summary(chunks[chunks.window_id == wid])
        out = pd.DataFrame({"ours": ours, "notebook": {k: ref[k] for k in ours}})
        out["diff"] = out.ours - out.notebook
        out["rel"] = out["diff"] / out.notebook
        print(wid, sid)
        print(out.to_string())
