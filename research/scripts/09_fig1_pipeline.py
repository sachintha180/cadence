from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parents[1] / "figures"
W, H = 7.16, 1.9
plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans"})

fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")


def box(x, y, w, h, text, fs=7):
    ax.add_patch(Rectangle((x, y), w, h, fc="white", ec="black", lw=0.8))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, linespacing=1.15)
    return x, y, w, h


def arrow(x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", lw=0.8, color="black", shrinkA=0, shrinkB=0, mutation_scale=7))


MID, BH, G = 0.72, 0.62, 0.1
x = 0.03
b1 = box(x, MID - BH / 2, 0.58, BH, "Audio file\n(recording\nor import)")
x += 0.58 + G
b2 = box(x, MID - BH / 2, 0.6, BH, "Decode and\nresample\n(16 kHz\nmono)")
x += 0.6 + G
b3 = box(x, MID - BH / 2, 0.85, BH, "Chunk\n(10 s, 160,000\nsamples, last\nchunk zero-\npadded)", fs=6.5)
arrow(b1[0] + b1[2], MID, b2[0], MID)
arrow(b2[0] + b2[2], MID, b3[0], MID)

cx = b3[0] + b3[2] + G
cw = 2.63
cy, ch = 0.08, 1.3
ax.add_patch(Rectangle((cx, cy), cw, ch, fc="none", ec="black", lw=0.8, ls=(0, (4, 3))))
ax.text(cx + 0.06, cy + ch - 0.04, "per chunk", ha="left", va="top", fontsize=8, style="italic")
arrow(b3[0] + b3[2], MID, cx, MID)

by, bh = 0.25, 0.5
box(cx + 0.08, 0.84, cw - 0.16, 0.3, "PCM indicators (frame RMS, adaptive\nthreshold, pauses, speech ratio)", fs=6.5)
ex = box(cx + 0.08, by, 0.85, bh, "wav2vec 2.0\nencoder,\nINT8 TFLite")
em = box(cx + 0.08 + 0.85 + G, by, 0.72, bh, "500 x 768\nembedding")
di = box(cx + 0.08 + 0.85 + G + 0.72 + G, by, 0.7, bh, "Dispersion")
arrow(ex[0] + ex[2], by + bh / 2, em[0], by + bh / 2)
arrow(em[0] + em[2], by + bh / 2, di[0], by + bh / 2)
ax.text(em[0] + em[2] / 2, by - 0.04, "embedding discarded", ha="center", va="top", fontsize=6.5, style="italic")

x = cx + cw + G
sq = box(x, MID - BH / 2, 0.55, BH, "SQLite\n(chunk\nscalars)")
ag = box(x + 0.55 + G, MID - BH / 2, 0.75, BH, "Session\naggregates\n(chunks\n>= 8 s)")
rs = box(x + 0.55 + G + 0.75 + G, MID - BH / 2, 0.5, BH, "Results\nscreen")
arrow(cx + cw, MID, sq[0], MID)
arrow(sq[0] + sq[2], MID, ag[0], MID)
arrow(ag[0] + ag[2], MID, rs[0], MID)

bx0, bx1 = 0.03, rs[0] + rs[2]
ax.plot([bx0, bx0, bx1, bx1], [1.5, 1.58, 1.58, 1.5], color="black", lw=0.8)
ax.text((bx0 + bx1) / 2, 1.62, "On device, no network", ha="center", va="bottom", fontsize=8)

fig.savefig(OUT / "fig1_pipeline.png", dpi=300)
fig.savefig(OUT / "fig1_pipeline.pdf")
