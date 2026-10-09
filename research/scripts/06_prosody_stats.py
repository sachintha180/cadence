import os
import sys
from pathlib import Path

# Multithreaded BLAS on tiny matrices is 50x slower inside the 1,000-resample bootstrap.
for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import mannwhitneyu, rankdata  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import boot_ci, ci_str, holm, load_chunks, parse_args, window_line, write_csv, write_md  # noqa: E402

COLS = ["emb_std_int8_500", "f0_semitone_std", "f0_voiced_fraction", "silero_speech_ratio", "speech_ratio", "mean_rms"]
NAMES = [
    "spearman_f0_semitone_std",
    "spearman_voiced_fraction",
    "spearman_silero_speech_ratio",
    "spearman_gate_speech_ratio",
    "spearman_mean_rms",
    "partial_spearman_f0_given_silero_rms",
    "partial_spearman_f0_given_gate_rms",
]
MIN_VF = 0.2


def spearman(a, b):
    if len(a) < 3:
        return np.nan
    return np.corrcoef(rankdata(a), rankdata(b))[0, 1]


def partial_spearman(y, x, covs):
    if len(y) < 5:
        return np.nan
    z = np.column_stack([np.ones(len(y))] + [rankdata(c) for c in covs])

    def resid(v):
        r = rankdata(v)
        return r - z @ np.linalg.lstsq(z, r, rcond=None)[0]

    return np.corrcoef(resid(y), resid(x))[0, 1]


def e4_stat(arrs, min_vf=None):
    x = np.vstack(arrs)
    if min_vf is not None:
        x = x[x[:, 2] >= min_vf]
    emb, f0, vf, sil, gate, rms = x.T
    ok = ~np.isnan(f0)
    return np.array(
        [
            spearman(emb[ok], f0[ok]),
            spearman(emb, vf),
            spearman(emb, sil),
            spearman(emb, gate),
            spearman(emb, rms),
            partial_spearman(emb[ok], f0[ok], [sil[ok], rms[ok]]),
            partial_spearman(emb[ok], f0[ok], [gate[ok], rms[ok]]),
        ]
    )


def cliffs_delta(x, y):
    u = mannwhitneyu(x, y, alternative="two-sided").statistic
    return 2 * u / (len(x) * len(y)) - 1


def e4(df):
    units = [g[COLS].to_numpy(float) for _, g in df.groupby("window_id")]
    out, res = [], {}
    for label, mv in (("all", None), (f"voiced_fraction>={MIN_VF}", MIN_VF)):
        stat = lambda us, mv=mv: e4_stat(us, mv)  # noqa: E731
        v, (lo, hi) = stat(units), boot_ci(units, stat)
        n = int((np.vstack(units)[:, 2] >= (mv or 0)).sum())
        res[label] = (v, lo, hi, n)
        for i, name in enumerate(NAMES):
            out.append({"subset": label, "statistic": name, "value": v[i], "ci_lo": lo[i], "ci_hi": hi[i], "n_chunks": n})
    v, lo, hi, n = res["all"]
    tracks = v[5] >= 0.3 and lo[5] > 0
    lines = [
        "Rule: \"tracks pitch variability\" if partial Spearman rho >= 0.3 and its CI excludes 0; else \"negative finding: does not track pitch variability beyond speech activity and loudness\".",
        f"Chunks: {n}; chunks with defined F0 semitone std: {int(df.f0_semitone_std.notna().sum())}. Spearman rho of embedding_std (INT8, 500 rows):",
    ]
    for i, name in enumerate(NAMES[:5]):
        lines.append(f"- {name.replace('spearman_', '')}: {ci_str(v[i], lo[i], hi[i])}")
    lines.append(f"- Partial Spearman with F0 semitone std, controlling for Silero speech ratio and mean RMS: {ci_str(v[5], lo[5], hi[5])}")
    lines.append(f"- Sensitivity, controlling for the app's gate speech ratio and mean RMS instead: {ci_str(v[6], lo[6], hi[6])}")
    sv, slo, shi, sn = res[f"voiced_fraction>={MIN_VF}"]
    lines.append(
        f"Sensitivity, voiced fraction >= {MIN_VF} (n={sn}): partial rho {ci_str(sv[5], slo[5], shi[5])}; "
        f"rho with F0 semitone std {ci_str(sv[0], slo[0], shi[0])}."
    )
    lines.append(
        "Verdict: "
        + ("tracks pitch variability" if tracks else "negative finding: does not track pitch variability beyond speech activity and loudness")
    )
    return pd.DataFrame(out), lines


def e7(df, partial):
    g = df.groupby("window_id")
    w = pd.DataFrame(
        {
            "lesson_type": g.lesson_type.first(),
            "embedding_std": g.emb_std_int8_500.mean(),
            "f0_semitone_std": g.f0_semitone_std.mean(),
            "silero_speech_ratio": g.silero_speech_ratio.mean(),
            "pauses_per_minute": g.pause_count.sum() / (g.true_duration_ms.sum() / 60000),
        }
    )
    assert w.drop(columns="lesson_type").notna().all().all(), "window mean is NaN"
    th, pr = w[w.lesson_type == "Theory"], w[w.lesson_type == "Practical"]
    if len(th) == 0 or len(pr) == 0:
        assert partial, "both lesson types required"
        return w.reset_index(), None, ["E7 skipped: partial data lacks one lesson type (Mann-Whitney needs both)."]
    assert partial or (len(th) == 15 and len(pr) == 15), (len(th), len(pr))
    measures = ["embedding_std", "f0_semitone_std", "silero_speech_ratio", "pauses_per_minute"]
    rows = []
    for m in measures:
        r = mannwhitneyu(th[m], pr[m], alternative="two-sided")
        rows.append({"measure": m, "theory_mean": th[m].mean(), "practical_mean": pr[m].mean(), "U": r.statistic,
                     "p": r.pvalue, "cliffs_delta": cliffs_delta(th[m], pr[m]), "n_theory": len(th), "n_practical": len(pr)})
    res = pd.DataFrame(rows)
    res["p_holm"] = holm(res.p)
    res["verdict"] = np.where((res.p_holm < 0.05) & (res.cliffs_delta.abs() >= 0.33), "difference", "no supported difference")
    lines = [
        "Rule: \"difference\" only if Holm-corrected p < 0.05 (4 tests) and abs(Cliff's delta) >= 0.33, else \"no supported difference\". Delta is positive when Theory is higher.",
    ]
    for r in res.itertuples():
        lines.append(f"- {r.measure}: Theory mean {r.theory_mean:.4f}, Practical mean {r.practical_mean:.4f}, p {r.p:.4f}, Holm p {r.p_holm:.4f}, delta {r.cliffs_delta:.3f}. Verdict: {r.verdict}")
    return w.reset_index(), res, lines


def main():
    partial = parse_args("E4, E7 prosody statistics")
    df = load_chunks(partial)
    print("PARTIAL" if partial else "FULL", df.window_id.nunique(), "windows")
    assert df[COLS[0]].notna().all() and df[COLS[2:]].notna().all().all()
    assert df.f0_semitone_std.notna().sum() >= 5, "too few defined F0 semitone std values"
    e4_df, e4_lines = e4(df)
    write_csv(e4_df, "e4_prosody_correlations.csv", partial)
    w, e7_df, e7_lines = e7(df, partial)
    write_csv(w, "e7_window_means.csv", partial)
    if e7_df is not None:
        write_csv(e7_df, "e7_theory_vs_practical.csv", partial)
    md = ["## E4 embedding_std vs pitch variability", ""] + e4_lines + ["", "## E7 Theory vs Practical", ""] + e7_lines
    write_md("06_prosody_stats_summary.md", "06 Prosody statistics", window_line(df, partial), md, partial)


if __name__ == "__main__":
    main()
