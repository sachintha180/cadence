#let navy = rgb("#1F3A5F")
#set page(width: 13.333in, height: 7.5in, margin: 0pt, fill: white)
#set text(font: "Times New Roman", size: 36pt, fill: navy)

#for s in json("slides.json") {
  if s.at("label", default: none) != none {
    place(top + left, dx: 0.6in, dy: 0.12in, box(width: 12.1in, height: 0.4in, align(horizon, text(size: 20pt, weight: "bold", fill: rgb("#B4531A"), s.label))))
  }
  place(top + left, dx: 0.6in, dy: 0.4in, box(width: 12.1in, height: 0.9in, align(horizon, s.title)))
  place(top + left, dx: 0.9165in, dy: 1.55in, box(width: 11.5in, height: 5.2in, align(center + horizon, image("png/" + s.id + ".png", width: 11.5in, height: 5.2in, fit: "contain"))))
  pagebreak(weak: true)
}
