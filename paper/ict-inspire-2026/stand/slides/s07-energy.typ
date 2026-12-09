#import "style.typ": *
#show: setup

#let w = 640pt
#let lo = 0.0015
#let hi = 0.0033
#let ax(v) = (v - lo) / (hi - lo) * w
#let m = chunk-means.sum() / chunk-means.len()
#let e = popsd(chunk-means)

#slide(
  box(width: w, height: 214pt, {
    place(top + left, dx: ax(m) - 90pt, box(width: 180pt, align(center, text(fill: accent)[mean #fixed(m, 4)])))
    place(top + left, dx: ax(m), dy: 34pt, line(angle: 90deg, length: 70pt, stroke: (paint: accent, thickness: 2.5pt, dash: "dashed")))
    place(top + left, dy: 120pt, line(length: w, stroke: 1.5pt + slate))
    place(top + left, dx: ax(m - e), dy: 76pt, line(length: ax(m + e) - ax(m - e), stroke: 3pt + accent))
    place(top + left, dx: ax(m - e), dy: 66pt, line(angle: 90deg, length: 20pt, stroke: 3pt + accent))
    place(top + left, dx: ax(m + e), dy: 66pt, line(angle: 90deg, length: 20pt, stroke: 3pt + accent))
    place(top + left, dx: ax(m + e) + 16pt, dy: 60pt, text(fill: accent)[$E$ = #fixed(e, 4)])
    for (i, v) in chunk-means.enumerate() {
      place(top + left, dx: ax(v) - 14pt, dy: 106pt, circle(radius: 14pt, fill: navy, stroke: none))
      place(top + left, dx: ax(v) - 80pt, dy: 146pt, box(width: 160pt, align(center)[chunk #(i + 1) \ #fixed(v, 4)]))
    }
  }),
  formula: [
    $E = "SD"_"pop" (overline(r)_1, overline(r)_2, overline(r)_3) = #fixed(e, 4)$ \
    $overline(r)_c$ is the mean of $r_f$ over chunk $c$.
  ],
)
