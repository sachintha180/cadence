#import "style.typ": *
#show: setup

#let vals = r.sorted()
#let p10-i = calc.floor(0.1 * F)
#let fills = vals.enumerate().map(((i, v)) => if i == p10-i { accent } else if v >= thr { navy } else { slate-mid })
#let x10 = p10-i * pitch + bw / 2

#slide(
  {
    strip(vals, fills, overlay: {
      place(bottom + left, dy: -(thr * bar-scale), line(length: 100%, stroke: (paint: accent, thickness: 2.5pt, dash: "dashed")))
      place(bottom + left, dy: -(thr * bar-scale) - 16pt, text(fill: accent)[$tau = #fixed(thr, 3)$: speech if $r_f >= tau$])
    })
    v(4pt)
    box(width: strip-w, height: 76pt, {
      place(top + left, dx: x10 - 9pt, polygon(fill: accent, (0pt, 10pt), (18pt, 10pt), (9pt, -4pt)))
      place(top + left, dx: x10 - 90pt, dy: 20pt, box(width: 180pt, align(center)[#text(fill: accent)[$P_(10) = #fixed(p10, 4)$] \ sorted index #p10-i]))
      place(top + right, [frames sorted by $r_f$])
    })
  },
  formula: $tau = max(0.001, 2.5 P_(10)) = max(0.001, #fixed(2.5 * p10, 4)) = #fixed(thr, 3)$,
)
