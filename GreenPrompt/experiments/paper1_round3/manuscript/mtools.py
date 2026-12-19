"""Helpers that write paragraphs, tables, equations and figures into an existing .docx
in the same direct formatting the R2 manuscript uses (Times New Roman 10 pt, justified,
single spacing, TableGrid tables). New text is coloured so the journal can see the changes.

Inline markup in text: **bold**, *italic*, _{subscript}, ^{superscript}, [@key; @key] citations.
"""
from __future__ import annotations

import re
from xml.sax.saxutils import escape

from docx.oxml import parse_xml
from docx.shared import Inches

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
M = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
BLUE = "0000FF"
TEXT_WIDTH = 9746  # twips: A4 width 11906 minus 1080 + 1080 margins


class Doc:
    def __init__(self, document, color: str | None = BLUE):
        self.doc = document
        self.body = document.element.body
        self.sectPr = self.body.find(
            "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr")
        self.color = color
        self.cite_order: list[str] = []

    # ---------- citations ----------
    def _cite(self, m: re.Match) -> str:
        keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
        nums = []
        for k in keys:
            if k not in self.cite_order:
                self.cite_order.append(k)
            nums.append(self.cite_order.index(k) + 1)
        nums = sorted(set(nums))
        # compress runs: 3,4,5 -> 3–5
        out, i = [], 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                j += 1
            out.append(f"{nums[i]}–{nums[j]}" if j - i >= 2 else ", ".join(str(n) for n in nums[i:j + 1]))
            i = j + 1
        return "[" + ", ".join(out) + "]"

    def resolve(self, text: str) -> str:
        return re.sub(r"\[(@[^\]]+)\]", self._cite, text)

    # ---------- runs ----------
    def _rpr(self, bold=False, italic=False, va=None, size=20, font="Times New Roman"):
        s = f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="Times New Roman"/>'
        if bold:
            s += "<w:b/><w:bCs/>"
        if italic:
            s += "<w:i/><w:iCs/>"
        if self.color:
            s += f'<w:color w:val="{self.color}"/>'
        s += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        if va:
            s += f'<w:vertAlign w:val="{va}"/>'
        return f"<w:rPr>{s}</w:rPr>"

    def runs(self, text: str, bold=False, italic=False, size=20) -> str:
        text = self.resolve(text)
        # tokenise markup
        pat = re.compile(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*|_\{[^}]*\}|\^\{[^}]*\})")
        out = []
        for tok in pat.split(text):
            if not tok:
                continue
            b, it, va, t = bold, italic, None, tok
            if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
                b, t = True, tok[2:-2]
            elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
                it, t = True, tok[1:-1]
            elif tok.startswith("_{"):
                va, t = "subscript", tok[2:-1]
            elif tok.startswith("^{"):
                va, t = "superscript", tok[2:-1]
            # allow nested italic inside bold, e.g. **text *x***: keep simple
            parts = t.split("\n")
            for k, part in enumerate(parts):
                if k:
                    out.append(f"<w:r>{self._rpr(b, it, va, size)}<w:br/></w:r>")
                if part:
                    out.append(f'<w:r>{self._rpr(b, it, va, size)}<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
        return "".join(out)

    # ---------- paragraphs ----------
    def _ppr(self, align="both", before=None, after=None, keep_next=False, tabs=None, ind=None):
        sp = ""
        if before is not None:
            sp += f' w:before="{before}"'
        if after is not None:
            sp += f' w:after="{after}"'
        s = ""
        if keep_next:
            s += "<w:keepNext/>"
        if tabs:
            s += "<w:tabs>" + "".join(f'<w:tab w:val="{v}" w:pos="{p}"/>' for v, p in tabs) + "</w:tabs>"
        s += f'<w:spacing{sp} w:line="240" w:lineRule="auto"/>'
        if ind:
            s += ind
        s += f'<w:jc w:val="{align}"/>'
        return f"<w:pPr>{s}</w:pPr>"

    def _add(self, xml: str):
        el = parse_xml(xml)
        self.sectPr.addprevious(el)
        return el

    def p(self, text: str, align="both", bold=False, italic=False, before=None, after=None,
          keep_next=False, size=20):
        return self._add(f"<w:p {W}>{self._ppr(align, before, after, keep_next)}"
                         f"{self.runs(text, bold, italic, size)}</w:p>")

    def h1(self, text):
        return self.p(text, bold=True, before=240, keep_next=True)

    def h2(self, text):
        return self.p(text, bold=True, keep_next=True)

    def lead(self, label, text, before=None):
        return self._add(f"<w:p {W}>{self._ppr('both', before, None)}"
                         f"{self.runs(label, bold=True)}{self.runs(' ' + text)}</w:p>")

    def item(self, label, text):
        """Hanging-indent list item without auto-numbering: '(1) text'."""
        ind = '<w:ind w:left="397" w:hanging="397"/>'
        return self._add(f"<w:p {W}>{self._ppr('both', None, 60, False, None, ind)}"
                         f"{self.runs(label + ' ')}{self.runs(text)}</w:p>")

    def caption_table(self, text):
        return self.p(text, keep_next=True, after=60)

    def caption_fig(self, text):
        return self.p(text, align="center")

    def note(self, text):
        return self.p(text, size=18)

    # ---------- tables ----------
    def table(self, rows: list[list[str]], size=20, header=True, align_first="left", widths=None):
        ncol = max(len(r) for r in rows)
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in (widths or [TEXT_WIDTH // ncol] * ncol))
        trs = []
        for ri, r in enumerate(rows):
            r = list(r) + [""] * (ncol - len(r))
            tcs = []
            for ci, cell in enumerate(r):
                jc = "left" if ci == 0 else "left"
                bold = header and ri == 0
                paras = []
                for line in str(cell).split("\n"):
                    paras.append(f"<w:p>{self._ppr(jc, 0, 0)}{self.runs(line, bold=bold, size=size)}</w:p>")
                tw = f'<w:tcW w:w="{widths[ci]}" w:type="dxa"/>' if widths else '<w:tcW w:w="0" w:type="auto"/>'
                tcs.append(f"<w:tc><w:tcPr>{tw}</w:tcPr>{''.join(paras)}</w:tc>")
            trpr = "<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>" if (header and ri == 0) else "<w:trPr><w:cantSplit/></w:trPr>"
            trs.append(f"<w:tr>{trpr}{''.join(tcs)}</w:tr>")
        tblw = f'<w:tblW w:w="{sum(widths)}" w:type="dxa"/>' if widths else '<w:tblW w:w="0" w:type="auto"/>'
        xml = (f"<w:tbl {W}><w:tblPr><w:tblStyle w:val=\"TableGrid\"/>{tblw}"
               f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'
               f"</w:tblPr><w:tblGrid>{grid}</w:tblGrid>{''.join(trs)}</w:tbl>")
        el = self._add(xml)
        self.p("", after=0)  # spacer after table, as in the original
        return el

    # ---------- figures ----------
    def figure(self, path: str, width_in: float):
        par = self.doc.add_paragraph()  # inserted before sectPr, so order is preserved
        par.alignment = 1
        par.paragraph_format.keep_with_next = True
        par.add_run().add_picture(path, width=Inches(width_in))
        return par

    # ---------- equations ----------
    def mr(self, t: str, plain=False) -> str:
        sty = '<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ""
        col = f'<w:color w:val="{self.color}"/>' if self.color else ""
        return (f'<m:r>{sty}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/>{col}'
                f'<w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr><m:t xml:space="preserve">{escape(t)}</m:t></m:r>')

    @staticmethod
    def sub(base: str, s: str) -> str:
        return f"<m:sSub><m:e>{base}</m:e><m:sub>{s}</m:sub></m:sSub>"

    @staticmethod
    def sup(base: str, s: str) -> str:
        return f"<m:sSup><m:e>{base}</m:e><m:sup>{s}</m:sup></m:sSup>"

    @staticmethod
    def frac(n: str, d: str) -> str:
        return f"<m:f><m:num>{n}</m:num><m:den>{d}</m:den></m:f>"

    def v(self, name: str, s: str | None = None) -> str:
        """Variable with optional plain-text subscript, e.g. v('c','p')."""
        if s is None:
            return self.mr(name)
        return self.sub(self.mr(name), self.mr(s, plain=True))

    def eq(self, omml: str, number: str):
        tabs = [("center", TEXT_WIDTH // 2), ("right", TEXT_WIDTH)]
        xml = (f"<w:p {W} {M}>{self._ppr('left', 60, 60, False, tabs)}"
               f"<w:r>{self._rpr()}<w:tab/></w:r><m:oMath>{omml}</m:oMath>"
               f"<w:r>{self._rpr()}<w:tab/><w:t>({number})</w:t></w:r></w:p>")
        return self._add(xml)


def drop_unused_images(document):
    xml = document.element.xml
    for rid, rel in list(document.part.rels.items()):
        if rel.reltype.endswith("/image") and f'"{rid}"' not in xml:
            del document.part.rels[rid]
