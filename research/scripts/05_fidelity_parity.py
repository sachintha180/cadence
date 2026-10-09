import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import RESULTS, boot_ci, ci_str, load_chunks, parse_args, window_line, write_csv, write_md  # noqa: E402

DEVICE = RESULTS / "device"
WARMUP_CHUNKS = 2
STAGES = ["inferenceMs", "pcmIndicatorsMs", "embeddingStdMs", "dbWriteMs"]
FID_COLS = ["cos_median", "cos_min", "rel_frobenius", "emb_std_float_499", "emb_std_int8_499", "emb_std_int8_500"]


def iqr_str(x, nd=4):
    q1, med, q3 = np.percentile(x, [25, 50, 75])
    return f"median {med:.{nd}f} (IQR {q1:.{nd}f} to {q3:.{nd}f})"


def e1(df, partial):
    missing = [c for c in FID_COLS if c not in df.columns]
    assert not missing, f"chunks.csv lacks {missing}; run 03 without --skip-float/--pcm-only"
    d = df[["window_id"] + FID_COLS].copy()
    assert d[FID_COLS].notna().all().all()
    d["drift_abs"] = d.emb_std_int8_499 - d.emb_std_float_499
    d["drift_rel"] = d.drift_abs / d.emb_std_float_499
    d["zero_row_rel"] = (d.emb_std_int8_500 - d.emb_std_int8_499) / d.emb_std_int8_499
    units = [g for _, g in d.groupby("window_id")]

    def stat(us):
        x = pd.concat(us)
        return np.array([x.cos_median.median(), np.percentile(x.cos_median, 5), x.rel_frobenius.median(),
                         x.drift_rel.abs().median(), x.zero_row_rel.abs().median()])

    v, (lo, hi) = stat(units), boot_ci(units, stat)
    names = ["median_cosine", "p5_cosine", "median_rel_frobenius", "median_abs_rel_drift", "median_abs_zero_row_rel"]
    out = pd.DataFrame({"metric": names, "value": v, "ci_lo": lo, "ci_hi": hi})
    preserved = v[0] >= 0.99 and v[3] < 0.05
    lines = [
        "Rule: \"preserved\" if median cosine >= 0.99 and median abs relative drift < 0.05, else \"measured cost\".",
        f"- Median of per-chunk median row cosine (INT8 vs float, 499 rows): {ci_str(v[0], lo[0], hi[0], 4)}",
        f"- 5th percentile of per-chunk median row cosine: {ci_str(v[1], lo[1], hi[1], 4)}",
        f"- Median relative Frobenius error: {ci_str(v[2], lo[2], hi[2], 4)}",
        f"- embedding_std drift INT8 499 vs float 499, absolute: {iqr_str(d.drift_abs)}",
        f"- embedding_std drift, relative: {iqr_str(d.drift_rel)}",
        f"- Median abs relative drift: {ci_str(v[3], lo[3], hi[3], 4)}",
        f"- Zero-row artefact (INT8 500-row vs 499-row embedding_std), relative: {iqr_str(d.zero_row_rel)}; median abs {ci_str(v[4], lo[4], hi[4], 4)}",
        f"Verdict: {'preserved' if preserved else 'measured cost'}",
    ]
    return out, lines


def read_events(path):
    ev = [json.loads(s) for s in path.read_text(encoding="utf8").splitlines() if s.strip()]
    assert all("event" in e for e in ev), path
    return ev


def device_runs():
    runs = {}
    if DEVICE.exists():
        for p in sorted(DEVICE.glob("*.events.jsonl")):
            runs[p.name[: -len(".events.jsonl")]] = read_events(p)
    return runs


def first(ev, name):
    return next((e for e in ev if e["event"] == name), None)


def e9(df, runs):
    par = {r: ev for r, ev in runs.items() if r.startswith("parity")}
    if not par:
        return None, ["E9 pending"]
    py = df[df.window_id == "w01"].set_index("chunk_index")
    rows, lines = [], [
        "Rule: \"parity\" if max abs speech ratio diff < 0.01, equal pause count on >= 95% of chunks, and median abs embedding_std diff < 0.005; else \"divergent\".",
    ]
    for r, ev in par.items():
        dev = pd.DataFrame([e for e in ev if e["event"] == "chunk"])
        if dev.empty:
            lines.append(f"Run {r}: no chunk events. Verdict: divergent (no data)")
            continue
        assert not dev["index"].duplicated().any(), r
        m = dev.set_index("index").join(py, how="inner")
        assert len(m) > 0, f"{r}: no chunk indices match w01 rows"
        sr = (m.speechRatio - m.speech_ratio).abs()
        pc = (m.pauseCount == m.pause_count).mean()
        es = (m.embeddingStd - m.emb_std_int8_500).abs()
        ok = sr.max() < 0.01 and pc >= 0.95 and es.median() < 0.005
        rows.append({"run": r, "matched_chunks": len(m), "max_abs_speech_ratio_diff": sr.max(), "median_abs_speech_ratio_diff": sr.median(),
                     "pause_count_equal_frac": pc, "median_abs_embedding_std_diff": es.median(), "max_abs_embedding_std_diff": es.max(),
                     "verdict": "parity" if ok else "divergent"})
        lines.append(
            f"Run {r}: matched {len(m)} chunks. Max abs speech ratio diff {sr.max():.5f} (median {sr.median():.5f}). "
            f"Equal pause count on {pc:.3f} of chunks. Median abs embedding_std diff {es.median():.5f} (max {es.max():.5f}). "
            f"Verdict: {'parity' if ok else 'divergent'}"
        )
    return pd.DataFrame(rows), lines


def read_float(path):
    if not path.exists():
        return np.nan
    try:
        return float(path.read_text().strip())
    except ValueError:
        return np.nan


def requested_delegate(run):
    audit = Path(__file__).resolve().parent / "device" / "adb_audit.log"
    if not audit.exists():
        return None
    found = None
    for line in audit.read_text(encoding="utf-8").splitlines():
        if "eval-start" in line and f"run={run}" in line:
            found = line.split("delegate=")[1].split("&")[0]
    return found


def e8(runs):
    if not runs:
        return None, ["E8 pending: no device event files"]
    rows, chunk_out = [], {}
    for r, ev in runs.items():
        ch = pd.DataFrame([e for e in ev if e["event"] == "chunk"])
        load, dec, chk, tot = first(ev, "model_load"), first(ev, "decode"), first(ev, "chunking"), first(ev, "total")
        fail = first(ev, "eval_delegate_failed")
        delegate = (load or fail or {}).get("delegate") or requested_delegate(r)
        timed_out = (DEVICE / f"{r}.timeout").exists()
        row = {"run": r, "delegate": delegate, "noop": "noop" in r, "chunks": len(ch), "failed": fail is not None,
               "timed_out": timed_out, "model_loaded": load is not None,
               "model_load_ms": (load or {}).get("ms", np.nan), "decode_ms": (dec or {}).get("ms", np.nan),
               "chunking_ms": (chk or {}).get("ms", np.nan), "total_ms": (tot or {}).get("ms", np.nan)}
        if len(ch) > WARMUP_CHUNKS:
            steady = ch.sort_values("index").iloc[WARMUP_CHUNKS:]
            for s in STAGES:
                q1, med, q3 = np.percentile(steady[s], [25, 50, 75])
                row[f"{s}_median"], row[f"{s}_q1"], row[f"{s}_q3"] = med, q1, q3
        audio_s = ch["trueDurationMs"].sum() / 1000 if len(ch) else np.nan
        row["audio_s"] = audio_s
        row["real_time_factor"] = row["total_ms"] / 1000 / audio_s if audio_s == audio_s and audio_s > 0 else np.nan
        row["vmhwm_kb"] = read_float(DEVICE / f"{r}.vmhwm_kb.txt")
        mem = DEVICE / f"{r}.meminfo.csv"
        row["max_pss_kb"] = pd.read_csv(mem)["total_pss_kb"].max() if mem.exists() else np.nan
        rows.append(row)
        chunk_out[r] = ch.set_index("index")["embeddingStd"] if len(ch) else pd.Series(dtype=float)
    cost = pd.DataFrame(rows)
    for s in STAGES:
        for suf in ("_median", "_q1", "_q3"):
            if s + suf not in cost:
                cost[s + suf] = np.nan
    cpu = cost[(cost.delegate == "cpu") & ~cost.noop & ~cost.run.str.startswith("smoke") & cost.inferenceMs_median.notna()]
    cpu_med = cpu["inferenceMs_median"].median() if len(cpu) else np.nan
    verdicts = []
    for r in cost.itertuples():
        if r.delegate == "cpu" or r.noop:
            verdicts.append("")
        elif r.failed:
            verdicts.append("failed")
        elif r.timed_out and not r.model_loaded:
            verdicts.append("failed: model did not load before the run timeout")
        elif cpu_med != cpu_med or r.inferenceMs_median != r.inferenceMs_median:
            verdicts.append("no cpu baseline")
        else:
            agree = np.nan
            base = pd.concat([chunk_out[c] for c in cpu.run], axis=1).median(axis=1)
            j = chunk_out[r.run].to_frame("d").join(base.rename("b"), how="inner").dropna()
            if len(j):
                agree = (j.d - j.b).abs().median()
            speedup = cpu_med / r.inferenceMs_median
            outputs = "agree" if agree == agree and agree < 0.005 else "unchecked" if agree != agree else "differ"
            verdicts.append(("wins" if speedup >= 1.5 and outputs != "differ" else "no gain") + f" (speedup {speedup:.2f}x, outputs {outputs})")
    cost["delegate_verdict"] = verdicts
    lines = [
        f"Rules: stage statistics exclude the first {WARMUP_CHUNKS} chunks. Real-time factor = total ms / audio duration of processed chunks. "
        "Delegate verdict: \"wins\" if median inferenceMs is at least 1.5x faster than the cpu runs (median of cpu run medians) "
        "and outputs agree (median abs embeddingStd diff vs cpu < 0.005, the E9 bound; cosine is not logged on device), else \"no gain\"; \"failed\" if eval_delegate_failed was logged or the model never loaded before the run timeout (delegate then taken from the guard audit log). No-op runs (label contains noop) get no verdict.",
    ]
    for r in cost.itertuples():
        inf = f"inferenceMs median {r.inferenceMs_median:.0f}" if r.inferenceMs_median == r.inferenceMs_median else "no steady-state chunks"
        lines.append(f"- {r.run} (delegate {r.delegate}): {inf}; RTF {r.real_time_factor:.2f}; VmHWM {r.vmhwm_kb} kB; max PSS {r.max_pss_kb} kB. {r.delegate_verdict}")
    return cost, lines


def main():
    partial = parse_args("E1, E9, E8 fidelity, parity and device cost")
    df = load_chunks(partial)
    print("PARTIAL" if partial else "FULL", df.window_id.nunique(), "windows")
    e1_df, e1_lines = e1(df, partial)
    write_csv(e1_df, "e1_fidelity.csv", partial)
    runs = device_runs()
    e9_df, e9_lines = e9(df, runs)
    if e9_df is not None:
        write_csv(e9_df, "e9_parity.csv", partial)
    e8_df, e8_lines = e8(runs)
    if e8_df is not None:
        write_csv(e8_df, "device_cost.csv", partial)
    md = ["## E1 INT8 fidelity", ""] + e1_lines + ["", "## E9 app vs Python parity", ""] + e9_lines + ["", "## E8 device cost", ""] + e8_lines
    write_md("05_fidelity_parity_summary.md", "05 Fidelity and parity", window_line(df, partial), md, partial)


if __name__ == "__main__":
    main()
