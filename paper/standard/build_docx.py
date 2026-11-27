"""Builds paper/standard/cadence_paper_v3.docx from paper/standard/draft.md inside the IEEE A4
conference template, reusing the template's styles, numbering and sections.

Usage: python -I paper/standard/build_docx.py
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
DRAFT = ROOT / "paper" / "standard" / "draft.md"
OUT = ROOT / "paper" / "standard" / "cadence_paper_v3.docx"
FIGS = ROOT / "research" / "figures"
MML2OMML = Path(r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL")
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_xslt = None
JC_LEFT = '<w:jc w:val="left"/>'

EMU_PER_IN = 914400
COL_IN = 3.39
FULL_IN = 6.95
TABLE_COL_DXA = 4880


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
    names = [n.strip() for n in lines[2].split(" and ")]
    affil_dept, affil_org = "School of Computing and Engineering", "University of West London"
    emails = [e.strip() for e in lines[4].split(",")]

    first_sect = (
        '<w:sectPr><w:footerReference w:type="first" r:id="rId8"/>'
        '<w:pgSz w:w="11906" w:h="16838" w:code="9"/>'
        '<w:pgMar w:top="540" w:right="893" w:bottom="1440" w:left="893" w:header="720" w:footer="720" w:gutter="0"/>'
        '<w:cols w:space="720"/><w:titlePg/><w:docGrid w:linePitch="360"/></w:sectPr>'
    )
    auto = '<w:spacing w:beforeAutospacing="1" w:afterAutospacing="1"/>'
    spacer = '<w:spacing w:beforeAutospacing="1" w:afterAutospacing="1" w:line="120" w:lineRule="auto"/>'
    d.add(f'<w:p><w:pPr><w:pStyle w:val="papertitle"/>{auto}</w:pPr>{runs(title)}</w:p>')
    d.add(f'<w:p><w:pPr><w:pStyle w:val="Author"/>{spacer}</w:pPr></w:p>')
    d.add(f'<w:p><w:pPr><w:pStyle w:val="Author"/>{spacer}{first_sect}</w:pPr></w:p>')

    for i, (n, e) in enumerate(zip(names, emails)):
        inner = (
            runs(n) + "<w:r><w:br/></w:r>" + runs(affil_dept, "<w:i/>") + "<w:r><w:br/></w:r>"
            + runs(affil_org) + "<w:r><w:br/></w:r>" + runs("Colombo, Sri Lanka")
            + "<w:r><w:br/></w:r>" + runs(e)
        )
        sect = ""
        if i == len(names) - 1:
            sect = (
                '<w:sectPr><w:type w:val="continuous"/><w:pgSz w:w="11906" w:h="16838" w:code="9"/>'
                '<w:pgMar w:top="540" w:right="893" w:bottom="1440" w:left="893" w:header="720" w:footer="720" w:gutter="0"/>'
                f'<w:cols w:num="{len(names)}" w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>'
            )
        d.add(f'<w:p><w:pPr><w:pStyle w:val="Author"/><w:spacing w:before="0" w:beforeAutospacing="0" w:after="280"/>{sect}</w:pPr>{inner}</w:p>')

    i = 5
    in_abstract = False
    pending_fig = None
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
            d.add(para("Abstract", runs("Abstract\u2014", "<w:i/>") + runs(s)))
            in_abstract = False
            i += 1
            continue
        if s.startswith("**Keywords"):
            kw = re.sub(r"^\*\*Keywords:\*\*\s*", "", s)
            d.add(para("Keywords", runs("Keywords\u2014", "<w:i/>") + runs(kw)))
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
            cap = m.group(2)
            files = [ROOT / f.strip() for f in m.group(3).split(",")]
            for f in files:
                assert f.exists(), f"missing figure {f}"
            wide = png_size(files[0])[0] / 600 > 5  # figures are rendered at 600 ppi
            if wide:
                img, _ = d.image(files[0], FULL_IN)
                frame = (
                    '<w:framePr w:w="10120" w:hSpace="180" w:wrap="notBeside" w:vAnchor="margin" '
                    'w:hAnchor="margin" w:xAlign="center" w:yAlign="top"/>'
                )
                d.add(f'<w:p><w:pPr><w:pStyle w:val="BodyText"/>{frame}<w:spacing w:after="0"/><w:ind w:firstLine="0"/><w:jc w:val="center"/></w:pPr>{img}</w:p>')
                d.add(f'<w:p><w:pPr><w:pStyle w:val="figurecaption"/>{frame}</w:pPr>{runs(cap)}</w:p>')
            else:
                img = "".join(d.image(f, COL_IN)[0] for f in files)
                d.add(f'<w:p><w:pPr><w:pStyle w:val="BodyText"/><w:keepNext/><w:spacing w:before="120" w:after="0"/><w:ind w:firstLine="0"/><w:jc w:val="center"/></w:pPr>{img}</w:p>')
                d.add(para("figurecaption", runs(cap)))
            i += 1
            continue
        m = re.match(r"^\*\*Table [IVX]+\.\s*(.*?)\*\*$", s)
        if m:
            d.add(para("tablehead", runs(m.group(1).rstrip(".")), "<w:keepNext/>"))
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
        '<w:sectPr><w:type w:val="continuous"/><w:pgSz w:w="11906" w:h="16838" w:code="9"/>'
        '<w:pgMar w:top="540" w:right="893" w:bottom="1440" w:left="893" w:header="720" w:footer="720" w:gutter="0"/>'
        '<w:cols w:num="2" w:space="360"/><w:docGrid w:linePitch="360"/></w:sectPr>'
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
