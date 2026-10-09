import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import RESULTS, ROOT, load_chunks, parse_args, window_line, write_md  # noqa: E402

FIGS = ROOT / "research/figures"
DEVICE = RESULTS / "device"
DEFAULT = (2.5, 8)
STAGES = [("inferenceMs", "Encoder inference"), ("pcmIndicatorsMs", "PCM indicators"), ("embeddingStdMs", "Acoustic variability"), ("dbWriteMs", "Database write")]
HATCH = ["", "///", "...", "xxx"]
GREYS = ["0.25", "0.5", "0.75", "0.95"]

plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
                     "legend.fontsize": 7, "font.family": "serif", "pdf.fonttype": 42})


def save(fig, name, partial):
    if partial:
        fig.text(0.99, 0.99, "PARTIAL", ha="right", va="top", fontsize=6, color="0.4")
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIGS / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    print("wrote", FIGS / f"{name}.png")
    return name


def fig2a(partial):
    grid = pd.read_csv(RESULTS / "e6_sweep_grid.csv")
    g = grid[grid.percentile == 10].pivot(index="min_pause_frames", columns="multiplier", values="frame_f1").sort_index()
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    im = ax.imshow(g.values, cmap="Greys", origin="lower", aspect="auto", vmin=min(0.0, g.values.min()), vmax=1.0)
    ax.set_xticks(range(len(g.columns)), [f"{c:g}" for c in g.columns])
    ax.set_yticks(range(len(g.index)), [str(i) for i in g.index])
    for (r, c), v in np.ndenumerate(g.values):
        ax.text(c, r, f"{v:.2f}", ha="center", va="center", fontsize=6, color="white" if v > 0.6 else "black")
    ax.add_patch(Rectangle((list(g.columns).index(DEFAULT[0]) - 0.5, list(g.index).index(DEFAULT[1]) - 0.5), 1, 1,
                           fill=False, ec="black", lw=1.8))
    ax.set_xlabel("Threshold multiplier (x noise floor)")
    ax.set_ylabel("Minimum pause length (frames of 32 ms)")
    fig.colorbar(im, ax=ax, label="Frame F1 vs Silero (unitless)")
    return save(fig, "fig2a_threshold_heatmap", partial)


def fig2b(df, partial):
    d = df.dropna(subset=["f0_semitone_std"])
    (FIGS / "data").mkdir(parents=True, exist_ok=True)
    d[["f0_semitone_std", "emb_std_int8_500", "silero_speech_ratio"]].to_csv(FIGS / "data/fig2_points.csv", index=False)
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    sc = ax.scatter(d.f0_semitone_std, d.emb_std_int8_500, c=d.silero_speech_ratio, cmap="viridis", s=5, alpha=0.7, linewidths=0)
    ax.set_xlabel("F0 standard deviation (semitones)")
    ax.set_ylabel("Embedding standard deviation (unitless)")
    fig.colorbar(sc, ax=ax, label="Silero speech ratio (fraction of frames)")
    return save(fig, "fig2b_embedding_vs_f0", partial)


def fig3(partial):
    cost = RESULTS / "device_cost.csv"
    if not cost.exists():
        return []
    c = pd.read_csv(cost)
    cpu = c[(c.delegate == "cpu") & ~c.noop & ~c.run.str.startswith("smoke") & c.inferenceMs_median.notna()]
    if not len(cpu):
        return []
    labels = [label for _, label in STAGES][::-1]
    vals = [cpu[col + "_median"].median() for col, _ in STAGES][::-1]
    (FIGS / "data").mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"stage": labels, "median_ms": vals}).to_csv(FIGS / "data/fig3_stage_medians.csv", index=False)
    fig, ax = plt.subplots(figsize=(3.5, 1.5))
    ax.barh(range(len(vals)), vals, color="0.5", edgecolor="black", linewidth=0.4)
    for k, v in enumerate(vals):
        ax.text(v * 1.15, k, f"{v:,.0f} ms", va="center", fontsize=7)
    ax.set_yticks(range(len(vals)), labels)
    ax.set_xscale("log")
    ax.set_xlim(5, 6e5)
    ax.set_xlabel(f"Median time per 10 s chunk (ms, log scale; {len(cpu)} CPU runs)")
    fig.tight_layout()
    return [save(fig, "fig3_stage_costs", partial)]


def main():
    partial = parse_args("Paper figures")
    df = load_chunks(partial)
    print("PARTIAL" if partial else "FULL", df.window_id.nunique(), "windows")
    assert (RESULTS / "e6_sweep_grid.csv").exists(), "run 04_vad_agreement.py first"
    made = [fig2a(partial), fig2b(df, partial)] + fig3(partial)
    lines = [f"- {n}.png and {n}.pdf" for n in made]
    if len(made) == 2:
        lines.append("Fig 3 skipped: no device data (device_cost.csv or meminfo files).")
    write_md("07_figures_summary.md", "07 Figures", window_line(df, partial), lines, partial)


if __name__ == "__main__":
    main()
