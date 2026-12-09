#import "style.typ": *
#show: setup

#let in-run(i, long) = silent-runs.any(run => i >= run.at(0) and i < run.at(0) + run.at(1) and (run.at(1) >= min-pause) == long)
#let fills = range(F).map(i => if in-run(i, true) { accent } else if in-run(i, false) { slate-mid } else { navy })
#let ms(n) = n * 32

#slide(
  {
    box(width: strip-w, height: 30pt, {
      place(left, swatch(navy)[speech])
      place(center, swatch(accent)[pause])
      place(right, swatch(slate-mid)[silent, too short])
    })
    v(4pt)
    strip(r, fills)
    v(4pt)
    box(width: strip-w, height: 92pt, {
      for run in silent-runs {
        let (s, n) = run
        let long = n >= min-pause
        let c = if long { accent } else { slate }
        let w = n * pitch - gap
        place(top + left, dx: s * pitch, rect(width: w, height: 14pt, stroke: (top: none, rest: 2pt + c)))
        place(top + left, dx: s * pitch + w / 2 - 90pt, dy: 32pt, box(width: 180pt, align(center, text(fill: c)[
          #n silent frames \
          #if long [#ms(n) ms: a pause] else [too short]
        ])))
      }
    })
  },
  formula: [pause = run of at least #min-pause silent frames (#ms(min-pause) ms)],
)
