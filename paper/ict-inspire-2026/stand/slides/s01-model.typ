#import "style.typ": *
#show: setup

#let cw = 168pt
#let aw = 52pt
#let node(top, bottom, fill: slate-light, ink: navy) = block(
  width: cw, height: 118pt, fill: fill, radius: 10pt, inset: 8pt,
  align(center + horizon, text(fill: ink)[#text(weight: "bold")[#top] \ #bottom]))
#let sub(body) = align(center, text(fill: slate)[#body])
#let arr = align(center + horizon, text(size: 34pt, fill: slate)[$arrow.r$])

#slide(
  pad(bottom: 26pt, grid(
    columns: (cw, aw, cw, aw, cw, aw, cw),
    row-gutter: 14pt,
    align: top,
    node[Raw audio][16 kHz, 10 s], arr,
    node[CNN][feature encoder], arr,
    node[Transformer][12 layers], arr,
    node([Embedding], $500 times 768$, fill: navy, ink: white),
    sub[160,000 \ samples], [],
    sub[7 conv layers, \ 20 ms steps], [],
    sub[768 dimensions], [],
    sub[one vector \ per 20 ms],
  )),
  formula: [
    94,371,712 parameters without the text-output (CTC) head \
    Pre-trained on unlabelled audio, fine-tuned on 960 h LibriSpeech
  ],
)
