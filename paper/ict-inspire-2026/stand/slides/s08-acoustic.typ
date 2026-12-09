#import "style.typ": *
#show: setup

#let g = toy.grid
#let nd = g.at(0).len()
#let cols = range(nd).map(d => g.map(row => row.at(d)))
#let sds = cols.map(popsd)
#let vc = sds.sum() / nd
#let cell(body, fill: none, ..a) = grid.cell(fill: fill, inset: 6pt, align: center + horizon, ..a, body)

#slide(
  pad(bottom: 26pt, grid(
    columns: (170pt, 96pt, 96pt, 96pt, 96pt, 254pt),
    rows: 40pt,
    column-gutter: 4pt,
    row-gutter: 4pt,
    [], ..range(nd).map(d => cell(fill: slate-light)[$d = #(d + 1)$]),
    grid.cell(rowspan: 5, align: center + horizon, inset: (left: 20pt),
      text(style: "italic", fill: accent)[A real chunk has \ 500 steps and \ 768 dimensions]),
    ..g.enumerate().map(((t, row)) => (
      cell(fill: slate-light)[$t = #(t + 1)$],
      ..row.map(v => cell(fill: white, stroke: 1.5pt + slate-mid)[#v]),
    )).flatten(),
    cell(fill: slate-light)[sd over $t$],
    ..sds.map(s => cell(fill: accent.lighten(75%), stroke: 2pt + accent)[#fixed(s, 1)]),
    cell(fill: accent, stroke: none, text(fill: white)[mean = #fixed(vc, 1)]),
  )),
  formula: $V_c = 1 / 768 sum_(d=1)^768 "sd"_t (e[t, d])$,
  flush: true,
)
