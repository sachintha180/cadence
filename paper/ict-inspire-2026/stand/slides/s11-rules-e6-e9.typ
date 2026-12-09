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
  ..row[E6 Threshold sensitivity][within 0.05 F1 \ of the best setting][frame F1 0.982 \ best 0.983][#met[Met]],
  ..row[E7 Theory vs Practical][corrected $p < 0.05$ \ and $|delta| >= 0.33$][smallest $p$ 0.794 \ $|delta|$ 0.280][#missed[None found]],
  ..row[E8 Device cost][delegate $>= 1.5 times$ faster][NNAPI 1.00x \ GPU failed to load][#missed[Missed]],
  ..row[E9 App vs Python][speech diff $< 0.01$ \ pauses equal \ $|Delta V_c| < 0.005$][0.000 \ all equal \ 0.0004][#met[Met]],
))
