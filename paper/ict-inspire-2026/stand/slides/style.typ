#import "../../poster/figures-src/poster_style.typ": font, navy, slate, slate-light, slate-mid

#let accent = rgb("#B4531A")

#let setup(body) = {
  set page(width: auto, height: auto, margin: (x: 0pt, y: 10pt), fill: none)
  set text(font: font, size: 24pt, fill: navy)
  show math.equation: set text(font: "New Computer Modern Math", size: 26pt)
  body
}

#let slide(diagram, formula: none, tag: none, flush: false) = {
  let a = if flush { left } else { center }
  let parts = (align(a, diagram),)
  if formula != none {
    let fbox = box(fill: slate-light, radius: 10pt, inset: (x: 22pt, y: 15pt), formula)
    parts.push(align(a, if tag == none { fbox } else {
      grid(columns: 2, column-gutter: 36pt, align: horizon, fbox, text(style: "italic", fill: accent, tag))
    }))
  }
  block(width: 11.5in, stack(dir: ttb, spacing: 12pt, ..parts))
}

#let toy = json("toy.json")
#let unit = toy.unit
#let r = toy.energies.map(v => v * unit)
#let F = r.len()
#let p10 = r.sorted().at(calc.floor(0.1 * F))
#let thr = calc.max(0.001, 2.5 * p10)
#let speech = r.map(v => v >= thr)
#let n-speech = speech.filter(s => s).len()
#let min-pause = 8
#let silent-runs = {
  let out = ()
  let start = none
  for (i, s) in speech.enumerate() {
    if not s and start == none { start = i }
    if s and start != none {
      out.push((start, i - start))
      start = none
    }
  }
  if start != none { out.push((start, F - start)) }
  out
}
#let chunk-mean = r.sum() / F
#let chunk-means = toy.chunk_means.map(v => v * unit)
#let popsd(a) = {
  let m = a.sum() / a.len()
  calc.sqrt(a.map(x => calc.pow(x - m, 2)).sum() / a.len())
}
#let fixed(x, d) = {
  let s = str(calc.round(x, digits: d))
  if s.contains(".") { s + "0" * (d - s.split(".").at(1).len()) } else { s + "." + "0" * d }
}

#let bw = 30pt
#let gap = 6pt
#let pitch = bw + gap
#let strip-w = F * pitch - gap
#let bar-scale = 18000pt

#let strip(vals, fills, overlay: none) = {
  let h = calc.max(..vals) * bar-scale
  box(width: strip-w, height: h, {
    for (i, v) in vals.enumerate() {
      place(bottom + left, dx: i * pitch, rect(width: bw, height: v * bar-scale, fill: fills.at(i), stroke: none))
    }
    place(bottom + left, line(length: 100%, stroke: 1.5pt + slate))
    overlay
  })
}

#let swatch(c, body) = box(baseline: 3pt, [#box(width: 20pt, height: 20pt, fill: c, radius: 3pt) #h(6pt) #body])
