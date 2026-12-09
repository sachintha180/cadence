#import "style.typ": *
#show: setup

#slide(
  {
    box(width: strip-w, height: 44pt, {
      place(bottom + left, rect(width: bw, height: 14pt, stroke: (bottom: none, rest: 2pt + accent)))
      place(bottom + left, dx: bw + 14pt, dy: 4pt, text(fill: accent)[1 frame = 512 samples = 32 ms $->$ one value $r_f$])
    })
    v(6pt)
    strip(r, r.map(_ => navy))
    v(6pt)
    box(width: strip-w, height: 30pt, {
      place(left, [frame 1])
      place(center, [bar height = $r_f$])
      place(right, [frame #F])
    })
  },
  formula: $r_f = sqrt(1 / N_f sum_(n in f) x[n]^2)$,
)
