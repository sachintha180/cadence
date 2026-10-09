import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import (  # noqa: E402
    RESULTS,
    ROOT,
    boot_ci,
    ci_str,
    load_chunks,
    parse_args,
    window_line,
    write_csv,
    write_md,
)
from lib.pcm import FRAME_SIZE, MIN_SILENCE_THRESHOLD, SAMPLE_RATE, pcm_indicators  # noqa: E402

SPEECH_P = 0.5
MIN_PAUSE = 8
IOU = 0.5
DEFAULT = (2.5, 8, 10)
MULTS = [1.5, 2, 2.5, 3, 4]
MINS = [8, 10, 12, 15, 20]
PCTS = [5, 10, 20]
FRAME_S = FRAME_SIZE / SAMPLE_RATE
CHUNK_S = 10.0
LABELS = ROOT / "research/labels"
STAT_NAMES = ["accuracy", "f1", "kappa", "pause_f1", "pause_count_ratio", "chunk_split_pause_diff"]


def counts(pred, ref):
    pred, ref = np.asarray(pred, bool), np.asarray(ref, bool)
    return np.array(
        [(pred & ref).sum(), (pred & ~ref).sum(), (~pred & ref).sum(), (~pred & ~ref).sum()], float
    )


def frame_stats(c):
    tp, fp, fn, tn = c
    n = c.sum()
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else np.nan
    pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / n**2 if n else np.nan
    po = (tp + tn) / n if n else np.nan
    kappa = (po - pe) / (1 - pe) if n and pe != 1 else np.nan
    return po, f1, kappa


def runs(nonspeech, k):
    d = np.diff(np.concatenate(([0], np.asarray(nonspeech, np.int8), [0])))
    s, e = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    keep = (e - s) >= k
    return list(zip(s[keep].tolist(), e[keep].tolist()))


def match_tp(a, b):
    cand = []
    for i, (s1, e1) in enumerate(a):
        for j, (s2, e2) in enumerate(b):
            inter = min(e1, e2) - max(s1, s2)
            if inter > 0:
                iou = inter / ((e1 - s1) + (e2 - s2) - inter)
                if iou >= IOU:
                    cand.append((-iou, i, j))
    cand.sort()
    ua, ub, tp = set(), set(), 0
    for _, i, j in cand:
        if i not in ua and j not in ub:
            ua.add(i)
            ub.add(j)
            tp += 1
    return tp


def pause_counts(app_runs, ref_runs):
    tp = match_tp(app_runs, ref_runs)
    return np.array([tp, len(app_runs) - tp, len(ref_runs) - tp, len(app_runs), len(ref_runs)], float)


def f1_from(tp, fp, fn):
    return 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else np.nan


def unit_stats(units):
    u = np.sum(units, axis=0)
    po, f1, kappa = frame_stats(u[:4])
    ptp, pfp, pfn, n_app, n_ref, n_whole = u[4:]
    return np.array(
        [po, f1, kappa, f1_from(ptp, pfp, pfn), n_app / n_ref if n_ref else np.nan, n_ref - n_whole]
    )


def load_window_chunks(wid, sub):
    z = np.load(RESULTS / "frames" / f"{wid}.npz")
    assert {"frame_rms", "gate_speech", "chunk_index", "silero_prob"} <= set(z.files), wid
    ci = z["chunk_index"]
    assert len(z["silero_prob"]) == len(ci) == len(z["frame_rms"]) == len(z["gate_speech"]), wid
    idx = np.arange(len(ci))
    by = {int(ci[p[0]]): p for p in np.split(idx, np.flatnonzero(np.diff(ci, prepend=-1))[1:])}
    out = []
    for r in sub.itertuples():
        p = by[r.chunk_index]
        assert len(p) == r.frame_count, (wid, r.chunk_index)
        out.append(
            {
                "k": r.chunk_index,
                "rms": z["frame_rms"][p].astype(np.float64),
                "gate": z["gate_speech"][p],
                "sil": z["silero_prob"][p] >= SPEECH_P,
                "pause_count": r.pause_count,
            }
        )
    return out


def e2_unit(ch):
    fc = counts(np.concatenate([c["gate"] for c in ch]), np.concatenate([c["sil"] for c in ch]))
    pc = np.zeros(5)
    for c in ch:
        app = runs(~c["gate"], MIN_PAUSE)
        assert len(app) == c["pause_count"], "gate/pause_count mismatch with chunks.csv"
        pc += pause_counts(app, runs(~c["sil"], MIN_PAUSE))
    whole = len(runs(~np.concatenate([c["sil"] for c in ch]), MIN_PAUSE))
    return np.concatenate([fc, pc, [whole]])


def kappa_verdict(k):
    return "substantial" if k >= 0.6 else "moderate" if k >= 0.4 else "weak"


def read_labels(path):
    iv = []
    for line in path.read_text(encoding="utf8").splitlines():
        if not line.strip() or line.startswith("\\"):
            continue
        a, b, lab = line.split("\t")[:3]
        if lab.strip() == "s":
            iv.append((float(a), float(b)))
    return iv


def e3(wins, partial):
    seg = pd.read_csv(ROOT / "research/corpus/label_segments.csv")
    files = {r.window_id: sorted(p for p in LABELS.glob(f"{r.window_id}*.txt") if not p.stem.endswith("-context"))
             for r in seg.itertuples()} if LABELS.exists() else {}
    found = {w: f for w, f in files.items() if f}
    if not found:
        return None, ["E3 pending: no hand labels"]
    assert len(found) == len(seg), f"hand labels found for {sorted(found)} but label_segments.csv lists {sorted(seg.window_id)}"
    rows = []
    for r in seg.itertuples():
        assert len(found[r.window_id]) == 1, found[r.window_id]
        if r.window_id not in wins:
            assert partial, f"{r.window_id} frames missing"
            continue
        ch = wins[r.window_id]
        t = np.concatenate([CHUNK_S * c["k"] + FRAME_S * np.arange(len(c["gate"])) + FRAME_S / 2 for c in ch])
        sel = (t >= r.offset_in_window_s) & (t < r.offset_in_window_s + r.length_s)
        assert sel.sum() >= 0.95 * r.length_s / FRAME_S, (r.window_id, int(sel.sum()))
        rel = t[sel] - r.offset_in_window_s
        human = np.zeros(len(rel), bool)
        for a, b in read_labels(found[r.window_id][0]):
            human |= (rel >= a) & (rel < b)
        sil = np.concatenate([c["sil"] for c in ch])[sel]
        gate = np.concatenate([c["gate"] for c in ch])[sel]
        rows.append({"window_id": r.window_id, "lesson_type": r.lesson_type, "n_frames": int(sel.sum()),
                     "human_speech_frac": human.mean(), "cs": counts(sil, human), "cg": counts(gate, human)})
    if not rows:
        return None, ["E3 pending: no hand-labelled window has frames yet"]
    out = []
    for r in rows:
        for ref, c in (("silero", r["cs"]), ("gate", r["cg"])):
            a, f, k = frame_stats(c)
            out.append({"window_id": r["window_id"], "lesson_type": r["lesson_type"], "predictor": ref, "n_frames": r["n_frames"],
                        "human_speech_frac": r["human_speech_frac"], "accuracy": a, "f1": f, "kappa": k})
    for ref, key in (("silero", "cs"), ("gate", "cg")):
        a, f, k = frame_stats(sum(r[key] for r in rows))
        out.append({"window_id": "POOLED", "lesson_type": "", "predictor": ref, "n_frames": sum(r["n_frames"] for r in rows),
                    "human_speech_frac": np.nan, "accuracy": a, "f1": f, "kappa": k})
    df = pd.DataFrame(out)
    k = df[(df.window_id == "POOLED") & (df.predictor == "silero")]["kappa"].iloc[0]
    verdict = "usable as reference" if k >= 0.7 else "not usable; report E2 against hand labels only"
    kg = df[(df.window_id == "POOLED") & (df.predictor == "gate")]["kappa"].iloc[0]
    lines = [
        "Rule: Silero kappa vs human >= 0.7 -> \"usable as reference\", else \"not usable; report E2 against hand labels only\".",
        f"Segments: {len(rows)} (pooled frames {df[df.window_id == 'POOLED'].n_frames.iloc[0]}). No CI (3 segments).",
        f"Measured: Silero vs human kappa {k:.3f}. Gate vs human kappa {kg:.3f}.",
        f"Verdict: {verdict}",
    ]
    return df, lines


def gain_path(g, variants):
    for tag in dict.fromkeys([f"{g}", f"{g:g}"]):
        for sfx in variants:
            p = RESULTS / f"chunks_gain{tag}{sfx}.csv"
            if p.exists():
                return p.name
    return None


def e5(base, partial):
    keys = ["window_id", "chunk_index"]
    pcols = keys + ["speech_ratio", "pause_count", "silence_threshold"]
    allrows, lines, ok, any_found = [], [], True, False
    for g in (0.5, 2.0):
        name = gain_path(g, ("_pcmonly", "", "_nofloat"))
        if name is None:
            lines.append(f"Gain {g}: file chunks_gain{g}.csv not found.")
            continue
        any_found = True
        gdf = load_chunks(partial, name)
        m = base[pcols].merge(gdf[pcols], on=keys, suffixes=("", "_g"))
        assert len(m) > 0 and (partial or len(m) == len(base)), (name, len(m), len(base))
        m["gain"] = g
        m["abs_sr_change"] = (m.speech_ratio_g - m.speech_ratio).abs()
        m["same_pause_count"] = m.pause_count == m.pause_count_g
        m["floor_binds"] = (m.silence_threshold <= MIN_SILENCE_THRESHOLD) | (m.silence_threshold_g <= MIN_SILENCE_THRESHOLD)
        allrows.append(m)
        nb = m[~m.floor_binds]
        max_sr = m.abs_sr_change.max()
        frac = m.same_pause_count.mean()
        frac_nb = nb.same_pause_count.mean() if len(nb) else np.nan
        this_ok = bool(max_sr < 0.01 and (len(nb) == 0 or nb.same_pause_count.all()))
        ok &= this_ok
        lines.append(
            f"Gain {g} ({name}): chunks {len(m)}. Max abs speech ratio change {max_sr:.5f}. "
            f"Chunks with identical pause count {frac:.4f} (non-binding chunks {frac_nb:.4f}, n={len(nb)}). "
            f"Chunks where the 0.001 floor binds at either gain (excluded from the pause rule): {int(m.floor_binds.sum())}; "
            f"at the original gain: {int((m.silence_threshold <= MIN_SILENCE_THRESHOLD).sum())}; "
            f"at gain {g}: {int((m.silence_threshold_g <= MIN_SILENCE_THRESHOLD).sum())}."
        )
        ename = gain_path(g, ("", "_nofloat"))
        if ename:
            e = load_chunks(partial, ename, expect_windows=["w01", "w02", "w03"])
            if "emb_std_int8_500" in e.columns:
                sel = base[base.window_id.isin(["w01", "w02", "w03"])][keys + ["emb_std_int8_500"]].merge(
                    e[keys + ["emb_std_int8_500"]], on=keys, suffixes=("", "_g")
                )
                if len(sel):
                    rel = ((sel.emb_std_int8_500_g - sel.emb_std_int8_500).abs() / sel.emb_std_int8_500)
                    lines.append(f"Gain {g} relative embedding_std change, w01-w03 (n={len(sel)}): median {rel.median():.4f}, max {rel.max():.4f}.")
    if not any_found:
        return None, ["E5 PCM pending: no chunks_gain*.csv files"]
    head = [
        "Rule: \"invariant\" if speech ratio change < 0.01 (all chunks, max) and pause counts identical on all chunks where the 0.001 floor does not bind.",
    ]
    lines = head + lines + [f"Verdict: {'invariant' if ok else 'not invariant'}"]
    return pd.concat(allrows, ignore_index=True), lines


def e6(wins):
    chunks = [c for ch in wins.values() for c in ch]
    sil = np.concatenate([c["sil"] for c in chunks])
    ref_runs = {k: [runs(~c["sil"], k) for c in chunks] for k in MINS}
    rows = []
    for mult in MULTS:
        for pct in PCTS:
            speech = [pcm_indicators(c["rms"], mult, pct / 100, MIN_PAUSE)[1] for c in chunks]
            fa = frame_stats(counts(np.concatenate(speech), sil))
            for k in MINS:
                pc = np.zeros(5)
                for s, rr in zip(speech, ref_runs[k]):
                    pc += pause_counts(runs(~s, k), rr)
                rows.append({"multiplier": mult, "min_pause_frames": k, "percentile": pct, "frame_f1": fa[1],
                             "frame_kappa": fa[2], "pause_f1": f1_from(*pc[:3]), "n_pause_app": int(pc[3]), "n_pause_ref": int(pc[4])})
    grid = pd.DataFrame(rows)
    d = grid[(grid.multiplier == DEFAULT[0]) & (grid.min_pause_frames == DEFAULT[1]) & (grid.percentile == DEFAULT[2])].iloc[0]
    bf, bp = grid.loc[grid.frame_f1.idxmax()], grid.loc[grid.pause_f1.idxmax()]
    adequate = d.frame_f1 >= bf.frame_f1 - 0.05 and d.pause_f1 >= bp.pause_f1 - 0.05
    desc = lambda r: f"multiplier {r.multiplier}, min pause {int(r.min_pause_frames)}, percentile {int(r.percentile)}"  # noqa: E731
    lines = [
        "Rule: defaults (2.5, 8, 10) \"adequate\" if within 0.05 F1 of the best cell on both metrics (best taken per metric); else report the best cell. Reference pauses use the same min pause frames as the cell.",
        f"Default cell: frame F1 {d.frame_f1:.3f}, pause F1 {d.pause_f1:.3f}.",
        f"Best frame F1: {bf.frame_f1:.3f} at {desc(bf)}.",
        f"Best pause F1: {bp.pause_f1:.3f} at {desc(bp)}.",
        f"Verdict: {'adequate' if adequate else 'not adequate; best cells reported above'}",
    ]
    default_chk = grid[(grid.multiplier == 2.5) & (grid.percentile == 10) & (grid.min_pause_frames == 8)]
    assert len(default_chk) == 1
    return grid, lines


def main():
    partial = parse_args("E2, E3, E5, E6 VAD agreement")
    df = load_chunks(partial)
    print("PARTIAL" if partial else "FULL", df.window_id.nunique(), "windows")
    wins = {w: load_window_chunks(w, g) for w, g in df.groupby("window_id")}
    assert all(len(v) > 0 for v in wins.values())

    ids = sorted(wins)
    units = [e2_unit(wins[w]) for w in ids]
    rows = []
    for w, u in zip(ids, units):
        rows.append({"window_id": w, **dict(zip(STAT_NAMES, unit_stats([u])))})
    pooled = unit_stats(units)
    lo, hi = boot_ci(units, unit_stats)
    prow = {"window_id": "POOLED"}
    for i, n in enumerate(STAT_NAMES):
        prow[n], prow[n + "_lo"], prow[n + "_hi"] = pooled[i], lo[i], hi[i]
    e2 = pd.DataFrame(rows + [prow])
    write_csv(e2, "e2_vad_agreement.csv", partial)

    u = np.sum(units, axis=0)
    e2_lines = [
        "Rules: kappa >= 0.6 \"substantial\", 0.4 to 0.6 \"moderate\", below 0.4 \"weak\". Pause F1 (IoU >= 0.5, greedy one-to-one) >= 0.7 \"acceptable\", else \"not acceptable\".",
        f"Frame level, gate vs Silero (prob >= {SPEECH_P}), pooled frames {int(u[:4].sum())}:",
        f"- Accuracy {ci_str(pooled[0], lo[0], hi[0])}",
        f"- F1 (speech positive) {ci_str(pooled[1], lo[1], hi[1])}",
        f"- Cohen's kappa {ci_str(pooled[2], lo[2], hi[2])}",
        f"Verdict (frame): {kappa_verdict(pooled[2])}",
        f"Pause events (silent runs >= {MIN_PAUSE} frames per chunk): app {int(u[7])}, Silero {int(u[8])}.",
        f"- Pause F1 {ci_str(pooled[3], lo[3], hi[3])}",
        f"- Pause-count ratio app/Silero {ci_str(pooled[4], lo[4], hi[4])}",
        f"Verdict (pause): {'acceptable' if pooled[3] >= 0.7 else 'not acceptable'}",
        f"Boundary artefact: Silero pauses {int(u[8])} with chunk splitting vs {int(u[9])} over whole windows; difference {ci_str(pooled[5], lo[5], hi[5], 1)}. Whole-window runs concatenate frames across chunks, so each chunk end keeps a half-length frame.",
    ]

    e3_df, e3_lines = e3(wins, partial)
    if e3_df is not None:
        write_csv(e3_df, "e3_hand_labels.csv", partial)

    e5_df, e5_lines = e5(df, partial)
    if e5_df is not None:
        write_csv(e5_df, "e5_gain_invariance.csv", partial)

    grid, e6_lines = e6(wins)
    write_csv(grid, "e6_sweep_grid.csv", partial)

    md = ["## E2 frame and pause agreement", ""] + e2_lines + ["", "## E3 hand-label check", ""] + e3_lines
    md += ["", "## E5 gain invariance (PCM)", ""] + e5_lines + ["", "## E6 threshold sweep", ""] + e6_lines
    write_md("04_vad_agreement_summary.md", "04 VAD agreement", window_line(df, partial), md, partial)


if __name__ == "__main__":
    main()
