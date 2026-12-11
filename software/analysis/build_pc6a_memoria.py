# -*- coding: utf-8 -*-
"""
Constructor de la Memoria Técnica Final del Proyecto (PC6-A · Formato APA 7.ª Ed.)
Proyecto KNTX — Sistema Wearable de Captura de Movimiento Inercial de 4 Nodos.
Identidad Visual Oficial: KNTX Dirección B · Laboratorio Editorial · Paleta Petróleo.
- Redacción estricta en tercera persona, voz pasiva y tiempo pasado (APA 7.ª Ed.).
- Campos automáticos nativos de Word para Tabla de Contenido, Índice de Figuras e Índice de Tablas.
- Figuras de ancho completo (7.35 in) con fotografías reales sin fondo y datos crudos (55,735 muestras).
"""

import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

REPO     = r"c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU"
PC5_FIG  = os.path.join(REPO, "docs", "evidencias", "pc5_figuras")
PC6_FIG  = os.path.join(REPO, "docs", "evidencias", "pc6_figuras")
LOGO     = os.path.join(REPO, "docs", "evidencias", "app-iphone", "AppIcon.png")
OUT_DOCX = os.path.join(REPO, "docs", "reportes", "PC6A_Memoria_Tecnica_APA_KNTX.docx")

# Paleta Oficial KNTX
HEX_PETROLEO  = "0F4C5C"
HEX_PET_OSC   = "0A3742"
HEX_TRAZO     = "5E9C9A"
HEX_NIEBLA    = "CFE1DC"
HEX_NIEBLA_LT = "E6F0ED"
HEX_PAPEL     = "F1EFEA"
HEX_TARJETA   = "F8F7F3"
HEX_BORDE     = "D9D5CC"
HEX_OCRE      = "A87A12"
HEX_OCRE_LT   = "F9F3E3"
HEX_ARCILLA   = "C4561E"

RGB_PETROLEO  = RGBColor(0x0F, 0x4C, 0x5C)
RGB_PET_OSC   = RGBColor(0x0A, 0x37, 0x42)
RGB_TRAZO     = RGBColor(0x5E, 0x9C, 0x9A)
RGB_MENTA     = RGBColor(0x8F, 0xD0, 0xC8)
RGB_TINTA     = RGBColor(0x11, 0x11, 0x11)
RGB_GRIS      = RGBColor(0x55, 0x55, 0x55)
RGB_OCRE      = RGBColor(0xA8, 0x7A, 0x12)
RGB_ARCILLA   = RGBColor(0xC4, 0x56, 0x1E)
RGB_WHITE     = RGBColor(0xFF, 0xFF, 0xFF)


# ============================================================================
# UTILIDADES XML WORD / APA 7.ª ED.
# ============================================================================
def set_cell_shading(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top=65, bottom=65, left=95, right=95):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcMar")):
        tcPr.remove(old)
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_borders(cell, **kwargs):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcBorders")):
        tcPr.remove(old)
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        if edge in kwargs and kwargs[edge] is not None:
            spec = kwargs[edge]
            b = OxmlElement(f"w:{edge}")
            b.set(qn("w:val"), spec.get("val", "single"))
            b.set(qn("w:sz"), str(spec.get("sz", 4)))
            b.set(qn("w:space"), "0")
            b.set(qn("w:color"), spec.get("color", HEX_BORDE))
            tcBorders.append(b)
    tcPr.append(tcBorders)


def set_table_borders_apa(table):
    """Bordes horizontales limpios estilo APA 7.ª Ed. en paleta KNTX."""
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="12" w:space="0" w:color="{HEX_PET_OSC}"/>'
        f'<w:bottom w:val="single" w:sz="12" w:space="0" w:color="{HEX_PET_OSC}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDE}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_table_fixed_widths(table, col_widths_in):
    s = sum(col_widths_in)
    if abs(s - 7.0) < 0.05:
        scale = 7.40 / s
        col_widths_in = [w * scale for w in col_widths_in]
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    total_twips = int(round(sum(col_widths_in) * 1440))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_twips}" w:type="dxa"/>'))
    tblGrid = table._tbl.tblGrid
    if tblGrid is not None:
        for ch in list(tblGrid):
            tblGrid.remove(ch)
        for w in col_widths_in:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(int(round(w * 1440))))
            tblGrid.append(gc)
    for row in table.rows:
        for cell, w in zip(row.cells, col_widths_in):
            tcPr = cell._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(int(round(w * 1440))))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)


def set_row_cant_split(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def set_row_header(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def add_field(p, instr, font_name="Consolas", font_pt=8.0, color_rgb=RGB_PETROLEO, bold=False):
    for ftype in ("begin", None, "separate", "end"):
        r = p.add_run()
        r.font.name = font_name
        r.font.size = Pt(font_pt)
        r.font.bold = bold
        r.font.color.rgb = color_rgb
        if ftype is None:
            r._r.append(parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {instr} </w:instrText>'))
        else:
            r._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="{ftype}"/>'))


def add_toc_field(doc, instr, placeholder):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(6)
    r1 = p.add_run()
    r1._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin" w:dirty="true"/>'))
    r2 = p.add_run()
    r2._r.append(parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {instr} </w:instrText>'))
    r3 = p.add_run()
    r3._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>'))
    r4 = p.add_run(placeholder)
    r4.font.name = "Segoe UI"; r4.font.size = Pt(9.0); r4.font.color.rgb = RGB_GRIS
    r5 = p.add_run()
    r5._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>'))
    return p


def set_paragraph_bottom_border(p, color=HEX_PETROLEO, sz=10):
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/></w:pBdr>'
    ))


# ============================================================================
# COMPONENTES EDITORIALES APA + KNTX
# ============================================================================
def configure_styles(doc):
    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10.0)
    normal.font.color.rgb = RGB_TINTA

    h1 = doc.styles["Heading 1"]
    h1.font.name = "Segoe UI"
    h1.font.size = Pt(13.5)
    h1.font.bold = True
    h1.font.color.rgb = RGB_PET_OSC
    h1.paragraph_format.space_before = Pt(14)
    h1.paragraph_format.space_after = Pt(6)
    h1.paragraph_format.keep_with_next = True

    h2 = doc.styles["Heading 2"]
    h2.font.name = "Segoe UI"
    h2.font.size = Pt(11.2)
    h2.font.bold = True
    h2.font.color.rgb = RGB_PETROLEO
    h2.paragraph_format.space_before = Pt(10)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.keep_with_next = True

    # Estilos compactos de TOC para que cada índice luzca limpio sin páginas casi vacías
    for st_name in ("TOC 1", "TOC 2", "Table of Figures"):
        try:
            st = doc.styles[st_name]
            st.font.name = "Segoe UI"
            st.font.size = Pt(8.6 if st_name != "TOC 1" else 9.0)
            st.paragraph_format.space_before = Pt(0)
            st.paragraph_format.space_after = Pt(1.2)
            st.paragraph_format.line_spacing = 1.04
        except Exception:
            pass

    # Configurar actualización automática de campos al abrir
    settings = doc.settings.element
    settings.append(parse_xml(f'<w:updateFields {nsdecls("w")} w:val="true"/>'))


def add_h1(doc, text, underline=True):
    p = doc.add_paragraph(style="Heading 1")
    r = p.add_run(text)
    r.font.name = "Segoe UI"; r.font.size = Pt(13.5); r.font.bold = True; r.font.color.rgb = RGB_PET_OSC
    if underline:
        set_paragraph_bottom_border(p, color=HEX_PETROLEO, sz=10)
    return p


def add_h2(doc, text):
    p = doc.add_paragraph(style="Heading 2")
    r = p.add_run(text)
    r.font.name = "Segoe UI"; r.font.size = Pt(11.2); r.font.bold = True; r.font.color.rgb = RGB_PETROLEO
    return p


def add_body(doc, text, bold_prefix="", space_after=5.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.18
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Segoe UI"; rb.font.size = Pt(10.0); rb.font.bold = True; rb.font.color.rgb = RGB_PET_OSC
    r = p.add_run(text)
    r.font.name = "Segoe UI"; r.font.size = Pt(10.0); r.font.color.rgb = RGB_TINTA
    return p


def add_bullet(doc, bold_prefix, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.24)
    p.paragraph_format.first_line_indent = Inches(-0.14)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3.5)
    rd = p.add_run("▪  ")
    rd.font.name = "Segoe UI"; rd.font.size = Pt(9.0); rd.font.color.rgb = RGB_PETROLEO
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Segoe UI"; rb.font.size = Pt(9.8); rb.font.bold = True; rb.font.color.rgb = RGB_PET_OSC
    r = p.add_run(text)
    r.font.name = "Segoe UI"; r.font.size = Pt(9.8); r.font.color.rgb = RGB_TINTA
    return p


def add_equation(doc, eq_text, eq_num):
    """Ecuación centrada con numeración alineada a la derecha (1), (2)..."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_widths(tbl, [6.65, 0.75])
    set_row_cant_split(tbl.rows[0])
    c0, c1 = tbl.rows[0].cells
    set_cell_shading(c0, HEX_TARJETA)
    set_cell_shading(c1, HEX_TARJETA)
    set_cell_margins(c0, top=70, bottom=70, left=140, right=60)
    set_cell_margins(c1, top=70, bottom=70, left=40, right=100)
    set_cell_borders(c0, left={"val": "single", "sz": 14, "color": HEX_TRAZO},
                     top={"val": "single", "sz": 4, "color": HEX_BORDE},
                     bottom={"val": "single", "sz": 4, "color": HEX_BORDE})
    set_cell_borders(c1, right={"val": "single", "sz": 4, "color": HEX_BORDE},
                     top={"val": "single", "sz": 4, "color": HEX_BORDE},
                     bottom={"val": "single", "sz": 4, "color": HEX_BORDE})
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_after = Pt(0)
    r0 = p0.add_run(eq_text)
    r0.font.name = "Cambria Math"; r0.font.size = Pt(10.5); r0.font.color.rgb = RGB_PET_OSC
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_after = Pt(0)
    r1 = p1.add_run(f"({eq_num})")
    r1.font.name = "Consolas"; r1.font.size = Pt(9.5); r1.font.bold = True; r1.font.color.rgb = RGB_PETROLEO
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0); sp.paragraph_format.space_after = Pt(4)


def add_callout(doc, title, lines, accent_hex=HEX_PETROLEO, bg_hex=HEX_PAPEL, title_rgb=RGB_PET_OSC):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_widths(tbl, [7.40])
    set_row_cant_split(tbl.rows[0])
    c = tbl.cell(0, 0)
    set_cell_shading(c, bg_hex)
    set_cell_margins(c, top=100, bottom=100, left=160, right=140)
    set_cell_borders(
        c,
        top={"val": "single", "sz": 4, "color": HEX_BORDE},
        bottom={"val": "single", "sz": 4, "color": HEX_BORDE},
        right={"val": "single", "sz": 4, "color": HEX_BORDE},
        left={"val": "single", "sz": 24, "color": accent_hex},
    )
    p0 = c.paragraphs[0]
    p0.paragraph_format.space_after = Pt(3)
    rt = p0.add_run(title.upper())
    rt.font.name = "Consolas"; rt.font.size = Pt(8.8); rt.font.bold = True; rt.font.color.rgb = title_rgb
    for i, ln in enumerate(lines):
        p = c.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.14
        p.paragraph_format.space_after = Pt(2.5 if i < len(lines) - 1 else 0)
        r = p.add_run(ln)
        r.font.name = "Segoe UI"; r.font.size = Pt(9.2); r.font.color.rgb = RGB_TINTA
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(4)


def add_apa_table(doc, title, headers, rows, col_widths, nota=None, font_pt=8.3):
    """Tabla APA 7.ª Ed.: 'Tabla X' (SEQ Tabla) + título cursiva arriba + Nota. abajo."""
    p_lbl = doc.add_paragraph(style="Caption")
    p_lbl.paragraph_format.space_before = Pt(8)
    p_lbl.paragraph_format.space_after = Pt(1)
    p_lbl.paragraph_format.keep_with_next = True
    r_pre = p_lbl.add_run("Tabla ")
    r_pre.font.name = "Segoe UI"; r_pre.font.size = Pt(9.5); r_pre.font.bold = True; r_pre.font.color.rgb = RGB_PET_OSC
    add_field(p_lbl, "SEQ Tabla \\* ARABIC", font_name="Segoe UI", font_pt=9.5, color_rgb=RGB_PET_OSC, bold=True)
    r_sep = p_lbl.add_run(". ")
    r_sep.font.name = "Segoe UI"; r_sep.font.size = Pt(9.5); r_sep.font.bold = True; r_sep.font.color.rgb = RGB_PET_OSC
    r_tit = p_lbl.add_run(title)
    r_tit.font.name = "Segoe UI"; r_tit.font.size = Pt(9.4); r_tit.font.italic = True; r_tit.font.bold = False; r_tit.font.color.rgb = RGB_TINTA

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders_apa(tbl)

    hdr_row = tbl.rows[0]
    set_row_header(hdr_row)
    set_row_cant_split(hdr_row)
    for j, htxt in enumerate(headers):
        c = hdr_row.cells[j]
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(c, HEX_PET_OSC)
        set_cell_margins(c, top=80, bottom=80, left=85, right=85)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.06
        p.paragraph_format.keep_with_next = True
        r = p.add_run(htxt)
        r.font.name = "Segoe UI"; r.font.size = Pt(font_pt); r.font.bold = True; r.font.color.rgb = RGB_WHITE

    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        set_row_cant_split(row)
        is_total = any(isinstance(x, str) and x.startswith("TOTAL") for x in rdata[:2])
        bg = HEX_NIEBLA_LT if is_total else (HEX_TARJETA if i % 2 == 1 else "FFFFFF")
        for j, val in enumerate(rdata):
            c = row.cells[j]
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(c, bg)
            set_cell_margins(c, top=62, bottom=62, left=85, right=85)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            txt = str(val)
            r = p.add_run(txt)
            r.font.name = "Segoe UI"; r.font.size = Pt(font_pt)
            if is_total or j == 0:
                r.font.bold = True; r.font.color.rgb = RGB_PET_OSC
            elif txt.startswith("CUMPLE") or txt == "Sí":
                r.font.bold = True; r.font.color.rgb = RGB_PETROLEO
            elif "PARCIAL" in txt or "PENDIENTE" in txt:
                r.font.bold = True; r.font.color.rgb = RGB_OCRE
            else:
                r.font.color.rgb = RGB_TINTA

    set_table_fixed_widths(tbl, col_widths)
    if nota:
        pn = doc.add_paragraph()
        pn.paragraph_format.space_before = Pt(3)
        pn.paragraph_format.space_after = Pt(7)
        pn.paragraph_format.line_spacing = 1.10
        rn1 = pn.add_run("Nota. ")
        rn1.font.name = "Segoe UI"; rn1.font.size = Pt(8.4); rn1.font.italic = True; rn1.font.color.rgb = RGB_GRIS
        rn2 = pn.add_run(nota)
        rn2.font.name = "Segoe UI"; rn2.font.size = Pt(8.4); rn2.font.color.rgb = RGB_GRIS
    else:
        sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(5)
    return tbl


def add_apa_figure(doc, img_path, title, nota, width_in=7.35):
    """Figura APA 7.ª Ed.: 'Figura X' (SEQ Figura) + título arriba + imagen grande + Nota. abajo."""
    p_lbl = doc.add_paragraph(style="Caption")
    p_lbl.paragraph_format.space_before = Pt(8)
    p_lbl.paragraph_format.space_after = Pt(2)
    p_lbl.paragraph_format.keep_with_next = True
    r_pre = p_lbl.add_run("Figura ")
    r_pre.font.name = "Segoe UI"; r_pre.font.size = Pt(9.5); r_pre.font.bold = True; r_pre.font.color.rgb = RGB_PET_OSC
    add_field(p_lbl, "SEQ Figura \\* ARABIC", font_name="Segoe UI", font_pt=9.5, color_rgb=RGB_PET_OSC, bold=True)
    r_sep = p_lbl.add_run(". ")
    r_sep.font.name = "Segoe UI"; r_sep.font.size = Pt(9.5); r_sep.font.bold = True; r_sep.font.color.rgb = RGB_PET_OSC
    r_tit = p_lbl.add_run(title)
    r_tit.font.name = "Segoe UI"; r_tit.font.size = Pt(9.4); r_tit.font.italic = True; r_tit.font.bold = False; r_tit.font.color.rgb = RGB_TINTA

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(2)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_path, width=Inches(width_in))

    pn = doc.add_paragraph()
    pn.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pn.paragraph_format.space_before = Pt(1)
    pn.paragraph_format.space_after = Pt(7)
    pn.paragraph_format.line_spacing = 1.10
    rn1 = pn.add_run("Nota. ")
    rn1.font.name = "Segoe UI"; rn1.font.size = Pt(8.4); rn1.font.italic = True; rn1.font.color.rgb = RGB_GRIS
    rn2 = pn.add_run(nota)
    rn2.font.name = "Segoe UI"; rn2.font.size = Pt(8.4); rn2.font.color.rgb = RGB_GRIS


# ============================================================================
# CONSTRUCCIÓN DE LA MEMORIA TÉCNICA PC6-A
# ============================================================================
def build_pc6a():
    doc = Document()
    configure_styles(doc)

    # Página Carta con márgenes amplios (0.55 in izq/der -> 7.40 in útiles)
    for sec in doc.sections:
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11.0)
        sec.top_margin = Inches(0.65)
        sec.bottom_margin = Inches(0.65)
        sec.left_margin = Inches(0.55)
        sec.right_margin = Inches(0.55)
        sec.different_first_page_header_footer = True

        # Encabezado interior
        hdr = sec.header
        hp = hdr.paragraphs[0]
        htbl = hdr.add_table(rows=1, cols=2, width=Inches(7.40))
        set_table_fixed_widths(htbl, [4.65, 2.75])
        c0, c1 = htbl.rows[0].cells
        set_cell_margins(c0, top=0, bottom=35, left=0, right=0)
        set_cell_margins(c1, top=0, bottom=35, left=0, right=0)
        set_cell_borders(c0, bottom={"val": "single", "sz": 6, "color": HEX_NIEBLA})
        set_cell_borders(c1, bottom={"val": "single", "sz": 6, "color": HEX_NIEBLA})
        r0 = c0.paragraphs[0].add_run("KNTX: MEMORIA TÉCNICA DEL PROYECTO (PC6-A · APA 7.ª ED.)")
        r0.font.name = "Consolas"; r0.font.size = Pt(7.8); r0.font.color.rgb = RGB_GRIS
        p1 = c1.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r1 = p1.add_run("UNIVERSIDAD MODELO · PROYECTOS VII")
        r1.font.name = "Consolas"; r1.font.size = Pt(7.8); r1.font.bold = True; r1.font.color.rgb = RGB_PETROLEO
        hp._element.getparent().remove(hp._element)

        # Pie interior con Página X de Y (una sola línea limpia)
        ftr = sec.footer
        fp = ftr.paragraphs[0]
        ftbl = ftr.add_table(rows=1, cols=2, width=Inches(7.40))
        set_table_fixed_widths(ftbl, [6.05, 1.35])
        fc0, fc1 = ftbl.rows[0].cells
        set_cell_margins(fc0, top=35, bottom=0, left=0, right=0)
        set_cell_margins(fc1, top=35, bottom=0, left=0, right=0)
        set_cell_borders(fc0, top={"val": "single", "sz": 4, "color": HEX_BORDE})
        set_cell_borders(fc1, top={"val": "single", "sz": 4, "color": HEX_BORDE})
        fr0 = fc0.paragraphs[0].add_run("KNTX · La nueva forma de moverte  ·  github.com/herzyael18-collab/KNTX-Biomechanics-IMU (v3-AsBuilt)")
        fr0.font.name = "Consolas"; fr0.font.size = Pt(7.3); fr0.font.color.rgb = RGB_GRIS
        fp1 = fc1.paragraphs[0]; fp1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r_pg = fp1.add_run("Página "); r_pg.font.name = "Consolas"; r_pg.font.size = Pt(7.8); r_pg.font.color.rgb = RGB_GRIS
        add_field(fp1, "PAGE", "Consolas", 7.8, RGB_PETROLEO, True)
        r_de = fp1.add_run(" de "); r_de.font.name = "Consolas"; r_de.font.size = Pt(7.8); r_de.font.color.rgb = RGB_GRIS
        add_field(fp1, "NUMPAGES", "Consolas", 7.8, RGB_PETROLEO, True)
        fp._element.getparent().remove(fp._element)

    # ========================================================================
    # PORTADA INSTITUCIONAL KNTX (PÁGINA 1 — ESTILO EJECUTIVO CON PROTOTIPO SIN FONDO)
    # ========================================================================
    banner = doc.add_table(rows=1, cols=2)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_widths(banner, [1.25, 6.15])
    set_row_cant_split(banner.rows[0])
    bc0, bc1 = banner.rows[0].cells
    set_cell_shading(bc0, HEX_PET_OSC); set_cell_shading(bc1, HEX_PET_OSC)
    set_cell_margins(bc0, top=140, bottom=140, left=140, right=60)
    set_cell_margins(bc1, top=140, bottom=140, left=60, right=140)
    bc0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    bc1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    bp0 = bc0.paragraphs[0]; bp0.alignment = WD_ALIGN_PARAGRAPH.CENTER; bp0.paragraph_format.space_after = Pt(0)
    if os.path.exists(LOGO):
        bp0.add_run().add_picture(LOGO, width=Inches(0.92))
    bp1 = bc1.paragraphs[0]; bp1.paragraph_format.space_after = Pt(2)
    br1 = bp1.add_run("UNIVERSIDAD MODELO  ·  ESCUELA DE INGENIERÍA")
    br1.font.name = "Consolas"; br1.font.size = Pt(9.2); br1.font.bold = True; br1.font.color.rgb = RGB_MENTA
    bp2 = bc1.add_paragraph(); bp2.paragraph_format.space_after = Pt(2)
    br2 = bp2.add_run("INGENIERÍA MECATRÓNICA  ·  7.° SEMESTRE  ·  25781 PROYECTOS VII (MODELO D+i / CDIO)")
    br2.font.name = "Consolas"; br2.font.size = Pt(8.0); br2.font.color.rgb = RGB_WHITE
    bp3 = bc1.add_paragraph(); bp3.paragraph_format.space_after = Pt(0)
    br3 = bp3.add_run("KNTX  —  LA NUEVA FORMA DE MOVERTE")
    br3.font.name = "Segoe UI"; br3.font.size = Pt(14.0); br3.font.bold = True; br3.font.color.rgb = RGB_WHITE

    pk = doc.add_paragraph()
    pk.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pk.paragraph_format.space_before = Pt(14); pk.paragraph_format.space_after = Pt(4)
    rk = pk.add_run("MEMORIA TÉCNICA FINAL DEL PROYECTO (PC6-A · FORMATO APA 7.ª ED.)")
    rk.font.name = "Consolas"; rk.font.size = Pt(9.6); rk.font.bold = True; rk.font.color.rgb = RGB_PETROLEO

    pt = doc.add_paragraph()
    pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pt.paragraph_format.space_before = Pt(0); pt.paragraph_format.space_after = Pt(5)
    rt = pt.add_run("KNTX: Sistema Wearable de Captura de Movimiento\nInercial de Cuatro Nodos para Biomecánica del Corredor")
    rt.font.name = "Segoe UI"; rt.font.size = Pt(19.5); rt.font.bold = True; rt.font.color.rgb = RGB_PET_OSC

    ps = doc.add_paragraph()
    ps.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ps.paragraph_format.space_before = Pt(0); ps.paragraph_format.space_after = Pt(10)
    ps.paragraph_format.line_spacing = 1.15
    rs = ps.add_run(
        "Arquitectura Híbrida SPI 3 MHz (BNO085 + 3× BMI160), Gateway Dual-Core ESP32-S3, Cinemática Sagital Inmune a Deriva "
        "de Yaw (Seel 2014), Aplicación Nativa iOS BLE 5.0, Validación en Campo y Divulgación en Expotrónica 2026"
    )
    rs.font.name = "Segoe UI"; rs.font.size = Pt(9.8); rs.font.italic = True; rs.font.color.rgb = RGB_GRIS

    # Imagen HERO de portada (3 módulos PETG reales sin fondo)
    p_hero = doc.add_paragraph()
    p_hero.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_hero.paragraph_format.space_before = Pt(2); p_hero.paragraph_format.space_after = Pt(10)
    p_hero.add_run().add_picture(os.path.join(PC6_FIG, "fig_pc6_00_portada_hero.png"), width=Inches(7.35))

    # Tabla institucional de portada (sin numerar como Tabla de datos)
    meta = [
        ("Asignatura y Marco:", "25781 Proyectos VII — Modelo D+i (Fase III: Operar · Marco Educativo CDIO)"),
        ("Docente Titular:", "Dr. Rodrigo Daniel Solís Ortega (rodrigo.solis@modelo.edu.mx)"),
        ("Integrantes (Proyecto 10):", "Yael Alejandro Yah Hernández (15234422@modelo.edu.mx)\nJorge Carlos Contreras Rodríguez (15233640@modelo.edu.mx)"),
        ("Categoría / Arquetipo:", "Categoría E — Biomecatrónica  |  Arquetipo C (Sistemas Embebidos, Biomédicos e IoT)"),
        ("Versión Consolidada:", "Prototipo As-Built v3.1 (4 módulos PETG · 55,735 muestras .CSV · App iOS SwiftUI)"),
        ("Repositorio Congelado:", "https://github.com/herzyael18-collab/KNTX-Biomechanics-IMU  (Etiqueta: v3-AsBuilt)"),
        ("Video Continuo As-Built:", "https://youtube.com/shorts/xYuzkdGX-VQ  (0:49 sin cortes · Acceso por enlace)"),
        ("Sede y Fecha de Cierre:", "Mérida, Yucatán, México  ·  Diciembre de 2026"),
    ]
    mtbl = doc.add_table(rows=len(meta), cols=2)
    mtbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders_apa(mtbl)
    for i, (k, v) in enumerate(meta):
        row = mtbl.rows[i]
        set_row_cant_split(row)
        bg = HEX_TARJETA if i % 2 == 1 else "FFFFFF"
        for j, txt in enumerate((k, v)):
            c = row.cells[j]
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(c, bg)
            set_cell_margins(c, top=52, bottom=52, left=95, right=95)
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.08
            r = p.add_run(txt)
            r.font.name = "Segoe UI"; r.font.size = Pt(8.8)
            if j == 0:
                r.font.bold = True; r.font.color.rgb = RGB_PET_OSC
            else:
                r.font.color.rgb = RGB_TINTA
    set_table_fixed_widths(mtbl, [1.85, 5.55])

    doc.add_page_break()

    # ========================================================================
    # PÁGINA 2–3: TABLA DE CONTENIDO, ÍNDICE DE FIGURAS E ÍNDICE DE TABLAS
    # ========================================================================
    p_toc_h = doc.add_paragraph()
    p_toc_h.paragraph_format.space_after = Pt(6)
    rtoc = p_toc_h.add_run("Tabla de Contenido")
    rtoc.font.name = "Segoe UI"; rtoc.font.size = Pt(14.5); rtoc.font.bold = True; rtoc.font.color.rgb = RGB_PET_OSC
    set_paragraph_bottom_border(p_toc_h, color=HEX_PETROLEO, sz=10)
    add_toc_field(doc, 'TOC \\o "1-2" \\h \\z \\u', "Tabla de Contenido automática (se actualiza en Word).")

    doc.add_page_break()

    p_fig_h = doc.add_paragraph()
    p_fig_h.paragraph_format.space_after = Pt(6)
    rfh = p_fig_h.add_run("Índice de Figuras")
    rfh.font.name = "Segoe UI"; rfh.font.size = Pt(13.5); rfh.font.bold = True; rfh.font.color.rgb = RGB_PET_OSC
    set_paragraph_bottom_border(p_fig_h, color=HEX_TRAZO, sz=8)
    add_toc_field(doc, 'TOC \\h \\z \\c "Figura"', "Índice de Figuras automático (se actualiza en Word).")

    p_tbl_h = doc.add_paragraph()
    p_tbl_h.paragraph_format.space_before = Pt(12); p_tbl_h.paragraph_format.space_after = Pt(6)
    rth = p_tbl_h.add_run("Índice de Tablas")
    rth.font.name = "Segoe UI"; rth.font.size = Pt(13.5); rth.font.bold = True; rth.font.color.rgb = RGB_PET_OSC
    set_paragraph_bottom_border(p_tbl_h, color=HEX_TRAZO, sz=8)
    add_toc_field(doc, 'TOC \\h \\z \\c "Tabla"', "Índice de Tablas automático (se actualiza en Word).")

    doc.add_page_break()

    # ========================================================================
    # RESUMEN (ABSTRACT EN ESPAÑOL — ~250 PALABRAS, VOZ PASIVA / PASADO)
    # ========================================================================
    add_h1(doc, "Resumen")
    add_body(
        doc,
        "La evaluación cuantitativa de la cinemática de extremidad inferior en corredores resulta determinante para "
        "prevenir lesiones por sobreuso, las cuales representan hasta el 55% de las incidencias deportivas asociadas a "
        "técnica inadecuada y sobrecarga repetitiva. Sin embargo, los sistemas ópticos de laboratorio y los trajes "
        "inerciales comerciales como Movella Xsens MVN Awinda superan los $240,000 MXN y restringen la medición fuera "
        "del entorno real de entrenamiento. El objetivo del presente proyecto consistió en concebir, diseñar, "
        "manufacturar, integrar y validar experimentalmente KNTX, un sistema wearable de captura de movimiento inercial "
        "de bajo costo con transmisión inalámbrica a 100 Hz sostenidos hacia una aplicación móvil nativa. "
        "Metodológicamente se aplicó el marco educativo CDIO y el Modelo D+i de la Universidad Modelo, consolidando "
        "una arquitectura híbrida de cuatro módulos autónomos en batería LiPo (3.7 V, 400 mAh) encapsulados en PETG "
        "impreso por FDM: un nodo tibial con Bosch BNO085 y tres módulos (lumbar, fémur y pie) con Bosch BMI160 "
        "operados por bus SPI a 3 MHz, interconectados mediante ESP-NOW hacia un Gateway Dual-Core ESP32-S3 (80 MHz) "
        "que ejecutó proyección sagital inmune a deriva de yaw y transmisión BLE 5.0 hacia la aplicación iOS KNTX "
        "(SwiftUI). En pruebas verificables (55,735 muestras crudas en formato .CSV), el sistema acreditó 399.95 Hz "
        "agregados (99.94–100.00 Hz por nodo), jitter P95 de 0.00 ms, deriva estática inferior a 1.0 °/min sin "
        "magnetómetro, rango continuo de -83.87° a +157.34° sin Gimbal Lock, detección de impactos de 4.31 g y "
        "operación continua en campo (1.02 km en 5:56 min y salto vertical de 46 cm), con un gasto ejecutado de "
        "$2,340 MXN (< 1% del estándar comercial)."
    )
    add_body(
        doc,
        "Biomecánica del corredor, unidad de medición inercial (IMU), arquitectura híbrida SPI 3 MHz, ESP-NOW, "
        "Bluetooth Low Energy 5.0, filtro de Madgwick, cinemática sagital, tecnología wearable.",
        bold_prefix="Palabras clave: "
    )
    doc.add_page_break()

    # ========================================================================
    # 1. INTRODUCCIÓN
    # ========================================================================
    add_h1(doc, "1. Introducción")

    add_h2(doc, "1.1 Contexto de la Problemática")
    add_body(
        doc,
        "La cuantificación objetiva de la cinemática articular constituye un pilar fundamental de la biomecánica "
        "deportiva, la fisioterapia preventiva y las ciencias del movimiento humano. Dado que la carrera es una "
        "actividad cíclica de elevada repetición mecánica (Novacheck, 1998), desviaciones aparentemente menores en la "
        "flexión de rodilla al contacto inicial, la dorsiflexión de tobillo o el pico de aceleración tibial se repiten "
        "miles de veces por sesión. Investigaciones epidemiológicas reportan que las lesiones musculares y por sobreuso "
        "alcanzan entre el 10% y el 55% del total de las lesiones deportivas, afectando prioritariamente a isquiotibiales, "
        "cuádriceps, tibia y complejo gastrocnemio debido a sobrecarga acumulada y patrones biomecánicos ineficientes "
        "(Calvo et al., 2020; Tomalá et al., 2022; Milner et al., 2006)."
    )
    add_body(
        doc,
        "Aunque la captura óptica de movimiento (OMC) permanece como el estándar de referencia en laboratorio, su "
        "elevado costo, los requerimientos de infraestructura fija y la imposibilidad de trasladarse a pistas o duelas "
        "restringen su aplicación cotidiana (Ceriola et al., 2026). Por su parte, las unidades de medición inercial "
        "(IMU) comerciales de grado clínico superan los $240,000 MXN y emplean licencias restrictivas, mientras que los "
        "prototipos académicos de bajo costo suelen presentar cableado frágil, buses I2C saturados o alta deriva "
        "orientacional en entornos ferromagnéticos (Iosa et al., 2016)."
    )

    add_h2(doc, "1.2 Justificación")
    add_body(
        doc,
        "El desarrollo del sistema KNTX se justificó técnica, social y económicamente al cerrar la brecha existente "
        "entre el desempeño de los instrumentos comerciales de captura inercial y la accesibilidad requerida por "
        "corredores amateur, entrenadores universitarios y fisioterapeutas locales. Mediante la sustitución estratégica "
        "del cableado corporal por enlaces inalámbricos ESP-NOW a 100 Hz, la adopción de una arquitectura sensorial "
        "híbrida sobre bus SPI a 3 MHz (Bosch BNO085 en tibia y Bosch BMI160 en lumbar, fémur y pie) y el desarrollo "
        "de una aplicación nativa iOS sin cuotas recurrentes, se demostró la factibilidad de reducir el costo de hardware "
        "en más del 99% respecto a Movella Xsens MVN Awinda ($2,340 MXN ejecutados frente a ~$240,000 MXN), preservando "
        "trazabilidad científica abierta mediante exportación de registros crudos en formato .CSV."
    )

    add_h2(doc, "1.3 Objetivos del Proyecto")
    add_body(
        doc,
        "Concebir, diseñar, implementar en estado As-Built y validar experimentalmente un sistema wearable inercial "
        "portátil (KNTX) basado en microcontroladores ESP32 y sensores Bosch en bus SPI a 3 MHz, capaz de adquirir y "
        "transmitir cinemática sagital de extremidad inferior a 100 Hz sostenidos mediante ESP-NOW y Bluetooth Low "
        "Energy 5.0 hacia una interfaz móvil nativa para análisis biomecánico en campo.",
        bold_prefix="Objetivo General: "
    )
    add_body(doc, "Para alcanzar la meta general se cumplieron cuatro objetivos específicos:")
    add_bullet(doc, "OE-1 (Arquitectura Sensorial y Adquisición 100 Hz): ",
               "Integrar cuatro módulos autónomos (lumbar, fémur, tibia y pie derecho) sobre bus SPI a 3 MHz con lectura ≤ 1.5 ms, sincronía inalámbrica ESP-NOW (jitter < 5 ms) y deriva estática inferior a 3.0 °/min en modo 6-DOF sin magnetómetro.")
    add_bullet(doc, "OE-2 (Cinemática Embebida e Inmunidad a Deriva de Yaw): ",
               "Implementar en el Gateway Dual-Core ESP32-S3 un pipeline de fusión y proyección sagital inmune a deriva de yaw (Seel et al., 2014), libre de singularidad Gimbal Lock, con calibración postural remota (< 7 min) y detección de impactos tibiales > 3.0 g.")
    add_bullet(doc, "OE-3 (Integración Mecánica PETG y Seguridad Eléctrica): ",
               "Diseñar paramétricamente en SolidWorks y manufacturar en PETG envolventes portátiles (< 50 g por satélite) equipadas con carga USB-C, protección electrónica DW01A/FS8205A (HW-373), interruptor físico de corte total y sujeción corporal con bandas elásticas Velcro.")
    add_bullet(doc, "OE-4 (Interfaz Móvil Nativa y Validación Experimental): ",
               "Desarrollar la aplicación nativa iOS KNTX en SwiftUI con enlace BLE 5.0 y exportación abierta a .CSV, validando el desempeño integrado en banco, cuerpo, campo (gimnasio) y demostración pública en Expotrónica 2026.")

    add_h2(doc, "1.4 Alcances y Delimitaciones (FAT vs. SAT)")
    add_body(
        doc,
        "En concordancia con la delimitación acordada para el cierre del ciclo semestral (Proyectos VII — Fase II y "
        "Fase III), se ejecutó la integración física completa y las pruebas de aceptación en banco, cuerpo y cancha "
        "(FAT / MVP integrado) del sistema unilateral de cuatro nodos (extremidad inferior derecha completa más "
        "segmento lumbar L4–L5), acompañado de sus carcasas PETG impresas en 3D y de la aplicación nativa iOS KNTX. "
        "Quedaron formalmente delimitados como etapa de puesta en marcha y escalamiento (SAT) el diseño de PCB SMD "
        "miniaturizada (< 40 cm³), la lectura analógica de porcentaje de batería mediante divisor resistivo de 100 kΩ, "
        "la validación clínica comparativa con 8–10 corredores en caminadora frente a Kinovea 120 fps (PV-08/09/11), "
        "las capturas de osciloscopio/descarga térmica de 3 h/IP54/lavado (PV-02/04/05/10), la homologación regulatoria "
        "NOM-208-SCFI y la expansión bilateral a 12 nodos."
    )

    # ========================================================================
    # 2. MARCO TEÓRICO
    # ========================================================================
    add_h1(doc, "2. Marco Teórico")

    add_h2(doc, "2.1 Cinemática Articular y Biomecánica del Corredor")
    add_body(
        doc,
        "La Sociedad Internacional de Biomecánica (ISB) recomienda expresar los movimientos articulares del miembro "
        "inferior mediante sistemas coordenados anatómicos ortogonales (Wu et al., 2002; Cereatti et al., 2024), "
        "adoptando la convención de Grood y Suntay (1983) para la rodilla: flexión-extensión alrededor del eje "
        "medio-lateral femoral, abducción-aducción sobre el eje flotante y rotación interna-externa sobre el eje "
        "longitudinal tibial. Durante el ciclo de carrera, el contacto inicial del pie (foot-strike) genera un pico "
        "de aceleración axial en la tibia que en corredores sanos suele mantenerse por debajo de 6–8 g; picos "
        "repetitivos elevados se asocian directamente con fracturas por estrés tibial (Milner et al., 2006; Crowell & "
        "Davis, 2011). Asimismo, una flexión de rodilla al impacto en el rango de 12° a 30° favorece la absorción "
        "muscular (Heiderscheit et al., 2011), mientras que incrementos semanales de volumen superiores al 30% "
        "multiplican el riesgo de lesión por sobrecarga (Nielsen et al., 2014)."
    )

    add_h2(doc, "2.2 Fusión Sensorial Inercial 6-DOF y Proyección Sagital (Seel 2014)")
    add_body(
        doc,
        "Para evitar singularidades de Gimbal Lock en flexiones superiores a 90°, la orientación espacial de cada "
        "segmento anatómico se representó mediante un cuaternión unitario q = [w, x, y, z]^T de norma unitaria. En "
        "el Nodo 1 (Tibia), la fusión 6-DOF se ejecutó en el coprocesador del Bosch BNO085 (Game Rotation Vector a "
        "100 Hz), mientras que en los Nodos 0, 2 y 3 (Bosch BMI160) se implementó el filtro de gradiente descendente "
        "de Madgwick et al. (2011), definido por la actualización diferencial de la Ecuación (1):"
    )
    add_equation(doc, "q̇_est,t = ½ (q_est,t-1 ⊗ ω_t) − β · (∇f(q_est,t-1, a_t) / ‖∇f‖)", 1)
    add_body(
        doc,
        "donde ω_t es la velocidad angular pura del giroscopio, a_t la aceleración medida y β la ganancia adaptativa "
        "anti-aceleración (0.05 en reposo, atenuada a 0.002 cuando |‖a_t‖ − 1 g| > 0.15 g para impedir que los impactos "
        "de zancada inclinen la estimación de gravedad). Dado que la operación sin magnetómetro (imprescindible ante "
        "el hierro de caminadoras y gimnasios) acumula un desfase lento sobre el eje vertical (yaw), el ángulo sagital "
        "de cada segmento se calculó mediante el modelo inmune a deriva de yaw de Seel et al. (2014). En la postura "
        "neutral de calibración ('c'), cada módulo registra su vector de gravedad local g_0 y proyecta el vector de "
        "gravedad rotado g_t sobre el plano perpendicular al eje de bisagra anatómico u_hinge mediante las Ecuaciones "
        "(2) y (3):"
    )
    add_equation(doc, "e_up = g_0 / ‖g_0‖ ,     e_fwd = (u_hinge × e_up) / ‖u_hinge × e_up‖", 2)
    add_equation(doc, "θ_seg(t) = atan2( g_t · e_fwd ,  g_t · e_up ) · (180 / π)", 3)
    add_body(
        doc,
        "Con los ángulos segmentarios sagitales independientes del rumbo magnético, los ángulos articulares de rodilla "
        "y tobillo se obtienen por diferencia directa en la Ecuación (4), y la altura de salto vertical en el modo "
        "básquetbol a partir del tiempo de vuelo t_v mediante la Ecuación (5):"
    )
    add_equation(doc, "θ_rodilla(t) = θ_fémur(t) − θ_tibia(t) ,     θ_tobillo(t) = θ_pie(t) − θ_tibia(t)", 4)
    add_equation(doc, "h_salto = (g · t_v²) / 8 ,     con  g = 9.80665 m/s²", 5)

    add_h2(doc, "2.3 Comunicaciones Embebidas: Bus SPI a 3 MHz, ESP-NOW y BLE 5.0")
    add_body(
        doc,
        "El bus I2C estándar (100–400 kHz) introduce cuellos de botella y susceptibilidad al ruido cuando se leen IMUs "
        "de alta frecuencia; por ello se adoptó el protocolo SPI de 4 hilos a 3 MHz con pistas soldadas inferiores a "
        "5 cm (constante RC modelada con tiempo de subida t_r ≈ 5.7 ns ≪ 50 ns). Para la red corporal inalámbrica se "
        "eligió ESP-NOW (capa de enlace sin conexión sobre 802.11 a 2.4 GHz, latencia típica < 2 ms y tramas binarias "
        "de 36 bytes), operando en coexistencia controlada con el stack Bluetooth Low Energy 5.0 (GATT Notify a 25–34 Hz) "
        "sobre el procesador Dual-Core ESP32-S3."
    )

    add_h2(doc, "2.4 Estado del Arte y Benchmarking Competitivo")
    add_body(
        doc,
        "Con base en la revisión documental efectuada en PC0 y PC2, la Tabla 1 y la Figura 1 contrastan la propuesta "
        "KNTX frente a los referentes comerciales y académicos vigentes en captura de movimiento humano."
    )
    bench_rows = [
        ("Laboratorio Óptico Vicon", "Cámaras IR + marcadores", "~$1,500,000 MXN", "100–1000 Hz", "Solo laboratorio fijo; costo prohibitivo."),
        ("Noraxon Ultium Motion", "IMUs 9-DOF clínicas", "~$320,000 MXN", "200–400 Hz", "Alto costo; licencias cerradas; arneses."),
        ("Movella Xsens MVN Awinda", "17–18 IMUs 9-DOF", "~$240,000 MXN", "60–800 Hz", "Costo > US$12k + suscripción anual."),
        ("Prototipos Académicos I2C", "ESP32 + MPU6050 I2C", "~$1,500–$3,000 MXN", "30–50 Hz", "Cableado rígido, bus lento, alta deriva."),
        ("KNTX As-Built (Propuesta)", "4 nodos híbridos SPI 3 MHz + BLE 5.0 iOS", "$2,340 MXN (4 n.)\n$5,680 MXN (12 n.)", "100 Hz / nodo\n(399.95 Hz ag.)", "Sin magnetómetro (inmune), .CSV abierto, sin cuotas."),
    ]
    add_apa_table(
        doc,
        "Benchmarking Técnico y Económico de KNTX frente a Referentes Comerciales y Académicos",
        ["Sistema / Referencia", "Tecnología Base", "Costo Estimado", "Frecuencia", "Ventaja / Limitación Clave"],
        bench_rows, [1.55, 1.45, 1.15, 0.95, 1.90],
        nota="Elaboración propia a partir del estado del arte (PC0/PC2) y cierre presupuestal PC5 (2026).",
        font_pt=8.0
    )
    add_apa_figure(
        doc,
        os.path.join(PC6_FIG, "fig_pc6_03_benchmarking_radar_costo.png"),
        "Posicionamiento económico (escala logarítmica) y perfil técnico multidimensional de KNTX frente al estado del arte",
        "KNTX opera por debajo del 1% del costo de Movella Xsens MVN Awinda manteniendo muestreo sincronizado de 100 Hz por nodo, inmunidad ferromagnética (6-DOF) y exportación abierta de datos crudos."
    )

    add_h2(doc, "2.5 Normativas y Estándares Aplicables")
    norm_rows = [
        ("ISB (Wu 2002 / Cereatti 2024)", "Biomecánica articular", "Estandarización de marcos anatómicos y reporte de ángulos en IMUs wearables."),
        ("IEC 60529 (IP54)", "Protección de envolventes", "Resistencia a polvo y salpicaduras de sudor mediante cierre perimetral PETG."),
        ("IEC 62133-2", "Seguridad de celdas LiPo", "Protección contra sobrecarga (4.2 V), sobredescarga (2.5 V) y corto vía DW01A/FS8205A."),
        ("NOM-208-SCFI-2016", "Radiocomunicación 2.4 GHz", "Referencia regulatoria mexicana para banda ISM (ESP-NOW y BLE 5.0; homologación SAT)."),
        ("ISO 6330 / AMM (Helsinki)", "Textiles y ética clínica", "Durabilidad de bandas textiles al lavado y consentimiento informado en pruebas humanas."),
    ]
    add_apa_table(
        doc,
        "Normativas Internacionales y Nacionales Aplicadas al Diseño de KNTX",
        ["Norma / Estándar", "Ámbito", "Aplicación Directa en el Proyecto KNTX"],
        norm_rows, [1.65, 1.40, 3.95],
        nota="Marco normativo consolidado desde PC2 para diseño de hardware, pruebas y transición SAT.",
        font_pt=8.1
    )

    # ========================================================================
    # 3. MÉTODO (DISEÑO E IMPLEMENTACIÓN — NIVEL REPLICABLE)
    # ========================================================================
    add_h1(doc, "3. Método (Diseño e Implementación)")

    add_h2(doc, "3.1 Evolución Conceptual y Selección de la Arquitectura Híbrida")
    add_body(
        doc,
        "El diseño de KNTX evolucionó en tres iteraciones documentadas a lo largo de las Fases I y II. En el PC0 se "
        "planteó inicialmente un bus cableado I2C sobre hilo conductor con multiplexor; en el PC2 se migró a una red "
        "inalámbrica ESP-NOW con microcontroladores ESP32-C3 y sensores BNO085 en SPI local; finalmente, durante el "
        "PC4–PC5 el desabasto e incremento de precio del BNO085 (+163%, ~$1,000 MXN/u) motivó una evaluación "
        "multicriterio (Tabla 3) que consolidó la Arquitectura Híbrida definitiva: conservar el Bosch BNO085 en el "
        "Nodo 1 (Tibia, punto crítico de impacto y referencia) y migrar los Nodos 0, 2 y 3 (Lumbar, Fémur y Pie) al "
        "sensor industrial Bosch BMI160 por SPI a 3 MHz (~$140 MXN/u) con fusión Madgwick adaptativa."
    )
    sel_rows = [
        ("Costo unitario de sensor (25%)", "0.25", "1 (0.25)", "5 (1.25)", "4 (1.00)"),
        ("Velocidad de bus SPI 3 MHz y latencia (25%)", "0.25", "4 (1.00)", "2 (0.50)", "5 (1.25)"),
        ("Estabilidad orientacional 6-DOF (< 3 °/min) (25%)", "0.25", "5 (1.25)", "2 (0.50)", "4.5 (1.13)"),
        ("Disponibilidad y mantenibilidad local (25%)", "0.25", "2 (0.50)", "4 (1.00)", "5 (1.25)"),
        ("TOTAL PONDERADO (ESCALA 1–5)", "1.00", "3.00", "3.25", "4.63 (ELEGIDA)"),
    ]
    add_apa_table(
        doc,
        "Matriz de Decisión Ponderada para la Selección de la Arquitectura Sensorial Definitiva",
        ["Criterio de Ingeniería (Peso)", "Peso", "Homogénea BNO085", "Homogénea MPU6050 I2C", "Híbrida BNO085 + 3× BMI160 SPI"],
        sel_rows, [2.25, 0.55, 1.30, 1.40, 1.50],
        nota="La arquitectura híbrida maximizó la relación desempeño-costo y redujo el tiempo de lectura SPI del Gateway a 106 µs.",
        font_pt=8.1
    )

    add_h2(doc, "3.2 Diseño Mecánico CAD en SolidWorks y Manufactura en PETG")
    add_body(
        doc,
        "Las envolventes definitivas del Gateway Lumbar y de los módulos satélite se modelaron paramétricamente en "
        "SolidWorks (hardware/carcasas/pc5/) y se fabricaron mediante manufactura aditiva FDM en filamento PETG negro "
        "mate (pared de 2.0 mm, relleno giroide 20%, boquilla 240 °C, cama 80 °C) por su resistencia a sudor, humedad "
        "y fatiga mecánica. Para eliminar ranuras laterales vulnerables al agua y piezas sueltas, el ensamble se resolvió "
        "en dos piezas con cierre vertical envolvente (Base Cuna + Tapa Superior con 4 barrenos M2), collarín superior "
        "para el interruptor físico KCD1 (21.6 × 15.6 mm), puerto USB-C al ras, aislamiento de la celda LiPo en el "
        "fondo, almohadilla antideslizante EVA de 2 mm, ranuras ocultas para banda elástica Velcro de 25 mm y grabado "
        "tipográfico KNTX (Figuras 2 y 3; Tabla 4)."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_02_cad_solidworks_panel.png"),
        "Modelado paramétrico en SolidWorks de las cuatro piezas estructurales definitivas en PETG (Gateway Lumbar y Satélites)",
        "Vistas isométricas reales exportadas de los archivos .SLDPRT/.STL resguardados en hardware/carcasas/pc5/."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_13_corte_mecanico_carcasa.png"),
        "Sección transversal de ensamble, distribución en planta y especificaciones constructivas de la carcasa PETG en dos piezas",
        "La tapa superior desciende verticalmente rodeando el interruptor KCD1 con holgura sellada y dejando el puerto USB-C del módulo HW-373 al ras."
    )

    stl_rows = [
        ("KNTX_Gateway_S3_Base.STL", "74.80 × 56.30 × 12.50 mm", "19.15 cm³", "~18.2 g (PETG 25%)", "Ranura cinturón + apoyo PCB S3"),
        ("KNTX_Gateway_S3_Tapa.STL", "74.80 × 56.30 × 16.50 mm", "13.28 cm³", "~12.6 g (PETG 25%)", "Ventana KCD1 + USB-C + logo KNTX"),
        ("KNTX_Satelite_Base.STL",   "56.80 × 54.80 × 13.00 mm", "15.06 cm³", "~14.3 g (PETG 25%)", "Cuna LiPo 400 mAh + ESP32-C3"),
        ("KNTX_Satelite_Tapa.STL",   "56.80 × 54.80 × 18.50 mm", "11.25 cm³", "~10.7 g (PETG 25%)", "Collarín KCD1 + cierre 4× M2"),
        ("TOTAL SATÉLITE ENSAMBLADO", "56.80 × 54.80 × ~26.5 mm", "26.31 cm³ (sólido)", "~42.3 g (con electrónica)", "CUMPLE RP-09 (< 50 g)"),
    ]
    add_apa_table(
        doc,
        "Metrología Dimensional y Másica Extraída Directamente de las Mallas .STL de SolidWorks",
        ["Archivo CAD / Ensamble", "Dimensiones Exteriores", "Volumen Sólido", "Masa Estimada", "Función / Criterio RP-09"],
        stl_rows, [1.65, 1.45, 1.10, 1.35, 1.45],
        nota="El volumen envolvente exterior de la placa preperforada (~82.5 cm³) constituye una desviación documentada en la Sección 5.2.",
        font_pt=8.0
    )

    add_h2(doc, "3.3 Arquitectura Electrónica, Pinout SPI 3 MHz y Gestión de Energía LiPo")
    add_body(
        doc,
        "El sistema se estructuró bajo una topología inalámbrica en estrella sobre ESP-NOW (canal fijo 1, tramas "
        "binarias de 36 bytes a 100 Hz por satélite y potencia TX satelital de 15 dBm) convergiendo en el Gateway "
        "Lumbar ESP32-S3-WROOM-1 N16R8 (MAC E0:72:A1:F4:EB:D8). Cada uno de los cuatro módulos se soldó en placa "
        "perforada FR4 alimentada por una batería LiPo de 3.7 V y 400 mAh (1.48 Wh) acoplada a un módulo cargador y "
        "protector HW-373 (TP4056 + DW01A + doble MOSFET FS8205A, manteniendo separados los nodos negativos B- y OUT- "
        "para preservar los cortes de 4.2 V, 2.5 V y sobrecorriente) y un interruptor físico de corte total KCD1 "
        "(Figura 4 y Tabla 5)."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_01_arquitectura_asbuilt.png"),
        "Arquitectura integral As-Built del sistema KNTX: red ESP-NOW de 4 nodos, Gateway Dual-Core ESP32-S3 y enlace BLE 5.0 iOS",
        "La segregación estricta de FreeRTOS aísla el stack de radio en el Núcleo 0 respecto al cálculo cinemático determinista de 100 Hz en el Núcleo 1."
    )

    pin_rows = [
        ("Nodo 0 · Lumbar\n(Gateway S3)", "ESP32-S3 N16R8 + BMI160", "FSPI 3 MHz: SCK=12, MISO=13, MOSI=11, CS=10 | Trig=GPIO4", "Core 0: ESP-NOW + BLE (+3 dBm)\nCore 1: BMI160 (106 µs) + Seel 2014", "LiPo 400 mAh + HW-373 + KCD1"),
        ("Nodo 1 · Tibia\n(Impacto)", "ESP32-C3 + GY-BNO085", "SPI 3 MHz: SCK=4, MISO=5, MOSI=6, CS=7, INT=2, RST=3", "SH-2 Game Rotation Vector 6-DOF + Acel 100 Hz por INT (1.37 ms)", "LiPo 400 mAh + HW-373 + KCD1"),
        ("Nodo 2 · Fémur\n(Muslo)", "ESP32-C3 + BMI160", "SPI 3 MHz: SCK=4, MISO=5, MOSI=6, CS=7 | Trig=GPIO10", "Madgwick 6-DOF β adaptativo + auto-recuperación SPI (15 dBm)", "LiPo 400 mAh + HW-373 + KCD1"),
        ("Nodo 3 · Pie\n(Empeine)", "ESP32-C3 + BMI160", "SPI 3 MHz: SCK=4, MISO=5, MOSI=6, CS=7 | Trig=GPIO10", "Madgwick 6-DOF β adaptativo + calibración remota 'c' (15 dBm)", "LiPo 400 mAh + HW-373 + KCD1"),
    ]
    add_apa_table(
        doc,
        "Especificación Replicable de Hardware, Pinout SPI 3 MHz y Firmware por Segmento Anatómico",
        ["Módulo", "MCU + IMU", "Pinout SPI 3 MHz", "Procesamiento Embebido", "Energía"],
        pin_rows, [1.15, 1.30, 1.65, 1.80, 1.10],
        nota="Todas las pistas SPI soldadas mantienen longitud < 5 cm para integridad de flancos.",
        font_pt=7.9
    )

    add_h2(doc, "3.4 Firmware Dual-Core FreeRTOS v3.1 y Colocación Anatómica")
    add_body(
        doc,
        "El firmware definitivo del Gateway (gateway_s3_freertos.ino v3.1) implementó un perfil energético Low-Dropout "
        "a 80 MHz de reloj CPU (-42 mA continuos; lectura SPI del BMI160 en 106 µs), potencia BLE de +3 dBm y Wi-Fi "
        "Sync de 8.5 dBm (~140 mA pico frente a ~360 mA previos), previniendo caídas de tensión en el regulador "
        "AMS1117-3.3 al operar desde batería LiPo. Las tareas críticas se segregaron por afinidad de núcleo: en el "
        "Núcleo 0 se anclaron taskRxConsumer (cola g_rxQueue de 1,000 espacios), taskSyncBroadcast (sincronía SNTP "
        "cada 1,000 ms) y taskBleTxAndWatchdog (notificación BLE 5.0 de 14 campos a 25–34 Hz alimentada desde el "
        "Núcleo 1 mediante buzón sin bloqueo xQueueOverwrite(1) y liberación automática de sesiones GAP zombi > 15 s). "
        "En el Núcleo 1 se ejecutó taskMatrixAndOutput a 100 Hz exactos (adquisición BMI160, aislamiento Fail-Safe a "
        "500 ms con aritmética int32_t, cinemática Seel 2014 y detector de pasos unilateral con ventana refractaria "
        "de 720 ms en marcha y 520 ms en carrera con balanceo ≥ 18°). La Figura 5 define la orientación anatómica "
        "estandarizada y los vectores de bisagra u_hinge."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_03_montaje_anatomico_kntx.png"),
        "Colocación anatómica estandarizada y ejes de bisagra locales (ISB / Seel et al., 2014) para los cuatro módulos KNTX",
        "El comando remoto de calibración ('c') ejecutado en bipedestación neutral (N-Pose) alinea en < 2 s el vector de gravedad de los cuatro nodos."
    )

    add_h2(doc, "3.5 Aplicación Nativa iOS KNTX (SwiftUI / BLE 5.0) y Suite de Análisis Python")
    add_body(
        doc,
        "Se desarrolló la aplicación móvil nativa KNTX para iOS 17+ en SwiftUI y Swift 6 (compilada con xtool desde "
        "Windows + WSL Ubuntu 24.04 e instalada en iPhone real vía Sideloadly), diseñada bajo la dirección visual "
        "Laboratorio Editorial · Paleta Petróleo y el principio 'el atleta ve resultados, nunca ángulos'. La Tabla 6 "
        "sintetiza los módulos de software consolidados en software/ios_app/ y software/analysis/."
    )
    sw_rows = [
        ("BLEManager.swift", "CoreBluetooth BLE 5.0", "Conexión a KNTX_Gateway_S3 (UUIDs ...def0/def1/def2), decodificación CSV de 14 campos, cadencia SPM = 120/dt, detección de pisadas fuertes (≥ 3.0 g marcha; ≥ 7.8 g carrera) y remuestreo de ciclos a 40 puntos."),
        ("EnVivoView.swift + PiernaView.swift + PiernaFluida.swift", "Interfaz Deportista (SwiftUI)", "Sesión en vivo con pierna anatómica articulada fluida, cadencia, mapa GPS (MapaRutaView), coach de voz + metrónomo (Coach.swift), registro de dolor y operación en segundo plano."),
        ("Grabadora.swift + LabView.swift", "Telemetría y Exportación .CSV", "Registro crudo continuo de tramas BLE con sello temporal en Archivos › iPhone › KNTX; vista de Laboratorio con Hz por nodo, ángulos, aceleración y comandos remotos ('c', 'f', 't', '0')."),
        ("Basquet.swift + Salud.swift + Expediente.swift", "Básquetbol y Salud Clínica", "Cálculo de salto vertical (h = g·t²/8), reglas preventivas de carga semanal > 30% (Nielsen et al., 2014), check-in de salud y exportación de expediente PDF de 2 páginas para fisioterapeuta."),
        ("kntx_biomechanics_analysis.py + kntx_athlete_app.py", "Suite Laboratorio PC (Python)", "Dashboard auxiliar HTTP/SSE (USB COM4 → BLE), análisis Grood & Suntay, interpolación Spline 101 pts, Bland-Altman, ICC y evaluación estadística de deriva/jitter."),
    ]
    add_apa_table(
        doc,
        "Arquitectura de Software As-Built: Aplicación Nativa iOS KNTX (28 Módulos SwiftUI) y Suite Python",
        ["Módulo / Archivo", "Plataforma / Rol", "Funcionalidad Técnica Implementada"],
        sw_rows, [1.80, 1.40, 3.80],
        nota="El código fuente completo se resguarda en software/ios_app/ y software/analysis/ del repositorio congelado v3-AsBuilt.",
        font_pt=8.0
    )

    # ========================================================================
    # 4. RESULTADOS
    # ========================================================================
    add_h1(doc, "4. Resultados")

    add_h2(doc, "4.1 Prototipo Final Integrado As-Built (Exterior PETG e Interior Soldado)")
    add_body(
        doc,
        "Al cierre de la etapa de implementación se consolidaron los cuatro módulos físicos autónomos dentro de sus "
        "carcasas impresas en 3D en PETG negro mate con cierre mecánico M2, interruptor KCD1 sellado y sujeción "
        "corporal mediante bandas elásticas de Velcro, eliminando completamente los protoboards de la etapa PC4. "
        "Las Figuras 6 y 7 presentan la evidencia fotográfica real de los encapsulados PETG (aislados en estudio sin "
        "fondo) junto a la electrónica interna soldada de los cuatro segmentos."
    )
    add_apa_figure(
        doc,
        os.path.join(PC6_FIG, "fig_pc6_01_carcasas_petg_reales_estudio.png"),
        "Prototipo físico As-Built KNTX: envolventes PETG impresas en 3D (izquierda, recorte de estudio) y electrónica soldada interna (derecha)",
        "Fotografías reales del Gateway Lumbar S3 (74.8 × 56.3 mm) y del satélite compacto con cierre de tornillos M2 (56.8 × 54.8 mm)."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_10_hardware_asbuilt_real.png"),
        "Integración electrónica soldada de los cuatro módulos autónomos KNTX sobre banda elástica Velcro",
        "Cada módulo integra microcontrolador ESP32-S3/C3, sensor Bosch en SPI 3 MHz, batería LiPo 3.7 V 400 mAh, cargador-protector HW-373 e interruptor físico."
    )

    add_h2(doc, "4.2 Operación Real de la Aplicación Nativa iOS y Video Continuo As-Built")
    add_body(
        doc,
        "La Figura 8 documenta cinco pantallas reales capturadas directamente en el iPhone enlazado vía BLE 5.0 al "
        "periférico KNTX_Gateway_S3, confirmando la recepción simultánea de los 4/4 sensores (100/100/99/100 Hz a "
        "34 paq/s, máscara binaria = 15 y tramas cada 30 ms), el historial de sesiones reales grabadas en campo y el "
        "panel preventivo de carga semanal. Complementariamente, se registró un video continuo sin cortes de 49 s "
        "disponible en acceso abierto por enlace (https://youtube.com/shorts/xYuzkdGX-VQ) que muestra en una sola toma "
        "el encendido en batería de los cuatro módulos puestos sobre el cuerpo, la detección 4/4 ('Tus sensores están "
        "listos'), la calibración postural ('Párate derecho y quieto') y la captura en vivo."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_11_app_ios_evidencia_real.png"),
        "Capturas reales de la aplicación nativa iOS KNTX ejecutándose en iPhone conectado por BLE 5.0 a los cuatro módulos",
        "Fila superior: pantalla de Laboratorio con 4/4 sensores activos (~100 Hz) y consola de tramas crudas de 14 campos. Fila inferior: sesiones reales (1.02 km y básquet 46 cm), Progreso clínico y Moments."
    )

    add_h2(doc, "4.3 Validación Experimental en Banco, Cuerpo y Estabilidad Dinámica")
    add_body(
        doc,
        "Durante el ciclo de validación experimental se recolectaron 55,735 muestras crudas en siete archivos .CSV "
        "auditables en GitHub (Tabla 7). En el ensayo simultáneo de cuatro nodos en banco (EXP-06, 8.001 s) se "
        "registraron exactamente 800/800 muestras por segmento (3,200 totales, 399.95 Hz agregados) con 0 "
        "desbordamientos de cola, periodo mediano de 10.00 ms y jitter percentil 95 de 0.00 ms (Figura 9 y Tabla 8)."
    )
    csv_rows = [
        ("EXP-01", "evidencia_antes_uart115200.csv", "2,071", "2 (N1, N2)", "Línea base UART 115.2k: cuello de botella ~69.2 Hz, P95 = 10 ms."),
        ("EXP-02", "pv01_pv03_pv06_reposo_60s.csv", "12,016", "2 (N1, N2)", "Reposo 60 s: 100.0 Hz, Jitter P95 ≤ 1 ms, deriva 0.021 y 0.977 °/min."),
        ("EXP-03", "pv07_gimballock_failsafe_oficial.csv", "4,852", "2 (N1, N2)", "Barrido 0°→136.4° sin Gimbal Lock, impacto 3.59 g y Fail-Safe (12.8 s)."),
        ("EXP-04", "kntx_live_20261124_114104.csv", "12,344", "2 (N1, N2)", "Sesión dinámica 61.6 s a 100.00 Hz (0.19° a 166.99°, 100% paquetes)."),
        ("EXP-05", "kntx_live_20261124_115539.csv", "17,387", "2 (N1, N2)", "Multi-patrón con signo 86.9 s (-83.87° a +157.34°, picos 4.31 g)."),
        ("EXP-06 (PC5)", "kntx_4nodos_banco_pc5.csv", "3,200", "4 (N0..N3)", "4 nodos simultáneos en banco: 399.95 Hz agregados, Jitter P95 = 0.00 ms."),
        ("EXP-07 (PC5)", "kntx_4nodos_calibrado_cuerpo_pc5.csv", "3,865", "4 (N0..N3)", "4 nodos en cuerpo post-calibración ('c'): Rodilla 13.05° ± 0.40°."),
        ("TOTAL", "7 archivos .CSV auditables", "55,735", "Hasta 4 nodos", "100% verificables en docs/evidencias/ + 13,657 tramas BLE continuas."),
    ]
    add_apa_table(
        doc,
        "Inventario Trazable de Corridas Experimentales Reales (.CSV en GitHub)",
        ["ID Corrida", "Archivo en docs/evidencias/", "Muestras", "Nodos", "Hallazgo Cuantitativo Principal"],
        csv_rows, [0.85, 2.05, 0.72, 0.78, 2.60],
        nota="Registros crudos en formato abierto RF-08 (12 columnas) accesibles en la etiqueta v3-AsBuilt.",
        font_pt=7.9
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_04_validacion_4nodos_banco.png"),
        "Resultados de validación simultánea de cuatro nodos en banco (EXP-06: 3,200 muestras, 399.95 Hz agregados)",
        "(A) Frecuencia sostenida por nodo entre 99.94 y 100.00 Hz; (B) gravedad estática |a| ≈ 1.00 g; (C) histograma inter-muestra con mediana de 10.00 ms y Jitter P95 = 0.00 ms; (D) estabilidad de rodilla (-0.004° ± 0.007°)."
    )

    t8_rows = [
        ("Nodo 0 · Lumbar (S3 + BMI160 SPI)", "800 / 800", "100.00 Hz", "10.00 ms", "0.00 ms", "0.98 ± 0.004 g", "CUMPLE"),
        ("Nodo 1 · Tibia (C3 + BNO085 SPI)",  "800 / 800", "99.99 Hz",  "10.00 ms", "0.00 ms", "1.03 ± 0.003 g", "CUMPLE"),
        ("Nodo 2 · Fémur (C3 + BMI160 SPI)",  "800 / 800", "99.94 Hz",  "10.00 ms", "0.00 ms", "1.00 ± 0.002 g", "CUMPLE"),
        ("Nodo 3 · Pie (C3 + BMI160 SPI)",    "800 / 800", "99.94 Hz",  "10.00 ms", "0.00 ms", "1.00 ± 0.003 g", "CUMPLE"),
    ]
    add_apa_table(
        doc,
        "Desempeño Estadístico por Nodo en Operación Simultánea de Cuatro Segmentos (EXP-06)",
        ["Módulo Instrumentado", "Muestras", "Frecuencia", "Δt Mediana", "Jitter P95", "Norma |a|", "Dictamen"],
        t8_rows, [1.85, 0.80, 0.90, 0.80, 0.78, 1.07, 0.80],
        nota="Se registró 0% pérdida de paquetes y 0 desbordamientos en la cola FreeRTOS g_rxQueue.",
        font_pt=8.0
    )

    add_body(
        doc,
        "Sobre el cuerpo humano tras la calibración remota en postura neutral ('c', duración < 2 s), todos los nodos "
        "alcanzaron Calib_Status = 3 y mantuvieron ángulos sagitales libres de deriva de yaw (Rodilla = 13.05° ± 0.40°, "
        "Tobillo = 6.68° ± 0.49°, Figura 10). En estabilidad estática de 60 s sin magnetómetro (EXP-02, Figura 11), la "
        "deriva de yaw fue de 0.021 °/min en BNO085, 0.680 °/min en BMI160 Lumbar y 0.977 °/min en Madgwick 6-DOF "
        "(todas muy por debajo del límite RP-03 de 3.0 °/min); asimismo, en EXP-03 se validó el barrido hasta 136.36° "
        "sin Gimbal Lock, la detección de impacto tibial de 3.59 g y el aislamiento Fail-Safe durante 12.8 s de "
        "desconexión física del Nodo 2 con reconexión automática. Por último, el ensayo dinámico de 86.9 s (EXP-05, "
        "17,387 muestras a 100.00 Hz, Figura 12) acreditó continuidad con signo desde -83.87° hasta +157.34°, retorno "
        "consistente a 0.0° y picos acelerométricos de 4.31 g."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_05_validacion_4nodos_cuerpo.png"),
        "Validación corporal integrada de los cuatro nodos tras calibración remota N-Pose (EXP-07: 3,865 muestras)",
        "Cinemática sagital estable en bipedestación mediante proyección sobre el vector gravedad (Seel et al., 2014) sin deriva atribuible al eje yaw."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_06_deriva_y_failsafe.png"),
        "Validación de deriva estática 6-DOF (PV-06), barrido sin Gimbal Lock (136.36°), impacto > 3.0 g y aislamiento Fail-Safe",
        "La desconexión física deliberada del Nodo 2 entre t = 17.2 s y 30.0 s se aisló sin interrumpir el flujo del Nodo 1 ni el enlace BLE."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_07_dinamico_signo_twist.png"),
        "Ensayo dinámico multi-patrón de 86.91 s (EXP-05: 17,387 muestras a 100.00 Hz y 0% pérdida)",
        "Descomposición angular continua en flexión (+) y extensión (-) de -83.87° a +157.34° y respuesta acelerométrica con picos de hasta 4.31 g."
    )

    add_h2(doc, "4.4 Validación Dinámica de Campo en el Gimnasio de la Universidad Modelo")
    add_body(
        doc,
        "El 8 de diciembre de 2026 se ejecutaron pruebas de campo sin cables en la duela del gimnasio de la Universidad "
        "Modelo (Campus Mérida) con los cuatro módulos alimentados en batería y enlazados por BLE 5.0 al iPhone. Se "
        "registraron dos sesiones reales completas: una corrida continua de 1.02 km (duración 5:56 min, ritmo medio "
        "5:51 /km, índice de técnica 57/100, trazo cinemático del tobillo generado y respaldo en video continuo de "
        "63.2 s) y una sesión de saltos verticales de básquetbol con altura medida de 46 cm a lo largo de tres saltos "
        "(Figura 13 y Tabla 9)."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_12_prueba_campo_gimnasio.png"),
        "Validación dinámica de campo en el gimnasio de la Universidad Modelo (video continuo de 63.2 s y métricas reales)",
        "Fotogramas reales del corredor instrumentado operando autónomamente en duela con recepción BLE en iPhone y KPIs registrados en la aplicación KNTX."
    )
    campo_rows = [
        ("Enlace BLE 5.0 en iPhone (LabView)", "4/4 nodos (mask=15)", "Lumbar 100 Hz · Tibia 100 Hz · Fémur 99 Hz · Pie 100 Hz; 34 paq/s (Δt = 30 ms)."),
        ("Sesión de Carrera Real en Duela", "1.02 km · 5:56 min", "Ritmo 5:51 /km; Índice de Técnica 57/100; 7/20 pisadas suaves; trazo de tobillo."),
        ("Sesión Explosiva Básquetbol", "3 saltos · 0:32 min", "Altura vertical medida de 46 cm mediante tiempo de vuelo (Ecuación 5)."),
        ("Video Continuo As-Built (YouTube)", "49 s sin cortes", "Encendido en batería, detección 4/4, calibración postural y captura en vivo."),
    ]
    add_apa_table(
        doc,
        "Síntesis Cuantitativa de la Validación Dinámica en Campo y Enlace BLE Real",
        ["Ensayo Ejecutado", "Magnitud Medida", "Evidencia Verificada"],
        campo_rows, [1.85, 1.35, 3.80],
        nota="Sesiones registradas el 8–9 de diciembre de 2026 con el prototipo As-Built v3.1 en batería.",
        font_pt=8.0
    )

    add_h2(doc, "4.5 Divulgación y Demostración Pública en Expotrónica 2026")
    add_body(
        doc,
        "Como evidencia directa de la etapa Operar (O) del marco educativo CDIO, el prototipo consolidado en sus "
        "envolventes PETG fue presentado y demostrado en vivo en el escenario de Expotrónica 2026 de la Escuela de "
        "Ingeniería de la Universidad Modelo (Figura 14), validando ante jurado académico y asistentes la portabilidad "
        "real sobre la extremidad inferior, la ausencia de cableado externo y la respuesta inmediata de la interfaz móvil."
    )
    add_apa_figure(
        doc,
        os.path.join(PC6_FIG, "fig_pc6_02_expotronica_2026.png"),
        "Presentación, demostración en vivo y reconocimiento del desarrollo mecatrónico en Expotrónica 2026",
        "Fotografía real en la Escuela de Ingeniería de la Universidad Modelo mostrando el módulo PETG KNTX colocado en el tobillo durante la evaluación ante jurado."
    )

    add_h2(doc, "4.6 Matriz de Cumplimiento Final (PC2 vs. PC5)")
    add_body(
        doc,
        "La Tabla 10 concentra el cruce consolidado del 100% de los requisitos comprometidos en el PC2 frente a los "
        "resultados cuantitativos acreditados experimentalmente y aquellos reservados para validación presencial SAT."
    )
    mat_rows = [
        ("RF-01 / RP-01 / RQ-03", "100 Hz efectivos/nodo, ≥ 95% paquetes, jitter < 5 ms.", "99.94–100.00 Hz (399.95 Hz ag.), 100% paquetes, Δt = 10.00 ms, jitter P95 = 0.00 ms.", "Sec. 4.3, Fig. 9, Tabla 8.", "CUMPLE"),
        ("RF-02 / RF-03 / RP-02", "Calibración < 7 min; RMSE ≤ 3° (goniómetro) y ≤ 5° (Kinovea).", "Calibración remota ('c') < 2 s (Calib=3); -83.87° a +157.34° sin Gimbal Lock. Falta goniómetro/Kinovea.", "Sec. 4.3, Fig. 10 y 12.", "PARCIAL (SAT)"),
        ("RF-04 / RP-03", "Inicialización 10 s; deriva yaw < 3 °/min sin magnetómetro.", "Deriva 6-DOF: 0.021 °/min (BNO085), 0.680 °/min (Lumbar), 0.977 °/min (Madgwick) + Seel 2014.", "Sec. 4.3, Fig. 11A, EXP-02.", "CUMPLE"),
        ("RF-05 / RF-07", "Foot-strike ≤ 8.3 ms (> 90%) y banda normativa 8–10 sujetos.", "Detector 100 Hz operativo (picos 3.59 y 4.31 g; ventana 720/520 ms) y Spline 101 pts. Falta estudio n=8–10.", "Sec. 4.3, Fig. 11C, 12B.", "PARCIAL (SAT)"),
        ("RF-06 / RP-05 / RP-08 / RQ-02", "Latencia < 2 ms, 3×30 min sin caídas, > 3 h batería, T < 40 °C.", "BLE 5.0 validado en iPhone (34 paq/s, 4/4) y en campo (1.02 km, 5:56 min). Falta PV-04/05 cronometrado.", "Sec. 4.2, 4.4, Fig. 8 y 13.", "PARCIAL (SAT)"),
        ("RP-04 / RQ-01", "SPI 3 MHz ≤ 1.5 ms, tr < 50 ns, pistas < 10 cm, BER 0% 1 h.", "SPI 3 MHz: 1.37 ms (BNO085) y 106 µs (BMI160), pistas < 5 cm, tr = 5.7 ns. Falta oscilograma 1 h.", "Sec. 3.3, Tabla 5.", "PARCIAL (SAT)"),
        ("RP-06 / RP-07", "Repetibilidad ICC > 0.85 y Bland-Altman ≤ ±5°.", "Algoritmos ICC y Bland-Altman programados en suite Python; ensayo caminadora 8–10 sujetos en SAT.", "Sec. 3.5, software/analysis/.", "PENDIENTE (SAT)"),
        ("RF-08 / RF-09 / RP-09 / RQ-04..06", "CSV íntegro, < 50 g, < 40 cm³, IP54, lavado, DW01A y SUS > 75.", "55,735 muestras CSV válidas; masa ~42.3 g (< 50 g); DW01A integrado; vol. 82.5 cm³ (desv. PCB). Falta PV-10/11.", "Sec. 3.2, 4.1, Tabla 4 y 7.", "PARCIAL (SAT)"),
    ]
    add_apa_table(
        doc,
        "Matriz de Cumplimiento Final Consolidada (PC2 vs. PC5 — Trazabilidad de Requisitos)",
        ["ID Req. (PC2)", "Criterio de Aceptación", "Resultado Cuantitativo Medido", "Evidencia", "Dictamen"],
        mat_rows, [0.98, 1.52, 2.38, 1.22, 0.90],
        nota="En estricto apego al Candado 3, los ensayos presenciales de laboratorio y caminadora se delimitan para ejecución SAT.",
        font_pt=7.7
    )

    add_h2(doc, "4.7 Cierre Presupuestal y Gestión Temporal (Cronograma Final)")
    add_body(
        doc,
        "El presupuesto estimado en PC2 ascendió a $7,451 MXN ($6,209 base + 20% contingencia para 12 nodos BNO085). "
        "La migración a la arquitectura híbrida (BNO085 + 3× BMI160) y la consolidación aprobada del Semestre 1 en "
        "cuatro módulos completos generaron un gasto ejecutado de $2,340 MXN (-68.6% frente a PC2, equivalentes al "
        "0.98% del costo de Movella Xsens; Tabla 11 y Figura 15). En el cierre del cronograma (Figura 16), el 100% "
        "de las actividades de diseño, manufactura, firmware, CAD y software concluyeron en tiempo hacia la Fase III."
    )
    bud_rows = [
        ("Sensores IMU (BNO085 / BMI160)", "12× BNO085", "$4,560", "1× BNO085 ($460) + 3× BMI160 ($420)", "$880", "-80.7% (Híbrido + 4 nodos)"),
        ("Microcontroladores ESP32", "12× C3 + 1× S3", "$1,061", "3× ESP32-C3 ($300) + 1× ESP32-S3 ($260)", "$560", "-47.2% (Alcance Sem. 1)"),
        ("Baterías LiPo + Carga/Prot.", "12× LiPo 400 mAh", "$588", "4× LiPo 3.7 V + 4× HW-373 + KCD1", "$440", "-25.2% (Incluye HW-373)"),
        ("Manufactura, PETG y Bandas", "Contingencia 20%", "$1,242", "PETG, FR4, soldadura, tornillos M2, Velcro", "$460", "-63.0% (Impresión propia)"),
        ("TOTAL EJECUTADO (MXN)", "12 nodos (PC2)", "$7,451", "4 módulos As-Built completos (PC5/PC6)", "$2,340", "-68.6% (Ahorro justificado)"),
    ]
    add_apa_table(
        doc,
        "Cierre Presupuestal Comparativo (Presupuesto PC2 vs. Gasto Real Ejecutado en MXN)",
        ["Partida", "Base PC2", "Presup. PC2", "Ejecución Real As-Built", "Gasto Real", "Desviación"],
        bud_rows, [1.45, 0.95, 0.78, 1.72, 0.72, 1.38],
        nota="El escalamiento futuro a 12 nodos híbridos se proyecta en $5,680 MXN (< 2.4% del precio de Movella Xsens).",
        font_pt=7.9
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_08_presupuesto.png"),
        "Cierre financiero por partida (PC2 vs. PC5) y posicionamiento comercial en escala logarítmica",
        "La arquitectura híbrida resolvió el incremento de mercado del BNO085 manteniendo 100 Hz sincronizados por debajo del 1% del costo comercial."
    )
    add_apa_figure(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_09_gantt_final.png"),
        "Diagrama de Gantt actualizado al cierre de la Fase II y transición hacia la Fase III (PC6)",
        "Distribución de responsabilidades entre ambos integrantes (Yael Yah y Jorge Contreras) de octubre a diciembre de 2026."
    )

    # ========================================================================
    # 5. DISCUSIÓN
    # ========================================================================
    add_h1(doc, "5. Discusión")

    add_h2(doc, "5.1 Contraste entre Teoría, Simulación y Desempeño Experimental")
    add_body(
        doc,
        "Los resultados obtenidos confirmaron la validez de las decisiones de diseño formuladas en el Marco Teórico, "
        "revelando al mismo tiempo fenómenos físicos que rara vez aparecen en simulaciones ideales. En primer lugar, "
        "la transición del bus I2C (o UART a 115,200 bps, limitado a 69.2 Hz en EXP-01) al bus SPI de 3 MHz redujo el "
        "tiempo de lectura a 106 µs en el Bosch BMI160 y 1.37 ms en el Bosch BNO085, haciendo posible sostener 399.95 Hz "
        "agregados con jitter P95 de 0.00 ms y 0% pérdida de paquetes (EXP-06). En segundo lugar, las pruebas en "
        "reposo de 60 s demostraron que los sensores 6-DOF sin magnetómetro alcanzan derivas entre 0.021 y 0.977 °/min, "
        "superando en más de 3× el criterio de 3.0 °/min; sin embargo, al colocarse sobre el pie en movimiento, la "
        "deriva residual en yaw sí contaminaba el cuaternión relativo libre, lo cual se resolvió definitivamente al "
        "adoptar la proyección sagital sobre el vector gravedad propuesta por Seel et al. (2014)."
    )

    add_h2(doc, "5.2 Análisis Causal Honesto de Desviaciones de Integración (D-01 a D-07)")
    add_body(
        doc,
        "Durante el paso del banco de pruebas en protoboard (PC4) a los cuatro módulos soldados operando en batería "
        "con BLE 5.0 simultáneo (PC5–PC6), emergieron siete desviaciones reales de hardware, radiofrecuencia y "
        "algoritmo. La Tabla 12 sintetiza el análisis de causa raíz y la solución de ingeniería validada para cada caso."
    )
    dev_rows = [
        ("D-01", "Pérdida total ESP-NOW tras migrar a ESP32 Core 4.0.0 (MAC 00:00:00:00:00:00).", "Inicialización asíncrona de WiFi.mode(WIFI_STA) sin esperar WiFi.STA.started().", "Espera a WiFi.STA.started(), WiFi.setSleep(true) y wake_window(65535)."),
        ("D-02", "Desaparición de anuncio BLE en Windows ('KNTX advertising: False').", "Caché GATT obsoleta de WinRT dejando sesión GAP zombi sin suscriptor.", "winrt={'use_cached_services': False}, notify solo en onSubscribe y watchdog 15 s."),
        ("D-03", "Desconexiones BLE cíclicas en batería tras ~6.8 min (13,657 tramas).", "Dropout del regulador AMS1117 (~0.95 V) al alimentar Pin 5V desde LiPo 3.7 V con picos ~360 mA.", "Perfil Low-Dropout v3.1: CPU 80 MHz (-42 mA), BLE +3 dBm y Wi-Fi 8.5 dBm (~140 mA)."),
        ("D-04", "Contención Dual-Core y retraso L2CAP al alejarse el corredor.", "Núcleo 1 llamaba notify() directamente sobre Bluedroid alojado en Núcleo 0.", "Tarea taskBleTxAndWatchdog dedicada en Núcleo 0 con mailbox xQueueOverwrite(1)."),
        ("D-05", "Deriva inicial en Pie y oclusión corporal RF a 11 dBm (87 Hz).", "Sesgo giroscópico al encender en movimiento y atenuación corporal empeine-lumbar.", "Calibración remota ('c') en cuerpo, proyección Seel 2014 y TX satelital a 15 dBm."),
        ("D-06", "Conteo doble de pasos en marcha (2 pasos por cada paso real).", "Ventana refractaria de 330 ms disparaba en talón (0 ms) y despegue (~480 ms).", "Ventana unilateral 720 ms marcha / 520 ms carrera + balanceo ≥ 18° (1 zancada = 2 pasos)."),
        ("D-07", "Volumen exterior satélite (~82.5 cm³ > 40 cm³) y saturación BNO085 (±8 g).", "Holgura eléctrica de placa preperforada soldada y límite físico ±8 g del SH-2 en carrera.", "Masa cumplida (~42.3 g); umbral carrera ajustado a ≥ 7.8 g; PCB SMD y ±16 g pasan a SAT."),
    ]
    add_apa_table(
        doc,
        "Análisis Causal de las Siete Desviaciones Reales de Integración (PC4 → PC6)",
        ["ID", "Desviación Observada", "Causa Raíz Verificada", "Corrección de Ingeniería Aplicada"],
        dev_rows, [0.46, 1.84, 2.35, 2.35],
        nota="Bitácora auditable directamente en el historial de commits del repositorio GitHub (etiqueta v3-AsBuilt).",
        font_pt=7.8
    )

    add_h2(doc, "5.3 Comparativa Técnico-Económica y Limitaciones Actuales")
    add_body(
        doc,
        "Frente a Movella Xsens MVN Awinda (~$240,000 MXN) y Noraxon Ultium Motion (~$320,000 MXN), KNTX acreditó "
        "frecuencia de muestreo equivalente (100 Hz por nodo), inmunidad ferromagnética total y exportación abierta "
        "a menos del 1% del costo de adquisición, superando además las limitaciones de ancho de banda y cableado "
        "de los prototipos académicos basados en MPU6050 I2C. Como limitaciones honestas del prototipo actual se "
        "reconocen cuatro aspectos: (a) el uso de placas preperforadas eleva el volumen exterior del satélite a "
        "~82.5 cm³; (b) la saturación del acelerómetro BNO085 en ±8 g exige migrar la lectura de impacto tibial en "
        "carrera intensa a un canal ±16 g; (c) el porcentaje real de batería aún no se digitaliza por ADC; y (d) "
        "la validación clínica de concordancia Bland-Altman e ICC frente a referencia óptica (Kinovea 120 fps con 8–10 "
        "corredores) y las pruebas normativas IP54/lavado permanecen como fase de certificación SAT."
    )

    # ========================================================================
    # 6. CONCLUSIONES Y TRABAJO FUTURO
    # ========================================================================
    add_h1(doc, "6. Conclusiones y Trabajo Futuro")
    add_body(
        doc,
        "Se concluye que el proyecto KNTX cumplió satisfactoriamente el objetivo general de diseñar, integrar y "
        "validar un sistema wearable de captura de movimiento inercial de cuatro nodos en estado As-Built dentro del "
        "ciclo semestral CDIO. El sistema demostró cuantitativamente su capacidad de adquirir cinemática de extremidad "
        "inferior a 100 Hz efectivos por nodo (399.95 Hz agregados, jitter P95 = 0.00 ms, 55,735 muestras .CSV "
        "auditables), mantener derivas estáticas inferiores a 1.0 °/min sin magnetómetro, operar libre de Gimbal Lock "
        "entre -83.87° y +157.34°, aislar desconexiones mediante Fail-Safe y registrar sesiones reales sin cables "
        "en campo (1.02 km de carrera y 46 cm de salto vertical en el gimnasio de la Universidad Modelo), con un gasto "
        "total de $2,340 MXN y demostración pública exitosa en Expotrónica 2026."
    )
    add_body(
        doc,
        "Para la transición formal de la validación FAT actual hacia la puesta en marcha y escalamiento comercial "
        "(SAT), se proponen cinco líneas prioritarias de trabajo futuro:"
    )
    add_bullet(doc, "1. Validación Clínica Óptica (PV-08 / PV-09 / PV-11): ",
               "Ejecutar el estudio comparativo Bland-Altman (≤ ±5°), repetibilidad ICC (> 0.85) y usabilidad SUS (> 75) con 8–10 corredores en caminadora frente a video de 120 fps en Kinovea.")
    add_bullet(doc, "2. Miniaturización en PCB SMD de 4 Capas (< 40 cm³): ",
               "Migrar de placas preperforadas a PCB dedicada con regulador LDO de ultra-bajo dropout (< 150 mV) o convertidor buck-boost, reduciendo el volumen del satélite por debajo de 35 cm³.")
    add_bullet(doc, "3. Telemetría Real de Batería y Rango ±16 g en Tibia: ",
               "Incorporar divisores resistivos de 2×100 kΩ hacia ADC en cada módulo para reportar porcentaje real de LiPo en la app iOS y habilitar rango ±16 g en el eje axial tibial.")
    add_bullet(doc, "4. Ensayos Instrumentales y Normativos (PV-02/04/05/10): ",
               "Documentar oscilogramas de flancos SPI y latencia aire, descarga térmica continua > 3 h (< 40 °C), hermeticidad IP54 (IEC 60529), ciclos de lavado textil (ISO 6330) y trámite NOM-208-SCFI-2016.")
    add_bullet(doc, "5. Escalamiento Bilateral a 12 Nodos: ",
               "Extender el protocolo binario ESP-NOW (ya direccionable hasta 12 IDs) hacia cuerpo completo bilateral para análisis de simetría izquierda-derecha.")

    # ========================================================================
    # 7. REFERENCIAS (FORMATO APA 7.ª EDICIÓN)
    # ========================================================================
    add_h1(doc, "7. Referencias")
    refs = [
        "Asociación Médica Mundial [AMM]. (2013). Declaración de Helsinki: Principios éticos para las investigaciones médicas en seres humanos. AMM.",
        "Bland, J. M., & Altman, D. G. (1986). Statistical methods for assessing agreement between two methods of clinical measurement. The Lancet, 327(8476), 307–310.",
        "Bosch Sensortec. (2020). BMI160: Small, low power inertial measurement unit — Data sheet (BST-BMI160-DS000-09). Bosch Sensortec GmbH.",
        "Brooke, J. (1996). SUS: A 'quick and dirty' usability scale. En P. W. Jordan, B. Thomas, B. A. Weerdmeester, & I. L. McClelland (Eds.), Usability evaluation in industry (pp. 189–194). Taylor & Francis.",
        "Calvo, J., et al. (2020). Epidemiología y prevención de lesiones musculares en la práctica deportiva. Revista de Medicina del Deporte.",
        "Cereatti, A., Gurchiek, R., Mündermann, A., Fantozzi, S., Horak, F., Delp, S., & Aminian, K. (2024). ISB recommendations on the definition, estimation, and reporting of joint kinematics in human motion analysis applications using wearable inertial measurement technology. Journal of Biomechanics, 173, 112225.",
        "Ceriola, L., Molinaro, L., Taborri, J., Patanè, F., & Mileti, I. (2026). IMU- and vision-based measurement techniques for joint kinematics: A narrative review. Sensors, 26(16), 5063.",
        "CEVA / Hillcrest Labs. (2020). BNO080 / BNO085 / BNO086 9-axis System in Package (SiP) Data Sheet (1000-3927 v1.16). CEVA Inc.",
        "Consejo de Acreditación de la Enseñanza de la Ingeniería [CACEI]. (2025). Marco de referencia para la acreditación de programas de ingeniería. CACEI.",
        "Crawley, E. F., Malmqvist, J., Lucas, W. A., & Brodeur, D. R. (2011). The CDIO Syllabus v2.0: An updated statement of goals for engineering education. Proceedings of the 7th International CDIO Conference, Copenhagen.",
        "Crowell, H. P., & Davis, I. S. (2011). Gait retraining to reduce lower extremity loading in runners. Clinical Biomechanics, 26(1), 78–83.",
        "Escuela de Ingeniería — Universidad Modelo. (2022). Modelo D+i: Guía de implementación y guía académica para Proyectos (v2.02). Universidad Modelo.",
        "Espressif Systems. (2023). ESP32-C3 Series Datasheet, ESP32-S3-WROOM-1 Datasheet & ESP-NOW User Guide. Espressif Systems (Shanghai) Co., Ltd.",
        "Grood, E. S., & Suntay, W. J. (1983). A joint coordinate system for the clinical description of three-dimensional motions: Application to the knee. Journal of Biomechanical Engineering, 105(2), 136–144.",
        "Heiderscheit, B. C., Chumanov, E. S., Michalski, M. P., Wille, C. M., & Ryan, M. B. (2011). Effects of step rate manipulation on joint mechanics during running. Medicine & Science in Sports & Exercise, 43(2), 296–302.",
        "International Electrotechnical Commission [IEC]. (2013). IEC 60529: Degrees of protection provided by enclosures (IP Code). IEC.",
        "International Electrotechnical Commission [IEC]. (2017). IEC 62133-2: Secondary cells and batteries containing alkaline or other non-acid electrolytes — Safety requirements for portable sealed secondary lithium cells. IEC.",
        "International Organization for Standardization [ISO]. (2021). ISO 6330: Textiles — Domestic washing and drying procedures for textile testing. ISO.",
        "Iosa, M., Picerno, P., Paolucci, S., & Morone, G. (2016). Wearable inertial sensors for human movement analysis. Expert Review of Medical Devices, 13(7), 641–659.",
        "Koo, T. K., & Li, M. Y. (2016). A guideline of selecting and reporting intraclass correlation coefficients for reliability research. Journal of Chiropractic Medicine, 15(2), 155–163.",
        "Madgwick, S. O. H., Harrison, A. J. L., & Vaidyanathan, R. (2011). Estimation of IMU and MARG orientation using a gradient descent algorithm. IEEE International Conference on Rehabilitation Robotics (ICORR), 1–7.",
        "Milner, C. E., Ferber, R., Pollard, C. D., Hamill, J., & Davis, I. S. (2006). Biomechanical factors associated with tibial stress fracture in female runners. Medicine & Science in Sports & Exercise, 38(2), 323–328.",
        "Nielsen, R. Ø., Parner, E. T., Nohr, E. A., Sørensen, H., Lind, M., & Rasmussen, S. (2014). Excessive progression in weekly running distance and risk of running-related injuries: An association which varies according to type of injury. Journal of Orthopaedic & Sports Physical Therapy, 44(10), 739–747.",
        "Novacheck, T. F. (1998). The biomechanics of running. Gait & Posture, 7(1), 77–95.",
        "Secretaría de Economía. (2017). Norma Oficial Mexicana NOM-208-SCFI-2016: Sistemas de radiocomunicación que emplean la técnica de espectro disperso en bandas de 2400–2483.5 MHz. Diario Oficial de la Federación.",
        "Seel, T., Raisch, J., & Schauer, T. (2014). IMU-based joint angle measurement for gait analysis. Sensors, 14(4), 6891–6909.",
        "Svensson, T., & Gunnarsson, S. (2012). Using a project model (LIPS) in a CDIO context. Linköping University.",
        "Tomalá, M., et al. (2022). Factores biomecánicos y sobrecarga en la incidencia de lesiones deportivas. Ciencia Latina Revista Científica Multidisciplinar.",
        "Wu, G., Siegler, S., Allard, P., Kirtley, C., Leardini, A., Rosenbaum, D., Whittle, M., D'Lima, D. D., Cristofolini, L., Witte, H., Schmid, O., & Stokes, I. (2002). ISB recommendation on definitions of joint coordinate system of various joints for the reporting of human joint motion — Part I: Ankle, hip, and spine. Journal of Biomechanics, 35(4), 543–548.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.line_spacing = 1.09
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2.6)
        r = p.add_run(ref)
        r.font.name = "Segoe UI"; r.font.size = Pt(8.6); r.font.color.rgb = RGB_TINTA

    # ========================================================================
    # ANEXOS ORGANIZADOS (A, B, C, D, E)
    # ========================================================================
    doc.add_page_break()
    add_h1(doc, "Anexos")

    # ANEXO A: DATASHEETS CRÍTICAS
    add_h2(doc, "Anexo A. Síntesis de Hojas de Datos (Datasheets) de Componentes Críticos")
    ds_rows = [
        ("ESP32-S3-WROOM-1 (N16R8)", "Dual-Core Xtensa LX7 (hasta 240 MHz; operado a 80 MHz), 16 MB Flash, 8 MB PSRAM, Wi-Fi 2.4 GHz + BLE 5.0.", "3.0–3.6 V (Pin 5V vía LDO); FSPI 3 MHz; TX BLE +3 dBm."),
        ("ESP32-C3 SuperMini", "RISC-V Single-Core 160 MHz, 4 MB Flash, Wi-Fi 2.4 GHz + BLE 5.0, factor ultracompacto 22.5 × 18 mm.", "3.0–3.6 V (Pin 5V); SPI 3 MHz; ESP-NOW 15 dBm."),
        ("Bosch BNO085 (CEVA SH-2)", "IMU SiP 9-DOF con coprocesador ARM Cortex-M0+ integrado; modo Game Rotation Vector 6-DOF a 100 Hz.", "2.4–3.6 V; SPI 3 MHz con pin INT; rango acel. ±8 g en SH-2."),
        ("Bosch BMI160", "IMU 6-DOF de ultra bajo consumo (925 µA típico); acelerómetro ±16 g y giroscopio ±2000 °/s en SPI hasta 10 MHz.", "1.71–3.6 V; operado a 3 MHz SPI (106 µs/lectura en S3)."),
        ("HW-373 (TP4056 + DW01A + FS8205A)", "Cargador lineal LiPo 1S USB-C (4.2 V) con circuito de protección independiente en riel negativo (B- / OUT-).", "Corte sobrecarga 4.25 V, sobredescarga 2.50 V y sobrecorriente ~3 A."),
    ]
    add_apa_table(
        doc,
        "Parámetros Críticos Extraídos de las Hojas de Datos (Datasheets) del Hardware KNTX",
        ["Componente", "Arquitectura y Capacidades Clave", "Condiciones de Operación en KNTX"],
        ds_rows, [1.65, 3.05, 2.30],
        nota="Consultado directamente de los datasheets oficiales de Espressif Systems (2023), CEVA (2020) y Bosch Sensortec (2020).",
        font_pt=8.0
    )

    # ANEXO B: PLANOS CAD Y MANUFACTURA PETG
    add_h2(doc, "Anexo B. Planos Finales CAD SolidWorks y Parámetros de Impresión 3D PETG")
    cad_rows = [
        ("Material y Boquilla", "Filamento PETG negro mate Ø 1.75 mm; boquilla 0.4 mm a 240 °C; cama caliente 80 °C."),
        ("Parámetros Estructurales", "Espesor de pared 2.0 mm (5 perímetros), altura de capa 0.20 mm, relleno 20% giroide, sin pegamentos."),
        ("Tolerancias y Ensamble", "Holgura perimetral ±0.25 mm; 4 tornillos M2 de cierre desde la base; collarín KCD1 21.6 × 15.6 mm."),
        ("Archivos Maestros (GitHub)", "hardware/carcasas/pc5/KNTX_{Gateway_S3,Satelite}_{Base,Tapa}.{SLDPRT,STL} (ver Figuras 2 y 3)."),
    ]
    add_apa_table(
        doc,
        "Especificación de Manufactura Aditiva (FDM) y Control de Archivos CAD SolidWorks",
        ["Parámetro de Manufactura", "Especificación Consolidada As-Built"],
        cad_rows, [2.05, 4.95],
        nota="Los archivos paramétricos nativos .SLDPRT y mallas .STL son 100% auditables en la etiqueta v3-AsBuilt.",
        font_pt=8.2
    )

    # ANEXO C: CÓDIGO FUENTE Y TRAZABILIDAD GITHUB
    add_h2(doc, "Anexo C. Código Fuente Documentado, Protocolo BLE 5.0 y Repositorio Congelado")
    add_body(
        doc,
        "La base de código completa y congelada para auditoría se encuentra pública en "
        "https://github.com/herzyael18-collab/KNTX-Biomechanics-IMU bajo la etiqueta oficial v3-AsBuilt. "
        "El servicio GATT BLE 5.0 expuesto por KNTX_Gateway_S3 utiliza los UUIDs ...def0 (servicio), ...def1 "
        "(Notify CSV de 14 campos: t_ms, mask, knee, ankle, hip, pelvis, tibia_g, tibia_ang, foot_ang, steps, "
        "hz0, hz1, hz2, hz3) y ...def2 (Write comandos remotos: 'c' calibración N-Pose, 'f' calibración funcional 3D, "
        "'t' tara 0° y '0' reinicio de pasos)."
    )
    code_rows = [
        ("firmware/common/kntx_protocol.h", "Estructuras empaquetadas ESP-NOW (36 B datos / 10 B sync) y operaciones de cuaterniones."),
        ("firmware/gateway/gateway_s3_freertos/", "Gateway Dual-Core ESP32-S3 v3.1 (80 MHz, Seel 2014, BLE Núcleo 0, detector pasos unilateral)."),
        ("firmware/satelite/nodo1_c3_bno085/", "Satélite Tibia ESP32-C3 + BNO085 SPI 3 MHz guiado por interrupción hardware INT."),
        ("firmware/satelite/nodo_c3_bmi160/", "Firmware unificado Nodos Fémur y Pie (ESP32-C3 + BMI160 SPI 3 MHz, Madgwick adaptativo)."),
        ("software/ios_app/Sources/KNTX/", "28 módulos SwiftUI nativos (BLEManager, EnVivoView, PiernaFluida, Grabadora, LabView, Expediente)."),
        ("software/analysis/", "Scripts reproducibles en Python para validación biomecánica, gráficas científicas y reportes PC5/PC6."),
    ]
    add_apa_table(
        doc,
        "Mapa Congelado de Código Fuente Documentado (Repositorio GitHub Tag v3-AsBuilt)",
        ["Ruta en Repositorio", "Responsabilidad y Contenido Auditado"],
        code_rows, [2.65, 4.35],
        nota="Historial progresivo de commits por integrante con integración de datos crudos (55,735 muestras .CSV).",
        font_pt=8.0
    )

    # ANEXO D: MANUAL BREVE DE OPERACIÓN Y SEGURIDAD
    add_h2(doc, "Anexo D. Manual Breve de Operación, Calibración y Seguridad (KNTX)")
    add_bullet(doc, "1. Colocación Corporal (< 2 min): ",
               "Ajustar el Nodo 0 (Gateway Lumbar) centrado en L4–L5 sobre el cinturón elástico; colocar Nodo 2 en la cara lateral media del fémur derecho, Nodo 1 sobre la tibia derecha (4–5 cm arriba del maléolo externo) y Nodo 3 firme sobre el empeine del tenis derecho.")
    add_bullet(doc, "2. Encendido y Enlace BLE 5.0: ",
               "Activar el interruptor KCD1 de los cuatro módulos en posición ON ('I'). Abrir la aplicación KNTX en iPhone y verificar en Inicio o LabView que los cuatro indicadores (Lumbar, Tibia, Fémur y Pie) muestren conexión activa (~100 Hz).")
    add_bullet(doc, "3. Calibración Postural N-Pose (< 2 s): ",
               "Adoptar bipedestación erguida e inmóvil mirando al frente y pulsar 'Calibrar' (comando remoto 'c'). Esperar la confirmación 'Calibrado' antes de iniciar la carrera o prueba de salto.")
    add_bullet(doc, "4. Seguridad Eléctrica LiPo y Mantenimiento: ",
               "Recargar únicamente mediante cable USB-C estándar de 5 V (≤ 1 A) a través del puerto lateral del HW-373; nunca perforar, exponer a temperaturas > 45 °C ni sumergir los módulos. Al finalizar la sesión, conmutar todos los interruptores a OFF ('O') y limpiar las carcasas PETG con paño ligeramente húmedo retirando previamente las bandas elásticas para su lavado.")

    # ANEXO E: REFLEXIONES INDIVIDUALES DE APRENDIZAJE (NATURALES Y REALISTAS)
    doc.add_page_break()
    add_h2(doc, "Anexo E. Reflexiones Individuales de Aprendizaje")

    add_callout(
        doc,
        "Reflexión Individual — Yael Alejandro Yah Hernández (Firmware Embebido, Electrónica, BLE y Software)",
        [
            "Llevar KNTX desde una idea en papel hasta cuatro módulos soldados que realmente corren en cancha y mandan "
            "datos al iPhone cambió por completo mi forma de entender la mecatrónica. En papel y en protoboard muchas "
            "cosas parecían resueltas, pero el verdadero reto empezó al quitar los cables USB y salir a probar con "
            "baterías: ahí aparecieron fallas reales que ningún simulador te avisa, como la caída de tensión del "
            "regulador AMS1117 a los seis minutos de uso, la contención entre los dos núcleos del ESP32-S3 cuando "
            "coexistían ESP-NOW y BLE 5.0, el caché GATT de Windows o el doble conteo de pasos al detectar talón y punta.",
            "Resolver cada uno de esos problemas midiendo tiempos de SPI, revisando registros de paquetes crudos y "
            "probando en el gimnasio de la universidad me enseñó a no dar nada por hecho hasta verlo funcionando en "
            "condiciones reales. Además, trabajar de forma coordinada con Jorge en el ajuste físico de las placas "
            "dentro de las carcasas PETG y presentar el sistema puesto en el escenario de Expotrónica 2026 me confirmó "
            "que un buen proyecto de ingeniería vale tanto por su rigor técnico como por ser realmente cómodo, usable "
            "y honesto con lo que falta por mejorar hacia una versión industrial."
        ],
        accent_hex=HEX_PET_OSC, bg_hex=HEX_PAPEL, title_rgb=RGB_PET_OSC
    )

    add_callout(
        doc,
        "Reflexión Individual — Jorge Carlos Contreras Rodríguez (Diseño Mecánico CAD, Manufactura PETG e Integración)",
        [
            "Participar en el diseño mecánico y la integración física de KNTX me dejó ver de primera mano que el "
            "encapsulado de un dispositivo wearable no es solo una caja estética, sino una pieza crítica que condiciona "
            "la calidad de la señal biomecánica. Al pasar de los primeros bocetos a los modelos definitivos en SolidWorks "
            "e imprimir en PETG, tuvimos que equilibrar tolerancias reales de placas soldadas a mano, el paso de las "
            "bandas elásticas de 25 mm, el acceso limpio al puerto USB-C y el collarín del interruptor KCD1 para evitar "
            "apagados accidentales al correr o que entrara sudor hacia la electrónica.",
            "Uno de los aprendizajes más útiles fue enfrentar con honestidad el compromiso entre volumen y seguridad "
            "eléctrica con placas preperforadas, entendiendo por qué la siguiente iteración natural requiere migrar a "
            "PCB SMD. Ver los módulos impresos ya cerrados con tornillos M2, aguantando una corrida real en la duela "
            "del gimnasio y funcionando frente al jurado en Expotrónica 2026 cerró el semestre con la satisfacción de "
            "haber construido un prototipo tangible, sólido y replicable."
        ],
        accent_hex=HEX_TRAZO, bg_hex=HEX_TARJETA, title_rgb=RGB_PETROLEO
    )

    os.makedirs(os.path.dirname(OUT_DOCX), exist_ok=True)
    doc.save(OUT_DOCX)
    print("OK PC6-A DOCX generado:", OUT_DOCX)


if __name__ == "__main__":
    build_pc6a()
