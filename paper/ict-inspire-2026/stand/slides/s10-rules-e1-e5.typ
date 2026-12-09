#import "style.typ": *
#show: setup

#let cell-pad = (x: 8pt, y: 5pt)
#let head(body) = table.cell(fill: navy, text(fill: white, weight: "bold", body))
#let met(v) = text(weight: "bold", v)
#let missed(v) = text(weight: "bold", fill: accent, v)
#let row(a, b, c, d) = (table.cell(fill: slate-light, a), table.cell(fill: slate-light, b), table.cell(fill: slate-light, c), table.cell(fill: slate-light, d))

#slide(table(
  columns: (190pt, 250pt, 238pt, 150pt), inset: cell-pad, stroke: (x: none, y: 3pt + white), align: left + horizon,
  head[Experiment], head[Rule], head[Result], head[Verdict],
  ..row[E1 INT8 fidelity][cosine $>= 0.99$ \ drift $< 5%$][0.924 \ 9.1%][#missed[Missed]],
  ..row[E2 Gate vs Silero][kappa $>= 0.6$][0.956 \ 0.583 above \ near silence][#met[Met]],
  ..row[E3 Silero vs hand labels][kappa $>= 0.7$][0.899][#met[Met]],
  ..row[E4 $V_c$ vs pitch][partial $rho >= 0.3$, \ CI excludes 0][$-0.10$][#missed[Missed]],
  ..row[E5 Gain invariance][speech ratio \ change $< 0.01$][up to 0.058][#missed[Missed]],
))
