"""Builds the Cadence stand print files: A6 step cards (2x2 on A4) and an A4 table tent, with PNG previews."""
import subprocess
from pathlib import Path

import segno
from PIL import ImageFont
from weasyprint import HTML

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
FONT_DIR = Path(r"D:\Documents\Dev Projects\portfolio-files\portfolio-improvements\services-card\shared\fonts")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
INK, NAVY, SLATE, PANEL, RULE = "#2a2a3c", "#1F3A5F", "#5B6B7C", "#E6EBF1", "#9AA8B8"
PT = 25.4 / 72
SAFE = 6
CARD = (105, 148)
FONTS = {w: ImageFont.truetype(str(FONT_DIR / f"Manrope-{w}.ttf"), 200) for w in (400, 600, 800)}
URL = "https://github.com/sachintha180/cadence"
FOOTER = ("Cadence", "ICT Inspire 2026", "Paper 6")

# Each card: (title, lines). None is a gap between groups. *text* is bold.
# Wording follows poster/figures-src/how_it_works.typ and POSTER_TEXT_DRAFT.md.
STEPS = [
    ("Record", ["The teacher *records or imports*", "a lesson on a *budget phone*", "(Samsung Galaxy A06)."]),
    ("Analyse offline", ["The phone processes the audio", "in 10 s pieces. *Nothing is uploaded.*", None,
                         "*INT8 wav2vec 2.0*,", "94 million parameters.", None,
                         "*15.4 s* to analyse 10 s of audio.", "*0.79 GB* peak memory."]),
    ("Four measures", ["*Speech activity*", "*Pauses*", "*Energy consistency*", "*Acoustic variability*"]),
    ("Reflect", ["The teacher reviews the measures", "*after the lesson.*", None,
                 "Speech detector vs Silero VAD:", "*kappa = 0.956* over 689,535 frames.", None,
                 "On frames above near silence,", "agreement fell to *kappa = 0.583*."]),
]


def text_width(text, weight, pt, track=0):
    return (FONTS[weight].getlength(text) / 200 + track * len(text)) * pt * PT


def tx(text, left, top, weight, pt, colour, right, lh=1.0):
    """One nowrap line. Asserts it ends at or before `right` (mm). Returns (html, bottom)."""
    w = text_width(text, weight, pt)
    assert left + w <= right, f'"{text}" is {w:.1f} mm wide at {pt} pt, room is {right - left:.1f} mm'
    h = pt * PT * lh
    return (f'<p class="abs" style="left:{left}mm;top:{top:.2f}mm;font-weight:{weight};font-size:{pt}pt;'
            f'line-height:{lh};color:{colour}">{text}</p>'), top + h


def rich(text, left, top, weight, pt, colour, right, lh):
    """One line where *segments* are set at 800. Asserts the summed width fits."""
    parts = text.split("*")
    w = sum(text_width(p, 800 if i % 2 else weight, pt) for i, p in enumerate(parts))
    assert left + w <= right, f'"{text}" is {w:.1f} mm wide at {pt} pt, room is {right - left:.1f} mm'
    spans = "".join(f'<b style="font-weight:800">{p}</b>' if i % 2 else p for i, p in enumerate(parts))
    return (f'<p class="abs" style="left:{left}mm;top:{top:.2f}mm;font-weight:{weight};font-size:{pt}pt;'
            f'line-height:{lh};color:{colour}">{spans}</p>')


def block(lines, left, top, weight, pt, colour, right, lh):
    html, y = "", top
    for line in lines:
        if line is None:
            y += pt * PT * lh * 0.6
            continue
        html += rich(line, left, y, weight, pt, colour, right, lh)
        y += pt * PT * lh
    return html, y


def footer(width, top, pt):
    """Full-width footer: rule, then left, centred and right-aligned labels."""
    left, right = SAFE, width - SAFE
    ws = [text_width(t, 800 if i == 0 else 600, pt) for i, t in enumerate(FOOTER)]
    xs = [left, (width - ws[1]) / 2, right - ws[2]]
    assert xs[0] + ws[0] + 3 <= xs[1] and xs[1] + ws[1] + 3 <= xs[2], "footer labels collide"
    out = rect(left, top - 2.5, right - left, 0.4, NAVY)
    for i, (t, x) in enumerate(zip(FOOTER, xs)):
        h, _ = tx(t, x, top, 800 if i == 0 else 600, pt, NAVY if i == 0 else SLATE, right + 0.01)
        out += h
    return out


def rect(left, top, w, h, colour):
    return f'<div class="abs" style="left:{left}mm;top:{top:.2f}mm;width:{w}mm;height:{h:.2f}mm;background:{colour}"></div>'


DIA = (48, 10, 51, 30)  # left, top, width, height in mm, beside the step number


def svg(inner, left, top, w, h):
    return (f'<svg class="abs" style="left:{left}mm;top:{top}mm" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}" '
            f'font-family="Manrope" fill="none" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>')


def bars(x0, mid, heights, step, colour, width=0.9):
    return "".join(f'<line x1="{x0 + i * step:.2f}" y1="{mid - h / 2:.2f}" x2="{x0 + i * step:.2f}" y2="{mid + h / 2:.2f}" '
                   f'stroke="{colour}" stroke-width="{width}"/>' for i, h in enumerate(heights) if h)


def dia_record():
    phone = f'<rect x="3" y="1" width="16" height="28" rx="2.5" stroke="{NAVY}" stroke-width="0.9"/>'
    mic = (f'<rect x="9" y="8" width="4" height="7.5" rx="2" fill="{NAVY}"/>'
           f'<path d="M7.5 13 a3.5 3.5 0 0 0 7 0" stroke="{NAVY}" stroke-width="0.8"/>'
           f'<path d="M11 16.5 V19.5 M9 19.5 H13" stroke="{NAVY}" stroke-width="0.8"/>')
    tip = 19 + GAP
    wave = bars(tip + ARROW + GAP, 15, [2, 5, 9, 6, 12, 8, 4, 10, 7, 3, 6, 2], 1.85, SLATE)
    arrow = (f'<path d="M{tip + ARROW} 15 H{tip} M{tip + 1.6} 13.4 L{tip} 15 L{tip + 1.6} 16.6" '
             f'stroke="{NAVY}" stroke-width="0.8"/>')
    return svg(phone + mic + arrow + wave, *DIA)


GAP, ARROW = 3, 3.5  # clear space either side of an arrow, and its length, in mm


def dia_analyse():
    seg, out = 5, ""
    for i in range(4):
        x = i * seg
        out += f'<rect x="{x + 0.3:.2f}" y="5" width="{seg - 0.6:.2f}" height="10" rx="0.8" fill="{PANEL}" stroke="{RULE}" stroke-width="0.4"/>'
        out += bars(x + 1.15, 10, [3, 6, 4, 7][i:] + [3, 6, 4, 7][:i], 0.9, SLATE, 0.6)
    out += f'<text x="{seg / 2}" y="19.5" font-size="2.6" font-weight="600" fill="{SLATE}" text-anchor="middle">10 s</text>'
    tail = 4 * seg + GAP
    tip = tail + ARROW
    out += f'<path d="M{tail} 10 H{tip} M{tip - 1.5} 8.5 L{tip} 10 L{tip - 1.5} 11.5" stroke="{NAVY}" stroke-width="0.8"/>'
    c = tip + GAP  # chip's left pin edge
    pins = "".join(f'<path d="M{a} {y} H{b}" stroke="{NAVY}" stroke-width="0.6"/>'
                   for y in (5.5, 8.5, 11.5, 14.5) for a, b in ((c, c + 1.5), (c + 15.5, c + 17)))
    assert c + 17 <= DIA[2], "chip leaves the diagram box"
    out += pins + f'<rect x="{c + 1.5}" y="3" width="14" height="14" rx="1.5" fill="{NAVY}"/>'
    out += f'<text x="{c + 8.5}" y="11.2" font-size="3.4" font-weight="800" fill="#fff" text-anchor="middle">INT8</text>'
    return svg(out, *DIA)


GLYPHS = {
    "Speech activity": [3, 3, 3, 0, 0, 3, 3, 3, 3, 0, 3],
    "Pauses": [2, 4, 3, 0, 0, 0, 3, 2, 0, 0, 4],
    "Energy consistency": [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
}


def glyph(name, left, top):
    """10 x 4 mm mark beside each measure name on card 3."""
    if name in GLYPHS:
        inner = bars(0.5, 2, GLYPHS[name], 0.9, NAVY, 0.55)
    else:
        inner = f'<path d="M0.3 2 C1.5 -0.5 2.5 4.5 3.7 2 S5.5 0.2 6.4 2 S8 3.6 9.7 1" stroke="{NAVY}" stroke-width="0.6"/>'
    return svg(inner, left, top, 10, 4)


def dia_reflect():
    track = 38
    out = ""
    for i, (label, v, c) in enumerate((("all frames", 0.956, NAVY), ("above near silence", 0.583, SLATE))):
        y = 2 + i * 12
        out += f'<text x="0" y="{y + 1.5}" font-size="2.6" font-weight="600" fill="{SLATE}">{label}</text>'
        out += f'<rect x="0" y="{y + 3}" width="{track}" height="4" fill="{PANEL}"/>'
        out += f'<rect x="0" y="{y + 3}" width="{track * v:.2f}" height="4" fill="{c}"/>'
        out += f'<text x="{track + 1.5}" y="{y + 6.3}" font-size="3.2" font-weight="800" fill="{c}">{v}</text>'
    out += f'<path d="M0 27 H{track}" stroke="{RULE}" stroke-width="0.4"/>'
    out += "".join(f'<text x="{x}" y="29.8" font-size="2.4" font-weight="600" fill="{SLATE}" text-anchor="{a}">{t}</text>'
                   for x, t, a in ((0, "0", "start"), (track, "1", "end")))
    out += f'<text x="{track / 2}" y="29.8" font-size="2.4" font-weight="600" fill="{SLATE}" text-anchor="middle">kappa</text>'
    return svg(out, *DIA)


DIAGRAMS = {1: dia_record, 2: dia_analyse, 4: dia_reflect}


def step_card(n, title, lines):
    right = CARD[0] - SAFE
    out, _ = tx(str(n), SAFE, 8, 800, 96, NAVY, right)
    h, _ = tx(title, SAFE, 46, 800, 22, NAVY, right)
    out += h
    pad, top = 4, 60
    if n == 3:
        lh = 10.5 * PT * 1.45
        body, end = block(lines, SAFE + pad + 13, top + pad, 400, 10.5, INK, right - pad, 1.45)
        body += "".join(glyph(line.strip("*"), SAFE + pad, top + pad + i * lh + (lh - 4) / 2) for i, line in enumerate(lines))
    else:
        body, end = block(lines, SAFE + pad, top + pad, 400, 10.5, INK, right - pad, 1.45)
        body += DIAGRAMS[n]()
    foot_pt = 7.5
    foot_top = CARD[1] - SAFE - foot_pt * PT
    assert end + pad <= foot_top - 6, f"card {n} panel ends at {end + pad:.1f} mm, footer starts at {foot_top:.1f} mm"
    assert DIA[0] + DIA[2] <= CARD[0] - SAFE + 0.01, "diagram leaves the safe area"
    out += rect(SAFE, top, CARD[0] - 2 * SAFE, end + pad - top, PANEL) + body
    return out + footer(CARD[0], foot_top, foot_pt)


def tent_face():
    """Renders once to measure the content height, then again shifted so the content is vertically centred."""
    h = 148.5
    _, top, bottom = tent_layout(0)
    out, _, _ = tent_layout((h - (bottom - top)) / 2 - top)
    return out


def tent_layout(dy):
    w, h = 210, 148.5
    qr_col, qr = 64, 50
    col_left = w - SAFE - qr_col
    text_right = col_left - 8
    out, _ = tx("Cadence", SAFE, 10 + dy, 800, 60, NAVY, text_right)
    body, y = block(["Record, analyse offline,", "read four measures, reflect."], SAFE, 40 + dy, 600, 22, INK, text_right, 1.3)
    out += body
    pad, top = 5, y + 10
    try_html, end = block(["Try it: tap Begin Recording,", "speak for 20 seconds."], SAFE + pad, top + pad, 800, 18, NAVY,
                          text_right - pad, 1.35)
    out += rect(SAFE, top, text_right - SAFE, end + pad - top, PANEL) + try_html
    off, off_end = tx("Runs fully offline on this phone.", SAFE, end + pad + 8, 600, 16, SLATE, text_right)
    assert off_end <= h - SAFE, f"offline line ends at {off_end:.1f} mm, safe limit is {h - SAFE} mm"
    assert 10 + dy >= SAFE, f"title starts at {10 + dy:.1f} mm, above the safe margin"
    out += off
    qr_left, qr_top = col_left + (qr_col - qr) / 2, 40 + dy
    out += (f'<img class="abs" style="left:{qr_left}mm;top:{qr_top}mm;width:{qr}mm;height:{qr}mm" src="{(OUT / "_qr.svg").as_uri()}">')
    url_pt = 6.5
    url_w = text_width(URL, 600, url_pt)
    assert url_w <= qr_col, f"URL is {url_w:.1f} mm wide, column holds {qr_col} mm"
    out += (f'<p class="abs" style="left:{col_left}mm;top:{qr_top + qr + 3}mm;width:{qr_col}mm;text-align:center;font-weight:600;'
            f'font-size:{url_pt}pt;line-height:1;color:{SLATE}">{URL}</p>')
    return out, 10 + dy, off_end


def css():
    faces = "".join(f"@font-face{{font-family:Manrope;font-weight:{w};src:url({(FONT_DIR / f'Manrope-{w}.ttf').as_uri()})}}" for w in (400, 600, 800))
    return (faces + "*{box-sizing:border-box;margin:0;padding:0}body{background:#fff;color:" + INK + ";font-family:Manrope,sans-serif}"
            ".page{position:relative;background:#fff;overflow:hidden;break-after:page}.page:last-child{break-after:auto}"
            ".card{position:relative;background:#fff;overflow:hidden}.abs{position:absolute;white-space:nowrap}")


def doc(pages, size):
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{css()}@page{{size:{size};margin:0}}</style></head><body>'
            + "".join(f'<section class="page" style="width:{w}mm;height:{h}mm">{p}</section>' for p, w, h in pages) + "</body></html>")


def card(inner, w, h, left=0, top=0, turn=False):
    spin = "transform:rotate(180deg);" if turn else ""
    return f'<div class="card abs" style="left:{left}mm;top:{top}mm;width:{w}mm;height:{h}mm;{spin}">{inner}</div>'


def lines_svg(lines, size, dash=""):
    body = "".join(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}"/>' for a, b, c, d in lines)
    return (f'<svg class="abs" style="left:0;top:0" width="{size[0]}mm" height="{size[1]}mm" viewBox="0 0 {size[0]} {size[1]}">'
            f'<g stroke="#555555" stroke-width="{0.25 * PT:.4f}" {dash}>{body}</g></svg>')


def pdf(html, name):
    d = HTML(string=html, base_url=str(ROOT) + "/").render()
    d.write_pdf(str(OUT / name))
    print(name, [(round(p.width * 25.4 / 96, 1), round(p.height * 25.4 / 96, 1)) for p in d.pages])


def shot(inner, w_mm, h_mm, name):
    pv = OUT / f"_{name}.html"
    pv.write_text(doc([(card(inner, w_mm, h_mm), w_mm, h_mm)], f"{w_mm}mm {h_mm}mm"), encoding="utf-8")
    w, h = (round(v * 96 / 25.4) for v in (w_mm, h_mm))
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}",
                    "--force-device-scale-factor=3", f"--screenshot={OUT / (name + '.png')}", pv.as_uri()],
                   check=True, capture_output=True)
    pv.unlink()


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    segno.make(URL, error="m").save(str(OUT / "_qr.svg"), border=0, dark=NAVY, scale=1)

    cards = [step_card(i + 1, t, ls) for i, (t, ls) in enumerate(STEPS)]
    oy = (297 - 2 * CARD[1]) / 2
    cells = "".join(card(c, *CARD, (i % 2) * CARD[0], oy + (i // 2) * CARD[1]) for i, c in enumerate(cards))
    g = 4
    mid = oy + CARD[1]
    marks = [(105, oy, 105, oy + g), (105, oy + 2 * CARD[1] - g, 105, oy + 2 * CARD[1]),
             (0, mid, g, mid), (210 - g, mid, 210, mid)]
    pdf(doc([(cells + lines_svg(marks, (210, 297)), 210, 297)], "210mm 297mm"), "step-cards-a4-print.pdf")
    for i, c in enumerate(cards):
        shot(c, *CARD, f"step-card-{i + 1}")

    face = tent_face()
    half = 148.5
    tent = (card(face, 210, half, 0, 0, turn=True) + card(face, 210, half, 0, half)
            + lines_svg([(0, half, 210, half)], (210, 297), 'stroke-dasharray="3 2"'))
    pdf(doc([(tent, 210, 297)], "210mm 297mm"), "table-tent-a4-print.pdf")
    shot(face, 210, half, "table-tent-face")
    (OUT / "_qr.svg").unlink()
