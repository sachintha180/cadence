#import "@preview/fletcher:0.5.8": diagram, node, edge
#import "poster_style.typ": *
#show: setup

#let step(pos, title, body, name) = node(pos,
  box(width: 2.8in, align(center)[#text(weight: "bold")[#title] \ #text(size: 22pt, fill: slate)[#body]]),
  name: name, fill: slate-light, stroke: stroke, corner-radius: 10pt, inset: 14pt)

#diagram(
  spacing: (36pt, 20pt),
  node-shape: rect,
  edge-stroke: 3pt + navy,
  mark-scale: 60%,
  step((0, 0), [Record], [The teacher records or imports a lesson on a budget phone], <r>),
  step((1, 0), [Analyse offline], [The phone processes the audio in 10 s pieces; nothing is uploaded], <a>),
  step((2, 0), [Four measures], [Speech activity, pauses, energy consistency, acoustic variability], <m>),
  step((3, 0), [Reflect], [The teacher reviews the measures after the lesson], <t>),
  edge(<r>, <a>, "-|>"),
  edge(<a>, <m>, "-|>"),
  edge(<m>, <t>, "-|>"),
)
