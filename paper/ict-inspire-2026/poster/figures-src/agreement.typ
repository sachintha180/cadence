#import "@preview/lilaq:0.6.0" as lq
#import "poster_style.typ": *
#show: setup

// Values from the paper: kappa 0.956 [0.953, 0.960] on all retained frames,
// 0.583 [0.567, 0.600] on frames above near silence; bands from Landis and Koch.
#let vals = (0.956, 0.583)
#let labels = ([All frames], [Frames above \ near silence])

#lq.diagram(
  width: 11in, height: 6in,
  ylim: (0, 1), xlim: (-0.6, 1.6),
  xaxis: (ticks: labels.enumerate().map(((i, s)) => (i, s)), subticks: none),
  ylabel: [Agreement (Cohen's kappa)],
  lq.rect(-0.6, 0.41, width: 2.2, height: 0.19, fill: slate-light, stroke: none),
  lq.rect(-0.6, 0.61, width: 2.2, height: 0.19, fill: slate-light.darken(6%), stroke: none),
  lq.rect(-0.6, 0.81, width: 2.2, height: 0.19, fill: slate-light.darken(12%), stroke: none),
  lq.place(1.58, 0.505, text(size: 20pt, fill: slate)[moderate], align: right + horizon),
  lq.place(1.58, 0.705, text(size: 20pt, fill: slate)[substantial], align: right + horizon),
  lq.place(1.58, 0.905, text(size: 20pt, fill: slate)[almost perfect], align: right + horizon),
  lq.bar((0, 1), vals, fill: (navy, slate), width: 0.5, stroke: none),
  ..vals.enumerate().map(((i, v)) => lq.place(i, v + 0.03, text(weight: "bold")[#v], align: bottom + center)),
)
