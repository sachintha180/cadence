"""Builds paper/ict-inspire-2026/cadence_paper_ict_inspire_2026_v1.docx from
paper/ict-inspire-2026/draft.md inside the IEEE A4 Word template, restyled to the ICT Inspire 2026
layout in template/ICTInspire.cls.

Usage: python -I paper/ict-inspire-2026/build_docx.py
"""
import re
import shutil
import struct
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from latex2mathml.converter import convert as latex_to_mathml
from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = Path(r"D:\Documents\UWL Documents\CP6SL46O Project\Conference Template A4.docx")
DRAFT = ROOT / "paper" / "ict-inspire-2026" / "draft.md"
OUT = ROOT / "paper" / "ict-inspire-2026" / "cadence_paper_ict_inspire_2026_v1.docx"
FIGS = ROOT / "research" / "figures"
MML2OMML = Path(r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL")
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_xslt = None
JC_LEFT = '<w:jc w:val="left"/>'

EMU_PER_IN = 914400
TEXT_DXA = 9638
COL_GAP_DXA = 340
TABLE_COL_DXA = (TEXT_DXA - COL_GAP_DXA) // 2
FULL_IN = TEXT_DXA / 1440
COL_IN = TABLE_COL_DXA / 1440
PAGE = (
    '<w:pgSz w:w="11906" w:h="16838" w:code="9"/>'
    '<w:pgMar w:top="1134" w:right="1134" w:bottom="1417" w:left="1134" w:header="720" w:footer="720" w:gutter="0"/>'
)

# styleId -> (new pPr content, new rPr content); None keeps the template's element.
STYLES = {
    "papertitle": ('<w:spacing w:after="8pt"/><w:jc w:val="center"/>',
                   '<w:rFonts w:eastAsia="MS Mincho"/><w:b/><w:bCs/><w:noProof/><w:sz w:val="32"/><w:szCs w:val="32"/>'),
    "Author": ('<w:spacing w:before="0pt" w:after="0pt"/><w:jc w:val="center"/>',
               '<w:noProof/><w:sz w:val="20"/><w:szCs w:val="20"/>'),
    "Abstract": ('<w:spacing w:after="4pt"/><w:jc w:val="both"/>', None),
    "Keywords": ('<w:spacing w:after="6pt"/><w:ind w:firstLine="0pt"/>', None),
    "BodyText": ('<w:tabs><w:tab w:val="start" w:pos="10pt"/></w:tabs><w:spacing w:after="0pt" w:line="11.40pt" w:lineRule="auto"/>'
                 '<w:ind w:firstLine="10pt"/><w:jc w:val="both"/>', None),
    "equation": ('<w:tabs><w:tab w:val="center" w:pos="126pt"/><w:tab w:val="end" w:pos="252pt"/></w:tabs>'
                 '<w:spacing w:before="6pt" w:after="6pt" w:line="10.80pt" w:lineRule="auto"/>', None),
    "references": ('<w:numPr><w:numId w:val="8"/></w:numPr><w:spacing w:after="1pt" w:line="9pt" w:lineRule="exact"/><w:jc w:val="both"/>', None),
    "Heading1": (None, '<w:b/><w:bCs/><w:smallCaps/><w:noProof/><w:sz w:val="20"/><w:szCs w:val="20"/>'),
    "Heading2": (None, '<w:b/><w:bCs/><w:noProof/>'),
    "Heading5": (None, '<w:b/><w:bCs/><w:smallCaps/><w:noProof/>'),
    "tablehead": ('<w:spacing w:before="12pt" w:after="6pt"/><w:jc w:val="center"/>',
                  '<w:noProof/><w:sz w:val="18"/><w:szCs w:val="18"/>'),
    "figurecaption": ('<w:spacing w:before="4pt" w:after="10pt"/><w:ind w:start="0pt" w:firstLine="0pt"/><w:jc w:val="both"/>',
                      '<w:noProof/><w:sz w:val="18"/><w:szCs w:val="18"/>'),
}


def png_size(path):
    b = path.read_bytes()[:24]
    w, h = struct.unpack(">II", b[16:24])
    return w, h


def omml(latex):
    """LaTeX -> m:oMath XML string, namespace declarations stripped (the root declares m)."""
    global _xslt
    if _xslt is None:
        _xslt = etree.XSLT(etree.parse(str(MML2OMML)))
    mathml = latex_to_mathml(latex.strip())
    root = _xslt(etree.fromstring(mathml.encode("utf-8"))).getroot()
    assert root is not None and etree.QName(root).localname == "oMath", f"bad math: {latex}"
    xml = etree.tostring(root, encoding="unicode")
    return re.sub(r'\s+xmlns(?::\w+)?="[^"]*"', "", xml)


def runs(text, base_rpr=""):
    """Markdown-lite inline: $math$, **bold**, *italic*. Returns w:r / m:oMath XML."""
    out = []
    for piece in re.split(r"(\$[^$]+\$)", text):
        if piece.startswith("$") and len(piece) > 1:
            out.append(omml(piece[1:-1]))
        else:
            out.append(_md_runs(piece, base_rpr))
    return "".join(out)


def _md_runs(text, base_rpr):
    out = []
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not tok:
            continue
        rpr = base_rpr
        if tok.startswith("**"):
            tok, rpr = tok[2:-2], rpr + "<w:b/>"
        elif tok.startswith("*"):
            tok, rpr = tok[1:-1], rpr + "<w:i/>"
        rpr_xml = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
        out.append(f'<w:r>{rpr_xml}<w:t xml:space="preserve">{escape(tok)}</w:t></w:r>')
    return "".join(out)


def para(style, inner, extra_ppr=""):
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{extra_ppr}</w:pPr>{inner}</w:p>'


class Doc:
    def __init__(self):
        self.body = []
        self.media = []
        self.rid = 100
        self.pic_id = 1

    def add(self, xml):
        self.body.append(xml)

    def image(self, path, width_in):
        self.rid += 1
        rid = f"rId{self.rid}"
        name = f"image_{len(self.media) + 1}.png"
        self.media.append((rid, name, path))
        w, h = png_size(path)
        cx = int(width_in * EMU_PER_IN)
        cy = int(cx * h / w)
        pid = self.pic_id
        self.pic_id += 1
        graphic = (
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{pid}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            "</a:graphicData></a:graphic>"
        )
        return (
            f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{pid}" name="Picture {pid}"/>'
            f"{graphic}</wp:inline></w:drawing></w:r>"
        ), cy


def table_xml(rows, widths):
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    border = '<w:{0} w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
    borders = "".join(border.format(b) for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
    out = [
        f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:jc w:val="center"/>'
        f"<w:tblBorders>{borders}</w:tblBorders>"
        '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="57" w:type="dxa"/><w:right w:w="57" w:type="dxa"/></w:tblCellMar>'
        f"</w:tblPr><w:tblGrid>{grid}</w:tblGrid>"
    ]
    for i, row in enumerate(rows):
        if i > 0 and row[0].strip() and not any(c.strip() for c in row[1:]):
            out.append(
                f'<w:tr><w:tc><w:tcPr><w:tcW w:w="{sum(widths)}" w:type="dxa"/><w:gridSpan w:val="{len(widths)}"/></w:tcPr>'
                f'{para("tablecolsubhead", runs(row[0].strip()), JC_LEFT)}</w:tc></w:tr>'
            )
            continue
        style = "tablecolhead" if i == 0 else "tablecopy"
        cells = []
        for j, (cell, w) in enumerate(zip(row, widths)):
            jc = '<w:jc w:val="center"/>' if i == 0 else ('<w:jc w:val="left"/>' if j == 0 else '<w:jc w:val="center"/>')
            cells.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/></w:tcPr>'
                f'{para(style, runs(cell.strip()), jc)}</w:tc>'
            )
        hdr = "<w:trPr><w:tblHeader/></w:trPr>" if i == 0 else ""
        out.append(f"<w:tr>{hdr}{''.join(cells)}</w:tr>")
    out.append("</w:tbl>")
    return "".join(out)


def col_widths(rows, total):
    ncol = len(rows[0])
    word = [max(len(t) for r in rows for t in (r[j].split() or [""])) for j in range(ncol)]
    full = [max(len(r[j].strip()) for r in rows) for j in range(ncol)]
    floor = [min(w * 95 + 140, total // ncol + 600) for w in word]
    spare = total - sum(floor)
    if spare <= 0:
        w = [int(total * f / sum(floor)) for f in floor]
    else:
        want = [max(f - w_, 0) for f, w_ in zip(full, word)]
        tot = sum(want) or 1
        w = [fl + int(spare * x / tot) for fl, x in zip(floor, want)]
    w[-1] += total - sum(w)
    return w


def parse_table(lines):
    rows = []
    for ln in lines:
        cells = [c for c in ln.strip().strip("|").split("|")]
        if all(re.fullmatch(r"\s*-{3,}\s*", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def main():
    md = DRAFT.read_text(encoding="utf-8")
    assert "[RESULT" not in md.split("## Drafting notes")[0] or "--allow-placeholders" in sys.argv, \
        "draft still contains [RESULT ...] placeholders; pass --allow-placeholders to build anyway"
    body_md = md.split("## Drafting notes")[0]
    lines = body_md.splitlines()
    d = Doc()

    title = lines[0].lstrip("# ").strip()
    names = ", ".join(n.strip() for n in lines[2].split(" and "))
    affil = lines[3].strip()
    emails = ", ".join(e.strip() for e in lines[4].split(","))

    first_sect = (
        f'<w:sectPr><w:footerReference w:type="first" r:id="rId8"/>{PAGE}'
        '<w:cols w:space="720"/><w:titlePg/><w:docGrid w:linePitch="360"/></w:sectPr>'
    )
    small = '<w:sz w:val="18"/><w:szCs w:val="18"/>'
    d.add(para("papertitle", runs(title)))
    d.add(para("Author", runs(names)))
    d.add(para("Author", runs(affil, small)))
    d.add(para("Author", runs(f"Email: {emails}", "<w:i/><w:iCs/>" + small), f'<w:spacing w:after="6pt"/>{first_sect}'))

    i = 5
    in_abstract = False
    n_fig = n_tab = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s == "## Abstract":
            in_abstract = True
            i += 1
            continue
        if in_abstract and not s.startswith("**Keywords"):
            d.add(para("Abstract", runs("Abstract"), '<w:keepNext/><w:jc w:val="center"/>'))
            d.add(para("Abstract", runs(s)))
            in_abstract = False
            i += 1
            continue
        if s.startswith("**Keywords"):
            kw = re.sub(r"^\*\*Keywords:\*\*\s*", "", s)
            d.add(para("Keywords", runs(f"Keywords\u2014{kw}")))
            i += 1
            continue
        if s in ("## References", "## Acknowledgment"):
            d.add(para("Heading5", runs(s[3:]), "<w:keepNext/>"))
            i += 1
            continue
        if s.startswith("## "):
            d.add(para("Heading1", runs(re.sub(r"^##\s+[IVX]+\.\s*", "", s))))
            i += 1
            continue
        if s.startswith("### "):
            d.add(para("Heading2", runs(re.sub(r"^###\s+[A-Z]\.\s*", "", s))))
            i += 1
            continue
        m = re.match(r"^\[(\d+)\]\s+(.*)$", s)
        if m:
            d.add(para("references", runs(m.group(2))))
            i += 1
            continue
        m = re.match(r"^\*\*Fig\. (\d+)\.\*\*\s*(.*?)\s*\[(research/figures/[^\]]+)\]$", s)
        if m:
            n_fig += 1
            cap = runs(f"**Figure {n_fig}.** {m.group(2)}")
            files = [ROOT / f.strip() for f in m.group(3).split(",")]
            for f in files:
                assert f.exists(), f"missing figure {f}"
            wide = png_size(files[0])[0] / 600 > 5  # figures are rendered at 600 ppi
            if wide:
                img, _ = d.image(files[0], FULL_IN)
                frame = (
                    f'<w:framePr w:w="{TEXT_DXA}" w:hSpace="180" w:wrap="notBeside" w:vAnchor="margin" '
                    'w:hAnchor="margin" w:xAlign="center" w:yAlign="bottom"/>'
                )
                d.add(f'<w:p><w:pPr><w:pStyle w:val="BodyText"/>{frame}<w:spacing w:after="0"/><w:ind w:firstLine="0"/><w:jc w:val="center"/></w:pPr>{img}</w:p>')
                d.add(f'<w:p><w:pPr><w:pStyle w:val="figurecaption"/>{frame}</w:pPr>{cap}</w:p>')
            else:
                img = "".join(d.image(f, COL_IN)[0] for f in files)
                d.add(f'<w:p><w:pPr><w:pStyle w:val="BodyText"/><w:keepNext/><w:spacing w:before="120" w:after="0"/><w:ind w:firstLine="0"/><w:jc w:val="center"/></w:pPr>{img}</w:p>')
                d.add(para("figurecaption", cap))
            i += 1
            continue
        m = re.match(r"^\*\*Table \d+\.\s*(.*?)\*\*$", s)
        if m:
            n_tab += 1
            d.add(para("tablehead", runs(f"**Table {n_tab}.** {m.group(1).rstrip('.')}"), "<w:keepNext/>"))
            i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
            while i < len(lines) and lines[i].strip().startswith("|"):
                block = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    block.append(lines[i])
                    i += 1
                rows = parse_table(block)
                d.add(table_xml(rows, col_widths(rows, TABLE_COL_DXA)))
                d.add('<w:p><w:pPr><w:pStyle w:val="tablecopy"/><w:spacing w:after="60"/></w:pPr></w:p>')
                while i < len(lines) and not lines[i].strip() and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
                    i += 1
            continue
        m = re.match(r"^\((\d+)\)\s+\$\$(.+)\$\$\s*[.,]?$", s)
        if m:
            # Word's own numbered display form: one equation array holding "math#(n)".
            inner = re.sub(r"^<m:oMath>|</m:oMath>$", "", omml(m.group(2)))
            num = f"<m:r><m:t>#</m:t></m:r><m:d><m:e><m:r><m:t>{m.group(1)}</m:t></m:r></m:e></m:d>"
            d.add(para("equation", f"<m:oMathPara><m:oMath><m:eqArr><m:eqArrPr><m:maxDist m:val='1'/></m:eqArrPr><m:e>{inner}{num}</m:e></m:eqArr></m:oMath></m:oMathPara>"))
            i += 1
            continue
        if s.startswith("- "):
            d.add(para("bulletlist", runs(s[2:])))
            i += 1
            continue
        m = re.match(r"^(\d+)\.\s+(.*)$", s)
        if m:
            d.add(para("BodyText", runs(f"{m.group(1)}) {m.group(2)}")))
            i += 1
            continue
        d.add(para("BodyText", runs(s)))
        i += 1

    final_sect = (
        f'<w:sectPr><w:type w:val="continuous"/>{PAGE}'
        f'<w:cols w:num="2" w:space="{COL_GAP_DXA}"/><w:docGrid w:linePitch="360"/></w:sectPr>'
    )
    return d, final_sect


def write_docx(d, final_sect):
    zin = zipfile.ZipFile(TEMPLATE)
    doc = zin.read("word/document.xml").decode("utf-8")
    head = doc[: doc.index("<w:body>") + len("<w:body>")]
    tail = "</w:body></w:document>"
    if "xmlns:wp=" not in head:
        head = head.replace("<w:document ", '<w:document xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" ', 1)
    if "xmlns:m=" not in head:
        head = head.replace("<w:document ", f'<w:document xmlns:m="{M_NS}" ', 1)
    new_doc = head + "".join(d.body) + final_sect + tail

    assert "$" not in re.sub(r"<[^>]+>", "", new_doc), "unconverted $ in document text"

    rels = zin.read("word/_rels/document.xml.rels").decode("utf-8")
    add = "".join(
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{name}"/>'
        for rid, name, _ in d.media
    )
    rels = rels.replace("</Relationships>", add + "</Relationships>")
    ctypes = zin.read("[Content_Types].xml").decode("utf-8")
    if 'Extension="png"' not in ctypes:
        ctypes = ctypes.replace("<Types ", "<Types ", 1).replace(
            "<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1
        )
    styles = zin.read("word/styles.xml").decode("utf-8")
    for sid, (ppr, rpr) in STYLES.items():
        block = re.search(rf'<w:style [^>]*w:styleId="{sid}".*?</w:style>', styles, re.S).group(0)
        new = block
        for tag, val in (("pPr", ppr), ("rPr", rpr)):
            if val is not None:
                new, n = re.subn(rf"<w:{tag}>.*?</w:{tag}>", f"<w:{tag}>{val}</w:{tag}>", new, count=1, flags=re.S)
                assert n == 1, f"{sid} has no {tag}"
        styles = styles.replace(block, new)
    numbering = zin.read("word/numbering.xml").decode("utf-8")
    h2_lvl = re.search(r'<w:lvl w:ilvl="1">(?:(?!</w:lvl>).)*?<w:pStyle w:val="Heading2"/>.*?</w:lvl>', numbering, re.S).group(0)
    h2_off = '<w:b w:val="0"/><w:bCs w:val="0"/><w:i/><w:iCs/>'
    assert h2_off in h2_lvl, "Heading2 numbering run properties changed in the template"
    numbering = numbering.replace(h2_lvl, h2_lvl.replace(h2_off, "<w:b/><w:bCs/>"))
    footer = zin.read("word/footer1.xml").decode("utf-8")
    footer = re.sub(r"<w:t(?: [^>]*)?>[^<]*</w:t>", "", footer)

    tmp = OUT.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == "word/document.xml":
                zout.writestr(item, new_doc)
            elif item.filename == "word/_rels/document.xml.rels":
                zout.writestr(item, rels)
            elif item.filename == "[Content_Types].xml":
                zout.writestr(item, ctypes)
            elif item.filename == "word/styles.xml":
                zout.writestr(item, styles)
            elif item.filename == "word/numbering.xml":
                zout.writestr(item, numbering)
            elif item.filename == "word/footer1.xml":
                zout.writestr(item, footer)
            else:
                zout.writestr(item, zin.read(item.filename))
        for _, name, path in d.media:
            zout.write(path, f"word/media/{name}")
    shutil.move(tmp, OUT)
    print("wrote", OUT, "images", len(d.media))


if __name__ == "__main__":
    d, final_sect = main()
    write_docx(d, final_sect)
