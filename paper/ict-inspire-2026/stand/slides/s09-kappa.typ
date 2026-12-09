#import "style.typ": *
#show: setup

#let w = 828pt
#let x(k) = k * w
#let seg(from, to, fill, ink, body) = place(top + left, dx: x(from), dy: 84pt,
  rect(width: x(to) - x(from), height: 70pt, fill: fill, stroke: (right: 3pt + white), inset: 4pt,
    align(center + horizon, text(fill: ink, body))))
#let marker(k, start, a, body) = {
  place(top + left, dx: start, box(width: 200pt, align(a, text(fill: accent, body))))
  place(top + left, dx: x(k) - 9pt, dy: 62pt, polygon(fill: accent, (0pt, 0pt), (18pt, 0pt), (9pt, 16pt)))
}
#let tick(k, label) = {
  let (start, a) = if k == 0 { (0pt, left) } else if k == 1 { (w - 60pt, right) } else { (x(k) - 30pt, center) }
  place(top + left, dx: start, dy: 160pt, box(width: 60pt, align(a, label)))
}

#slide(
  pad(bottom: 20pt, box(width: w, height: 196pt, {
    marker(0.583, x(0.583) - 100pt, center)[0.583 \ non-silent frames]
    marker(0.956, w - 200pt, right)[0.956 \ all frames]
    seg(0, 0.4, slate-light, navy)[weak]
    seg(0.4, 0.6, slate-mid, navy)[moderate]
    seg(0.6, 0.8, slate, white)[substantial]
    seg(0.8, 1, navy, white)[almost \ perfect]
    tick(0, [0])
    tick(0.4, [0.4])
    tick(0.6, [0.6])
    tick(0.8, [0.8])
    tick(1, [1])
  })),
  formula: [
    $kappa = (p_o - p_e) / (1 - p_e)$ \
    $p_o$ = share of frames where they agree, $p_e$ = agreement expected by chance
  ],
)
