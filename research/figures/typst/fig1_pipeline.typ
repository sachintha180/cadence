#import "@preview/fletcher:0.5.8": diagram, node, edge
#import "style.typ": *
#show: setup

#let n(pos, label, name: none) = node(pos, align(center, label), name: name, inset: 2.5pt)
#let note(pos, label, name) = node(pos, text(style: "italic", size: 8pt, label), stroke: none, inset: 1pt, name: name)

#diagram(
  spacing: (14pt, 3pt),
  node-shape: rect,
  node-stroke: stroke,
  edge-stroke: stroke,
  mark-scale: 70%,
  n((0, 0.58), [Audio file \ (recording \ or import)], name: <a>),
  n((1, 0.58), [Decode \ and \ resample \ (16 kHz \ mono)], name: <d>),
  n((2, 0.58), [Chunk \ (10 s, \ 160,000 \ samples, \ last chunk \ zero-padded)], name: <c>),
  n((4.4, 0), [PCM indicators \ (frame RMS, \ adaptive threshold, \ pauses, speech ratio)], name: <p>),
  n((4, 1.2), [wav2vec 2.0 \ encoder, \ INT8 TFLite], name: <e>),
  n((4.85, 1.2), [500 #sym.times 768 \ embedding], name: <m>),
  n((5.75, 1.2), [Dispersion], name: <x>),
  note((5.75, 0), [per chunk], <n1>),
  note((4.85, 2), [embedding discarded], <n2>),
  node(enclose: (<p>, <e>, <m>, <x>, <n1>, <n2>), stroke: (paint: black, thickness: 0.5pt, dash: "dashed"), inset: 6pt, name: <g>, shape: rect, snap: false),
  n((8, 0.58), [SQLite \ (chunk \ scalars)], name: <s>),
  n((9, 0.58), [Session \ aggregates \ (chunks \ #sym.gt.eq 8 s)], name: <g2>),
  n((10, 0.58), [Results \ screen], name: <r>),
  edge(<a>, <d>, "-|>"),
  edge(<d>, <c>, "-|>"),
  edge(<c.east>, (<c.east>, "-|", <g.west>), "-|>"),
  edge(<e>, <m>, "-|>"),
  edge(<m>, <x>, "-|>"),
  edge((<s.west>, "-|", <g.east>), <s.west>, "-|>"),
  edge(<s>, <g2>, "-|>"),
  edge(<g2>, <r>, "-|>"),
)
