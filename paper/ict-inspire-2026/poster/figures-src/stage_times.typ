#import "@preview/lilaq:0.6.0" as lq
#import "poster_style.typ": *
#show: setup

// Median time per 10 s chunk by stage, median of the three CPU runs
// (paper V.D; data from research/figures/data/fig3_stage_medians.csv).
#let rows = csv("../../../../research/figures/data/fig3_stage_medians.csv").slice(1)
#let names = rows.map(r => r.at(0))
#let vals = rows.map(r => float(r.at(1)))
#let fmt(v) = {
  let s = str(calc.round(v))
  if s.len() > 3 { s.slice(0, -3) + "," + s.slice(-3) } else { s }
}

#lq.diagram(
  width: 9.5in, height: 4.2in,
  xscale: "log", xlim: (5, 4e5),
  xaxis: (ticks: (10, 100, 1000, 10000).map(v => (v, [#fmt(v)])), subticks: none),
  yaxis: (ticks: names.enumerate().map(((i, s)) => (i, s)), subticks: none),
  xlabel: [Median time per 10 s chunk (ms, log scale)],
  lq.hbar(vals, range(vals.len()), base: 5,
    fill: vals.map(v => if v > 1000 { navy } else { slate-mid }), stroke: none, width: 0.6),
  ..vals.enumerate().map(((i, v)) => lq.place(v * 1.15, i, [#fmt(v) ms], align: left + horizon)),
)
