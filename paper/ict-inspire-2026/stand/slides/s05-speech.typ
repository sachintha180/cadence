#import "style.typ": *
#show: setup

#slide(
  pad(bottom: 26pt, {
    box(width: strip-w, height: 34pt, {
      place(left, swatch(navy)[speech: $r_f >= tau$ (#n-speech frames)])
      place(right, swatch(slate-mid)[silent (#(F - n-speech) frames)])
    })
    v(8pt)
    strip(r, speech.map(s => if s { navy } else { slate-mid }))
  }),
  formula: [
    $"speech activity ratio" = "speech frames" / F = #n-speech / #F = #fixed(n-speech / F, 2)$ \
    Session value: duration-weighted mean over retained chunks.
  ],
)
