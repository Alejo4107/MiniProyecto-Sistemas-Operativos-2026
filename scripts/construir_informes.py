"""Construye los Word y PDF de E4 (IEEE) y E5 desde los Markdown de docs/.

Uso: python3 scripts/construir_informes.py [ieee|e5]
Requiere python-docx, Pillow y LibreOffice (soffice) para el PDF.
"""
import re
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
INLINE = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*\s][^*]*\*)")


def set_cols(section, n, space_cm=0.6):
    pr = section._sectPr
    for c in pr.findall(qn("w:cols")):
        pr.remove(c)
    cols = OxmlElement("w:cols")
    cols.set(qn("w:num"), str(n))
    cols.set(qn("w:space"), str(int(space_cm * 567)))
    pr.append(cols)


def add_runs(par, text, font, size, base_bold=False, base_italic=False):
    for tok in INLINE.split(text):
        if not tok:
            continue
        bold, ital, code = base_bold, base_italic, False
        if tok.startswith("`") and tok.endswith("`"):
            tok, code = tok[1:-1], True
        elif tok.startswith("**") and tok.endswith("**"):
            tok, bold = tok[2:-2], True
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            tok, ital = tok[1:-1], True
        run = par.add_run(tok)
        run.bold, run.italic = bold, ital
        run.font.name = "Consolas" if code else font
        run.font.size = Pt(size - 1 if code else size)
        rpr = run._element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.append(fonts)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            fonts.set(qn(a), "Consolas" if code else font)


def shade(cell, color):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcpr.append(shd)


def cell_margins(table, dxa=40):
    tblpr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(dxa))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblpr.append(mar)


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


class Builder:
    def __init__(self, kind):
        self.kind = kind
        self.doc = Document()
        self.ieee = kind == "ieee"
        self.font = "Times New Roman"
        self.size = 9.5 if self.ieee else 11
        self.img_w = 8.4 if self.ieee else 15.5
        self.img_h = 7.0 if self.ieee else 9.5
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)
        m = 1.905 if self.ieee else 2.2
        sec.left_margin = sec.right_margin = Cm(m)
        sec.top_margin, sec.bottom_margin = Cm(1.9), Cm(2.2)
        st = self.doc.styles["Normal"]
        st.font.name, st.font.size = self.font, Pt(self.size)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), self.font)
        self.col_started = False
        self.in_wide = False

    # ---- helpers
    def par(self, text="", align=None, size=None, bold=False, italic=False, before=0, after=4, keep=False):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        pf.keep_with_next = keep
        if align is not None:
            p.alignment = align
        add_runs(p, text, self.font, size or self.size, bold, italic)
        return p

    def body(self, text):
        return self.par(text, WD_ALIGN_PARAGRAPH.JUSTIFY, after=4)

    def image(self, path, caption_alt=""):
        f = (DOCS / path).resolve()
        if not f.exists():
            self.par(f"[imagen no encontrada: {path}]", italic=True)
            return
        w, h = Image.open(f).size
        width = self.img_w
        if width * h / w > self.img_h:
            width = self.img_h * w / h
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(4), Pt(2)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(f), width=Cm(width))

    def is_wide(self, ncols):
        return self.ieee

    def one_col(self):
        sec = self.doc.add_section(WD_SECTION.CONTINUOUS)
        set_cols(sec, 1)

    def two_col(self):
        sec = self.doc.add_section(WD_SECTION.CONTINUOUS)
        set_cols(sec, 2)

    def table(self, rows):
        header, data = rows[0], rows[2:]
        ncols = len(header)
        wide = self.is_wide(ncols)
        fs = (7 if wide else 7.5) if self.ieee else (8 if ncols >= 7 else 9)
        avail = (17.8 if wide else 8.4) if self.ieee else 16.6
        t = self.doc.add_table(rows=1 + len(data), cols=ncols)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        cell_margins(t)
        weights = []
        for c in range(ncols):
            longest = max(len(re.sub(r"[`*]", "", (r + [""] * ncols)[c])) for r in [header] + data)
            weights.append(max(6, min(42, longest)))
        tot = sum(weights)
        widths = [Cm(avail * w / tot) for w in weights]
        for r, row in enumerate([header] + data):
            row = (row + [""] * ncols)[:ncols]
            for c, txt in enumerate(row):
                cell = t.cell(r, c)
                cell.width = widths[c]
                cell.text = ""
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                add_runs(p, txt, self.font, fs, base_bold=(r == 0))
                if r == 0:
                    shade(cell, "D9D9D9")
        self.par("", after=2, size=4)

    # ---- render
    def render(self, md):
        lines = md.splitlines()
        i, n = 0, len(lines)
        in_cover = False
        title_done = False
        while i < n:
            ln = lines[i]
            st = ln.strip()
            if not st:
                i += 1
                continue
            if self.ieee and self.col_started and not self.in_wide and (st.startswith("**Tabla") or st.startswith("| ")):
                j = i + (0 if st.startswith("|") else 1)
                while j < n and not lines[j].strip():
                    j += 1
                if j < n and lines[j].strip().startswith("|") :
                    self.one_col()
                    self.in_wide = True
            if st.startswith("|"):
                rows = []
                while i < n and lines[i].strip().startswith("|"):
                    rows.append(split_row(lines[i]))
                    i += 1
                if self.in_wide:
                    self.table(rows)
                    self.two_col()
                    self.in_wide = False
                else:
                    self.table(rows)
                continue
            m = re.match(r"!\[[^\]]*\]\(([^)]+)\)", st)
            if m:
                self.image(m.group(1))
                i += 1
                continue
            if st.startswith("# "):
                title = st[2:]
                if self.ieee:
                    self.par(title, WD_ALIGN_PARAGRAPH.CENTER, 20, after=8)
                    title_done = True
                else:
                    self.par("", after=60)
                    self.par("SERVIDOR DE APLICACIONES BAJO ESTRÉS", WD_ALIGN_PARAGRAPH.CENTER, 24, True, after=8)
                    self.par(title, WD_ALIGN_PARAGRAPH.CENTER, 14, after=24)
                i += 1
                continue
            if st.startswith("## "):
                h = st[3:]
                if not self.ieee and h == "Portada":
                    in_cover = True
                    i += 1
                    continue
                if in_cover:
                    self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
                    in_cover = False
                if self.ieee:
                    if not self.col_started and h != "Resumen":
                        pass
                    if not self.col_started:
                        sec = self.doc.add_section(WD_SECTION.CONTINUOUS)
                        set_cols(sec, 2)
                        self.col_started = True
                    if h != "Resumen":
                        self.par(h.upper(), WD_ALIGN_PARAGRAPH.CENTER, 9.5, before=8, after=3, keep=True)
                else:
                    self.par(h, size=14, bold=True, before=14, after=6, keep=True)
                i += 1
                continue
            if st.startswith("### "):
                h = st[4:]
                if self.ieee:
                    self.par(h, size=9.5, italic=True, before=4, after=2, keep=True)
                else:
                    self.par(h, size=12, bold=True, before=10, after=4, keep=True)
                i += 1
                continue
            if st.startswith(">"):
                self.par(st.lstrip("> "), WD_ALIGN_PARAGRAPH.JUSTIFY, self.size - 1.5, italic=True, after=6)
                i += 1
                continue
            if in_cover:
                self.par(st, WD_ALIGN_PARAGRAPH.CENTER, 12, after=6)
                i += 1
                continue
            if self.ieee and not self.col_started:
                # bloque de autoría antes del Resumen (a una columna)
                if st.startswith("**Autores:**"):
                    self.par(st.replace("**Autores:**", "").strip(), WD_ALIGN_PARAGRAPH.CENTER, 11, after=2)
                elif st.startswith("**Afiliación:**"):
                    self.par(st.replace("**Afiliación:**", "").strip(), WD_ALIGN_PARAGRAPH.CENTER, 10, italic=True, after=1)
                elif st.startswith("**Asignatura:**"):
                    self.par(st.replace("**Asignatura:**", "").strip(), WD_ALIGN_PARAGRAPH.CENTER, 10, italic=True, after=1)
                elif st.startswith("**Docente:**"):
                    self.par(st.replace("**Docente:**", "").strip(), WD_ALIGN_PARAGRAPH.CENTER, 10, italic=True, after=8)
                else:
                    self.par(st, WD_ALIGN_PARAGRAPH.CENTER, 9, italic=True, after=4)
                i += 1
                continue
            if re.match(r"^(\d+\.|-)\s", st):
                mark = re.match(r"^(\d+\.|-)\s", st).group(1)
                text = st[len(mark):].strip()
                p = self.par(("• " if mark == "-" else mark + " ") + text, WD_ALIGN_PARAGRAPH.JUSTIFY, after=2)
                p.paragraph_format.left_indent = Cm(0.5)
                p.paragraph_format.first_line_indent = Cm(-0.4)
                i += 1
                continue
            if self.ieee and st.startswith("**Palabras clave:**"):
                self.par(st, WD_ALIGN_PARAGRAPH.JUSTIFY, italic=True, after=6)
                i += 1
                continue
            if self.ieee and not self.abstract_done() and lines[i - 1:i] and False:
                pass
            # fin de párrafo con dos espacios (referencias): cada línea es un párrafo
            if ln.endswith("  ") or re.match(r"^\[\d+\]", st):
                self.par(st, WD_ALIGN_PARAGRAPH.LEFT if not self.ieee else WD_ALIGN_PARAGRAPH.JUSTIFY, self.size - 0.5, after=2)
            elif st.startswith("**Fig.") or st.startswith("**Figura") or st.startswith("**Tabla"):
                self.par(st, WD_ALIGN_PARAGRAPH.JUSTIFY if self.ieee else WD_ALIGN_PARAGRAPH.LEFT, self.size - 1, after=6)
            elif self.ieee and lines[i - 2:i - 1] == ["## Resumen"]:
                self.par("Resumen—" + st, WD_ALIGN_PARAGRAPH.JUSTIFY, bold=True, italic=True, after=4)
            else:
                self.body(st)
            i += 1

    def abstract_done(self):
        return True

    def footer(self, text):
        for sec in self.doc.sections:
            sec.footer.is_linked_to_previous = False
            p = sec.footer.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run()
            for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
                if tag:
                    el = OxmlElement("w:fldChar")
                    el.set(qn("w:fldCharType"), tag)
                else:
                    el = OxmlElement("w:instrText")
                    el.set(qn("xml:space"), "preserve")
                    el.text = txt
                run._r.append(el)
            run.font.size = Pt(8)
        if text:
            hdr = self.doc.sections[0].header
            hdr.is_linked_to_previous = False
            hp = hdr.paragraphs[0]
            hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = hp.add_run(text)
            r.font.size = Pt(8)
            r.font.name = self.font


def build(kind):
    src = DOCS / ("INFORME_IEEE_BASE.md" if kind == "ieee" else "INFORME_EVIDENCIAS_BASE.md")
    out = DOCS / ("Informe_IEEE_Servidor_Bajo_Estres.docx" if kind == "ieee" else "Informe_Evidencias_E5.docx")
    b = Builder(kind)
    md = src.read_text(encoding="utf-8")
    md = md.split("**Control final:**")[0]
    b.render(md)
    b.footer("" if kind == "ieee" else "Servidor de Aplicaciones Bajo Estrés · Informe de evidencias (E5) · Sistemas Operativos 2026")
    b.doc.save(out)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(DOCS), str(out)],
                   check=True, capture_output=True, timeout=300)
    print(out, out.with_suffix(".pdf"))


if __name__ == "__main__":
    for k in (sys.argv[1:] or ["ieee", "e5"]):
        build(k)

# Regeneración final de informes: versión actualizada desde los Markdown de docs/.
