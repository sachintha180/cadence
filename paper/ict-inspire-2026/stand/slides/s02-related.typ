#import "style.typ": *
#show: setup

#let cell-pad = (x: 10pt, y: 6pt)
#let head(body) = table.cell(fill: navy, text(fill: white, weight: "bold", body))
#let row(a, b) = (table.cell(fill: slate-light, a), table.cell(fill: slate-light, b))
#let mine(a, b) = (table.cell(fill: navy, text(fill: white, weight: "bold", a)), table.cell(fill: navy, text(fill: white, b)))

#slide(table(
  columns: (250pt, 578pt), inset: cell-pad, stroke: (x: none, y: 3pt + white), align: left + horizon,
  head[Work], head[What it shows],
  ..row[Tripp and Rich 2012][Reviewing own lessons: a route to teacher change],
  ..row[Owens et al. 2017][Sound-level classifier vs human annotation],
  ..row[Donnelly et al. 2016][Instructional structure from live classroom audio],
  ..row[Okrasa et al. 2022][Speecoach: pitch and speech rate feedback],
  ..row[Dutta et al. 2025][On-device processing keeps voices on the phone],
  ..row[Vaidya et al. 2024][Layer 17 of 24 beat the final layer for fluency],
  ..mine[This work][Offline encoder, budget phone, validity checked],
))
