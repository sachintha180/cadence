#let font = "Times New Roman"
#let navy = rgb("#1F3A5F")
#let slate = rgb("#5B6B7C")
#let slate-light = rgb("#E6EBF1")
#let slate-mid = rgb("#9AA8B8")
#let col-w = 13.5in
#let stroke = 2pt + navy
#let setup(body) = {
  set page(width: auto, height: auto, margin: 6pt, fill: none)
  set text(font: font, size: 28pt, fill: navy)
  body
}
