#import "@preview/lilaq:0.6.0" as lq
#import "style.typ": *
#show: setup

#let rows = csv("../data/fig3_stage_medians.csv").slice(1)
#let names = rows.map(r => r.at(0))
#let vals = rows.map(r => float(r.at(1)))
#let fmt(v) = {
  let s = str(calc.round(v))
  if s.len() > 3 { s.slice(0, -3) + "," + s.slice(-3) } else { s }
}

#lq.diagram(
  width: col-w - 80pt, height: 1.1in,
  xscale: "log", xlim: (5, 3e5),
  xaxis: (ticks: (10, 100, 1000, 10000).map(v => (v, [#fmt(v)])), subticks: none),
  yaxis: (ticks: names.enumerate().map(((i, s)) => (i, s)), subticks: none),
  xlabel: [Median time per 10 s chunk (ms, log scale)],
  lq.hbar(vals, range(vals.len()), base: 5, fill: luma(60%), stroke: stroke, width: 0.6),
  ..vals.enumerate().map(((i, v)) => lq.place(v * 1.12, i, [#fmt(v) ms], align: left + horizon)),
)
