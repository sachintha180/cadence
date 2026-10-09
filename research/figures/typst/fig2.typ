#import "@preview/lilaq:0.6.0" as lq
#import "style.typ": *
#show: setup

#let rows = csv("../data/fig2_points.csv").slice(1)
#let x = rows.map(r => float(r.at(0)))
#let y = rows.map(r => float(r.at(1)))
#let c = rows.map(r => float(r.at(2)))

#let sc = lq.scatter(x, y, color: c, map: color.map.viridis, size: 4pt, alpha: 70%, stroke: none)
#grid(columns: 2, column-gutter: 4pt,
  lq.diagram(width: col-w - 62pt, height: 1.9in,
    xlabel: [F0 standard deviation (semitones)],
    ylabel: [Embedding standard deviation],
    sc),
  lq.colorbar(sc, label: [Silero speech ratio], height: 1.9in),
)
