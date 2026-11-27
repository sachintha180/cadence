#import "@preview/fletcher:0.5.8": diagram, node, edge
#import "poster_style.typ": *
#show: setup

#let box-node(pos, label, name) = node(pos,
  box(width: 3.1in, align(center, label)), name: name, fill: white, stroke: stroke,
  corner-radius: 10pt, inset: 12pt)
#let tag(label) = text(size: 22pt, fill: slate, label)
#let link(a, b, label, marks: "<|-|>") = edge(a, b, marks, label: tag(label), label-side: left, label-sep: 8pt)

#diagram(
  spacing: (170pt, 40pt),
  node-shape: rect,
  edge-stroke: 3pt + navy,
  mark-scale: 110%,
  box-node((0, 0), [*App's speech detector* \ #tag[amplitude gate]], <g>),
  box-node((1, 0), [*Silero VAD* \ #tag[trained neural detector]], <s>),
  box-node((2, 0), [*Hand labels* \ #tag[6 min, one annotator]], <h>),
  link(<g>, <s>, [30 windows]),
  link(<s>, <h>, [checks Silero]),
  box-node((0, 1), [*Acoustic variability* \ #tag[from wav2vec 2.0]], <v>),
  box-node((1, 1), [*Pitch variability* \ #tag[Praat F0]], <p>),
  link(<v>, <p>, [2,076 chunks]),
  box-node((0, 2), [*Phone app*], <app>),
  box-node((1, 2), [*Python version* \ #tag[used for the analyses]], <py>),
  link(<app>, <py>, [61 chunks]),
  box-node((0, 3), [*Galaxy A06 phone* \ #tag[4 GB class]], <ph>),
  box-node((1, 3), [*Time and memory* \ #tag[3 runs, 10 min]], <tm>),
  link(<ph>, <tm>, [measured], marks: "-|>"),
)
