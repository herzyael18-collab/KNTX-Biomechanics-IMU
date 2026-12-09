#!/usr/bin/env python3
"""
build_pc5_report.py
Genera el Reporte Técnico Oficial de Punto de Control 5 (PC5) del Proyecto KNTX
en formato Word (.docx) siguiendo:
  - Identidad Visual Oficial KNTX (Paleta Petróleo #0F4C5C / #0A3742, Trazo #5E9C9A,
    Papel #F1EFEA, Niebla #CFE1DC, Tinta #111111, Ocre #A87A12, Arcilla #C4561E)
  - Estructura obligatoria de la Guía General de Evidencias PC5/PC6 (Secciones 1.0–7.0)
    y Guía Personalizada KNTX (Matriz de 8 filas + Expediente de Auditoría)
  - Veracidad estricta (Candado 3): únicamente cifras medidas reales, renders CAD reales
    y espacios delimitados para fotos físicas / videos / pruebas de laboratorio pendientes.
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

REPO_ROOT = r"c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU"
FIG_DIR   = os.path.join(REPO_ROOT, "docs", "evidencias", "pc5_figuras")
LOGO_PATH = r"C:\KNTX\KNTX\Resources\AppIcon.png"
OUT_DOCX  = os.path.join(REPO_ROOT, "docs", "reportes", "PC5_Implementacion_y_Validacion_Final_KNTX.docx")

# Paleta Oficial KNTX (Hex sin '#')
HEX_PET_OSC   = "0A3742"
HEX_PETROLEO  = "0F4C5C"
HEX_TRAZO     = "5E9C9A"
HEX_NIEBLA    = "CFE1DC"
HEX_NIEBLA_LT = "EAF2F0"
HEX_PAPEL     = "F1EFEA"
HEX_TARJETA   = "F8F7F3"
HEX_TINTA     = "111111"
HEX_GRIS      = "555555"
HEX_BORDE     = "D9D5CC"
HEX_OCRE      = "A87A12"
HEX_OCRE_LT   = "FBF6E8"
HEX_ARCILLA   = "C4561E"
HEX_ROJO      = "A3241B"

RGB_PET_OSC   = RGBColor(0x0A, 0x37, 0x42)
RGB_PETROLEO  = RGBColor(0x0F, 0x4C, 0x5C)
RGB_TRAZO     = RGBColor(0x5E, 0x9C, 0x9A)
RGB_TINTA     = RGBColor(0x11, 0x11, 0x11)
RGB_GRIS      = RGBColor(0x55, 0x55, 0x55)
RGB_OCRE      = RGBColor(0xA8, 0x7A, 0x12)
RGB_ARCILLA   = RGBColor(0xC4, 0x56, 0x1E)
RGB_WHITE     = RGBColor(0xFF, 0xFF, 0xFF)
RGB_MENTA     = RGBColor(0x8F, 0xD0, 0xC8)


# ============================================================================
# UTILIDADES XML PARA MAQUETACIÓN EDITORIAL A PRUEBA DE DESBORDAMIENTO
# ============================================================================

def set_cell_shading(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_borders(cell, top=None, bottom=None, left=None, right=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for side, spec in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        if spec is not None:
            b = OxmlElement(f"w:{side}")
            b.set(qn("w:val"), spec.get("val", "single"))
            b.set(qn("w:sz"), str(spec.get("sz", 4)))
            b.set(qn("w:space"), "0")
            b.set(qn("w:color"), spec.get("color", HEX_BORDE))
            tcBorders.append(b)
    tcPr.append(tcBorders)


def set_table_borders_clean(table, color=HEX_BORDE):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{HEX_PET_OSC}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{HEX_PET_OSC}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_table_fixed_widths(table, col_widths_in):
    # Escalar automáticamente de 7.0 in a 7.40 in (márgenes editoriales amplios de 0.55 in)
    s = sum(col_widths_in)
    if abs(s - 7.0) < 0.05:
        scale = 7.40 / s
        col_widths_in = [w * scale for w in col_widths_in]
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblLayout = parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>')
    tblPr.append(tblLayout)
    total_twips = int(round(sum(col_widths_in) * 1440))
    tblW = parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_twips}" w:type="dxa"/>')
    tblPr.append(tblW)

    # Configurar tblGrid explícito
    tblGrid = table._tbl.tblGrid
    if tblGrid is not None:
        for child in list(tblGrid):
            tblGrid.remove(child)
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
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def add_page_number_fields(run_container_p):
    def _field(p, instr):
        r1 = p.add_run()
        r1.font.name = "Consolas"
        r1.font.size = Pt(8)
        r1.font.color.rgb = RGB_PETROLEO
        fld1 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
        r1._r.append(fld1)

        r2 = p.add_run()
        r2.font.name = "Consolas"
        r2.font.size = Pt(8)
        r2.font.color.rgb = RGB_PETROLEO
        it = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {instr} </w:instrText>')
        r2._r.append(it)

        r3 = p.add_run()
        r3.font.name = "Consolas"
        r3.font.size = Pt(8)
        r3.font.color.rgb = RGB_PETROLEO
        fld2 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
        r3._r.append(fld2)

        r4 = p.add_run()
        r4.font.name = "Consolas"
        r4.font.size = Pt(8)
        r4.font.color.rgb = RGB_PETROLEO
        fld3 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
        r4._r.append(fld3)

    r = run_container_p.add_run("Página ")
    r.font.name = "Consolas"; r.font.size = Pt(8); r.font.color.rgb = RGB_GRIS
    _field(run_container_p, "PAGE")
    r2 = run_container_p.add_run(" de ")
    r2.font.name = "Consolas"; r2.font.size = Pt(8); r2.font.color.rgb = RGB_GRIS
    _field(run_container_p, "NUMPAGES")


def set_paragraph_bottom_border(p, color=HEX_TRAZO, sz=10):
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/>'
        f'</w:pBdr>'
    )
    pPr.append(pBdr)


# ============================================================================
# COMPONENTES EDITORIALES KNTX
# ============================================================================

def add_h1(doc, num, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r_num = p.add_run(f"{num}  ")
    r_num.font.name = "Consolas"
    r_num.font.size = Pt(13)
    r_num.font.bold = True
    r_num.font.color.rgb = RGB_TRAZO

    r_tit = p.add_run(title.upper())
    r_tit.font.name = "Segoe UI"
    r_tit.font.size = Pt(14)
    r_tit.font.bold = True
    r_tit.font.color.rgb = RGB_PET_OSC
    set_paragraph_bottom_border(p, color=HEX_PETROLEO, sz=12)
    return p


def add_h2(doc, num, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r_num = p.add_run(f"{num} ")
    r_num.font.name = "Consolas"
    r_num.font.size = Pt(11)
    r_num.font.bold = True
    r_num.font.color.rgb = RGB_PETROLEO

    r_tit = p.add_run(title)
    r_tit.font.name = "Segoe UI"
    r_tit.font.size = Pt(11.5)
    r_tit.font.bold = True
    r_tit.font.color.rgb = RGB_PET_OSC
    return p


def add_body(doc, text, bold_prefix="", space_after=5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Segoe UI"
        rb.font.size = Pt(9.8)
        rb.font.bold = True
        rb.font.color.rgb = RGB_PET_OSC
    r = p.add_run(text)
    r.font.name = "Segoe UI"
    r.font.size = Pt(9.8)
    r.font.color.rgb = RGB_TINTA
    return p


def add_bullet(doc, bold_prefix, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.24)
    p.paragraph_format.first_line_indent = Inches(-0.14)
    p.paragraph_format.line_spacing = 1.13
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3.5)

    r_dot = p.add_run("▪  ")
    r_dot.font.name = "Segoe UI"
    r_dot.font.size = Pt(9.0)
    r_dot.font.color.rgb = RGB_PETROLEO

    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Segoe UI"
        rb.font.size = Pt(9.5)
        rb.font.bold = True
        rb.font.color.rgb = RGB_PET_OSC

    r = p.add_run(text)
    r.font.name = "Segoe UI"
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGB_TINTA
    return p


def add_callout(doc, title, body_lines, accent_hex=HEX_PETROLEO, bg_hex=HEX_PAPEL, title_rgb=RGB_PET_OSC):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_widths(tbl, [7.0])
    cell = tbl.cell(0, 0)
    set_row_cant_split(tbl.rows[0])
    set_cell_shading(cell, bg_hex)
    set_cell_margins(cell, top=110, bottom=110, left=160, right=140)
    set_cell_borders(
        cell,
        top={"val": "single", "sz": 4, "color": HEX_BORDE},
        bottom={"val": "single", "sz": 4, "color": HEX_BORDE},
        right={"val": "single", "sz": 4, "color": HEX_BORDE},
        left={"val": "single", "sz": 24, "color": accent_hex},
    )
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(3)
    rt = p0.add_run(title.upper())
    rt.font.name = "Consolas"
    rt.font.size = Pt(9.0)
    rt.font.bold = True
    rt.font.color.rgb = title_rgb

    for idx, ln in enumerate(body_lines):
        p = cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1.13
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2 if idx < len(body_lines) - 1 else 0)
        r = p.add_run(ln)
        r.font.name = "Segoe UI"
        r.font.size = Pt(9.0)
        r.font.color.rgb = RGB_TINTA

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(5)


def add_styled_table(doc, caption_num, caption_title, headers, rows, col_widths, font_pt=8.4, col_aligns=None):
    # Título de tabla estilo APA + KNTX
    p_cap = doc.add_paragraph()
    p_cap.paragraph_format.space_before = Pt(8)
    p_cap.paragraph_format.space_after = Pt(3)
    p_cap.paragraph_format.keep_with_next = True
    r1 = p_cap.add_run(f"Tabla {caption_num}. ")
    r1.font.name = "Consolas"; r1.font.size = Pt(9.0); r1.font.bold = True; r1.font.color.rgb = RGB_PETROLEO
    r2 = p_cap.add_run(caption_title)
    r2.font.name = "Segoe UI"; r2.font.size = Pt(9.2); r2.font.italic = True; r2.font.color.rgb = RGB_TINTA

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders_clean(tbl)

    # Fila de encabezado
    hdr_row = tbl.rows[0]
    set_row_header(hdr_row)
    set_row_cant_split(hdr_row)
    for j, htxt in enumerate(headers):
        c = hdr_row.cells[j]
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(c, HEX_PET_OSC)
        set_cell_margins(c, top=85, bottom=85, left=90, right=90)
        p = c.paragraphs[0]
        p.alignment = col_aligns[j] if col_aligns else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.keep_with_next = True
        r = p.add_run(htxt)
        r.font.name = "Segoe UI"
        r.font.size = Pt(font_pt)
        r.font.bold = True
        r.font.color.rgb = RGB_WHITE

    # Filas de datos
    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        set_row_cant_split(row)
        is_total = any(isinstance(x, str) and x.startswith("TOTAL") for x in rdata[:2])
        bg = HEX_NIEBLA_LT if is_total else (HEX_TARJETA if i % 2 == 1 else "FFFFFF")
        for j, val in enumerate(rdata):
            c = row.cells[j]
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(c, bg)
            set_cell_margins(c, top=65, bottom=65, left=90, right=90)
            p = c.paragraphs[0]
            p.alignment = col_aligns[j] if col_aligns else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08

            txt = str(val)
            r = p.add_run(txt)
            r.font.name = "Segoe UI"
            r.font.size = Pt(font_pt)
            if is_total or j == 0:
                r.font.bold = True
                r.font.color.rgb = RGB_PET_OSC
            elif txt.startswith("CUMPLE") or txt == "Sí":
                r.font.bold = True
                r.font.color.rgb = RGB_PETROLEO
            elif "PARCIAL" in txt or "PENDIENTE" in txt:
                r.font.bold = True
                r.font.color.rgb = RGB_OCRE
            elif "DESVIACIÓN" in txt or "CORREGIDA" in txt:
                r.font.bold = True
                r.font.color.rgb = RGB_ARCILLA
            else:
                r.font.color.rgb = RGB_TINTA

    set_table_fixed_widths(tbl, col_widths)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(5)
    return tbl


def add_figure(doc, img_path, fig_num, caption_text, width_in=7.38):
    # Maximizar tamaño de figura al ancho útil completo (7.38 in) según preferencia docente
    width_in = max(width_in, 7.35)
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_path, width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.left_indent = Inches(0.08)
    p_cap.paragraph_format.right_indent = Inches(0.08)
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(6)
    p_cap.paragraph_format.line_spacing = 1.08
    r1 = p_cap.add_run(f"Figura {fig_num}. ")
    r1.font.name = "Consolas"; r1.font.size = Pt(8.6); r1.font.bold = True; r1.font.color.rgb = RGB_PETROLEO
    r2 = p_cap.add_run(caption_text)
    r2.font.name = "Segoe UI"; r2.font.size = Pt(8.7); r2.font.italic = True; r2.font.color.rgb = RGB_GRIS


# ============================================================================
# CONSTRUCCIÓN DEL DOCUMENTO COMPLETO PC5
# ============================================================================

def build_report():
    doc = Document()

    # Configurar página Carta (8.5 x 11 in) y márgenes amplios (0.55 in izq/der -> 7.40 in útil para figuras grandes)
    for sec in doc.sections:
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11.0)
        sec.top_margin = Inches(0.62)
        sec.bottom_margin = Inches(0.62)
        sec.left_margin = Inches(0.55)
        sec.right_margin = Inches(0.55)
        sec.different_first_page_header_footer = True

        # Encabezado páginas interiores
        hdr = sec.header
        hp = hdr.paragraphs[0]
        hp.paragraph_format.space_after = Pt(2)
        htbl = hdr.add_table(rows=1, cols=2, width=Inches(7.0))
        set_table_fixed_widths(htbl, [4.3, 2.7])
        c0, c1 = htbl.rows[0].cells
        set_cell_margins(c0, top=0, bottom=40, left=0, right=0)
        set_cell_margins(c1, top=0, bottom=40, left=0, right=0)
        set_cell_borders(c0, bottom={"val": "single", "sz": 6, "color": HEX_NIEBLA})
        set_cell_borders(c1, bottom={"val": "single", "sz": 6, "color": HEX_NIEBLA})
        p0 = c0.paragraphs[0]
        r0 = p0.add_run("KNTX  ·  SISTEMA WEARABLE DE CAPTURA INERCIAL (PC5 AS-BUILT)")
        r0.font.name = "Consolas"; r0.font.size = Pt(7.8); r0.font.color.rgb = RGB_GRIS
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r1 = p1.add_run("UNIVERSIDAD MODELO · PROYECTOS VII")
        r1.font.name = "Consolas"; r1.font.size = Pt(7.8); r1.font.bold = True; r1.font.color.rgb = RGB_PETROLEO
        # Eliminar párrafo vacío extra sobre tabla del header
        hp._element.getparent().remove(hp._element)

        # Pie de página interior
        ftr = sec.footer
        fp = ftr.paragraphs[0]
        ftbl = ftr.add_table(rows=1, cols=2, width=Inches(7.0))
        set_table_fixed_widths(ftbl, [5.2, 1.8])
        fc0, fc1 = ftbl.rows[0].cells
        set_cell_margins(fc0, top=40, bottom=0, left=0, right=0)
        set_cell_margins(fc1, top=40, bottom=0, left=0, right=0)
        set_cell_borders(fc0, top={"val": "single", "sz": 4, "color": HEX_BORDE})
        set_cell_borders(fc1, top={"val": "single", "sz": 4, "color": HEX_BORDE})
        fp0 = fc0.paragraphs[0]
        fr0 = fp0.add_run("La nueva forma de moverte  ·  github.com/herzyael18-collab/KNTX-Biomechanics-IMU")
        fr0.font.name = "Consolas"; fr0.font.size = Pt(7.8); fr0.font.color.rgb = RGB_GRIS
        fp1 = fc1.paragraphs[0]
        fp1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        add_page_number_fields(fp1)
        fp._element.getparent().remove(fp._element)

    # Estilo base Normal
    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(9.8)
    normal.font.color.rgb = RGB_TINTA

    # ========================================================================
    # PORTADA EDITORIAL KNTX (PÁGINA 1)
    # ========================================================================
    banner = doc.add_table(rows=1, cols=2)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_widths(banner, [1.45, 5.55])
    bc0, bc1 = banner.rows[0].cells
    set_row_cant_split(banner.rows[0])
    set_cell_shading(bc0, HEX_PET_OSC)
    set_cell_shading(bc1, HEX_PET_OSC)
    set_cell_margins(bc0, top=180, bottom=180, left=160, right=80)
    set_cell_margins(bc1, top=180, bottom=180, left=80, right=180)
    bc0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    bc1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    bp0 = bc0.paragraphs[0]
    bp0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    bp0.paragraph_format.space_after = Pt(0)
    if os.path.exists(LOGO_PATH):
        bp0.add_run().add_picture(LOGO_PATH, width=Inches(1.05))

    bp1 = bc1.paragraphs[0]
    bp1.paragraph_format.space_after = Pt(2)
    br1 = bp1.add_run("UNIVERSIDAD MODELO  ·  ESCUELA DE INGENIERÍA")
    br1.font.name = "Consolas"; br1.font.size = Pt(8.8); br1.font.bold = True; br1.font.color.rgb = RGB_MENTA

    bp2 = bc1.add_paragraph()
    bp2.paragraph_format.space_after = Pt(4)
    br2 = bp2.add_run("INGENIERÍA MECATRÓNICA  ·  25781 PROYECTOS VII (MODELO D+i · AD26)")
    br2.font.name = "Consolas"; br2.font.size = Pt(8.0); br2.font.color.rgb = RGB_WHITE

    bp3 = bc1.add_paragraph()
    bp3.paragraph_format.space_after = Pt(0)
    br3 = bp3.add_run("KNTX  —  LA NUEVA FORMA DE MOVERTE")
    br3.font.name = "Segoe UI"; br3.font.size = Pt(15.5); br3.font.bold = True; br3.font.color.rgb = RGB_WHITE

    # Bloque de título principal
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(22)
    p_sp.paragraph_format.space_after = Pt(2)
    rk = p_sp.add_run("FASE II (IMPLEMENTAR — CDIO)  ·  CIERRE TÉCNICO AS-BUILT")
    rk.font.name = "Consolas"; rk.font.size = Pt(9.5); rk.font.bold = True; rk.font.color.rgb = RGB_TRAZO

    p_tit = doc.add_paragraph()
    p_tit.paragraph_format.space_before = Pt(2)
    p_tit.paragraph_format.space_after = Pt(6)
    rt = p_tit.add_run("PUNTO DE CONTROL 5 (PC5):\nIMPLEMENTACIÓN INTEGRADA Y VALIDACIÓN FINAL")
    rt.font.name = "Segoe UI"; rt.font.size = Pt(21.5); rt.font.bold = True; rt.font.color.rgb = RGB_PET_OSC

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(16)
    p_sub.paragraph_format.line_spacing = 1.2
    rs = p_sub.add_run(
        "Proyecto 10 — Sistema Wearable de Captura de Movimiento Inercial para Biomecánica del Corredor "
        "(Arquitectura Híbrida de 4 Nodos SPI 3 MHz · ESP-NOW · Gateway Dual-Core ESP32-S3 · BLE 5.0 · App iOS KNTX)"
    )
    rs.font.name = "Segoe UI"; rs.font.size = Pt(11.0); rs.font.color.rgb = RGB_GRIS
    set_paragraph_bottom_border(p_sub, color=HEX_PETROLEO, sz=14)

    # Franja KPI de 4 tarjetas editoriales KNTX
    kpi_tbl = doc.add_table(rows=1, cols=4)
    kpi_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_widths(kpi_tbl, [1.75, 1.75, 1.75, 1.75])
    set_row_cant_split(kpi_tbl.rows[0])
    kpis = [
        ("4 NODOS", "SPI 3 MHz As-Built\nLumbar + Pierna Der."),
        ("399.95 Hz", "100 Hz/nodo · Jitter 0 ms\n0 Overflows FreeRTOS"),
        ("1.02 km", "Prueba real en cancha\n55,735 muestras .CSV"),
        ("0.98%", "Costo vs. Movella Xsens\n($2,340 vs. $240k MXN)"),
    ]
    for idx, (big, sub) in enumerate(kpis):
        c = kpi_tbl.cell(0, idx)
        set_cell_shading(c, HEX_PAPEL)
        set_cell_margins(c, top=110, bottom=110, left=90, right=90)
        set_cell_borders(
            c,
            top={"val": "single", "sz": 14, "color": HEX_PETROLEO if idx % 2 == 0 else HEX_TRAZO},
            bottom={"val": "single", "sz": 4, "color": HEX_BORDE},
            left={"val": "single", "sz": 4, "color": HEX_PAPEL if idx == 0 else HEX_BORDE},
            right={"val": "single", "sz": 4, "color": HEX_BORDE},
        )
        p1 = c.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.paragraph_format.space_after = Pt(2)
        rb = p1.add_run(big)
        rb.font.name = "Consolas"; rb.font.size = Pt(14.5); rb.font.bold = True; rb.font.color.rgb = RGB_PET_OSC
        p2 = c.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(0)
        p2.paragraph_format.line_spacing = 1.08
        rs2 = p2.add_run(sub)
        rs2.font.name = "Segoe UI"; rs2.font.size = Pt(8.0); rs2.font.color.rgb = RGB_GRIS

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # Ficha Institucional
    meta_rows = [
        ("Integrantes y Matrículas", "Yael Alejandro Yah Hernández (15234422@modelo.edu.mx)\nJorge Carlos Contreras Rodríguez (15233640@modelo.edu.mx)"),
        ("Docente Titular Evaluador", "Dr. Rodrigo Daniel Solís Ortega (rodrigo.solis@modelo.edu.mx)"),
        ("Categoría / Arquetipo", "Categoría E — Biomecatrónica  |  Arquetipo C (Sistemas Embebidos, Biomédicos e IoT)"),
        ("Alcance Acordado (Semestre 1)", "1 Extremidad Inferior Derecha (Tibia BNO085, Fémur BMI160, Pie BMI160) + Gateway Central Lumbar (ESP32-S3 + BMI160) + App Nativa iOS KNTX"),
        ("Repositorio Digital Oficial", "https://github.com/herzyael18-collab/KNTX-Biomechanics-IMU  (Etiqueta de cierre: v3-AsBuilt)"),
        ("Evidencia Multimedia PC4 / PC5", "PC5 Continuo (49 s, Oculto): https://youtube.com/shorts/xYuzkdGX-VQ\nPC4 Integración: https://youtu.be/6kpxBTlRQXI"),
        ("Fecha, Revisión y Sede", "9 de diciembre de 2026  ·  Rev. 3.0 As-Built  ·  Mérida, Yucatán, México"),
    ]
    add_styled_table(
        doc, "0.1", "Ficha Técnica e Identificación Institucional del Entregable PC5",
        ["Campo de Identificación", "Información Verificada del Proyecto KNTX"],
        meta_rows, [2.15, 4.85], font_pt=8.5
    )

    # Franja inferior de control documental en portada
    ctrl_tbl = doc.add_table(rows=1, cols=3)
    ctrl_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_widths(ctrl_tbl, [2.35, 2.35, 2.30])
    set_row_cant_split(ctrl_tbl.rows[0])
    ctrl_items = [
        "CÓDIGO: KNTX-PC5-2026-REV3",
        "ESTADO: AS-BUILT VALIDADO",
        "MARCO: CDIO FASE II · D+i",
    ]
    for idx, txt in enumerate(ctrl_items):
        cc = ctrl_tbl.cell(0, idx)
        set_cell_shading(cc, HEX_PET_OSC)
        set_cell_margins(cc, top=65, bottom=65, left=80, right=80)
        cp = cc.paragraphs[0]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_after = Pt(0)
        cr = cp.add_run(txt)
        cr.font.name = "Consolas"; cr.font.size = Pt(7.6); cr.font.bold = True; cr.font.color.rgb = RGB_MENTA

    doc.add_page_break()

    # ========================================================================
    # RESUMEN EJECUTIVO, CONTROL DE VERSIONES E ÍNDICE GENERAL (PÁGINA 2)
    # ========================================================================
    add_h1(doc, "0.0", "Resumen Ejecutivo, Control Documental e Índice General")
    add_callout(
        doc,
        "Resumen Ejecutivo (Abstract Técnico — Cierre de Fase II)",
        [
            "KNTX es un sistema wearable inercial de bajo costo diseñado para cuantificar la biomecánica de extremidad "
            "inferior en campo con rigor de laboratorio. Al cierre del Punto de Control 5 (PC5), el sistema pasó de un "
            "montaje parcial en protoboard de 2 nodos (PC4) a cuatro módulos autónomos soldados en placa perforada con "
            "baterías LiPo de 3.7 V (400 mAh), protección HW-373 (TP4056 + DW01A/FS8205A), carcasas paramétricas diseñadas "
            "en SolidWorks para PETG y una aplicación nativa iOS en SwiftUI comunicada por Bluetooth LE 5.0.",
            "En pruebas verificables en banco, cuerpo y campo se consolidaron 55,735 muestras crudas (.CSV en GitHub) "
            "alcanzando 399.95 Hz agregados (99.94–100.00 Hz por nodo), jitter percentil 95 de 0.00 ms, deriva estática "
            "< 1.0 °/min sin magnetómetro, inmunidad a Gimbal Lock (-83.87° a +157.34°) y operación continua sin cables "
            "en el gimnasio de la Universidad Modelo (carrera real de 1.02 km en 5:56 min y salto vertical de 46 cm), "
            "con un gasto ejecutado de $2,340 MXN (< 1% del costo de Movella Xsens MVN Awinda)."
        ],
        accent_hex=HEX_PET_OSC, bg_hex=HEX_PAPEL, title_rgb=RGB_PET_OSC
    )

    rev_rows = [
        ("v1.0 (PC2)", "Oct 2026", "Definición de requisitos (RF/RP/RQ), arquitectura de 12 nodos BNO085 y presupuesto ($7,451 MXN)."),
        ("v2.0 (PC4)", "Nov 2026", "Banco en protoboard de 2 nodos (SPI 3 MHz), validación de deriva < 1 °/min y transición a arquitectura híbrida."),
        ("v3.0 (PC5)", "Dic 2026", "4 módulos soldados portátiles, firmware Dual-Core v3.1 (80 MHz), CAD SolidWorks PETG, App iOS real y prueba de campo 1.02 km."),
    ]
    add_styled_table(
        doc, "0.2", "Control de Versiones y Evolución del Sistema KNTX (Fase I → Cierre Fase II)",
        ["Versión / Hito", "Fecha", "Resumen de Evolución Verificada"],
        rev_rows, [1.10, 0.90, 5.00], font_pt=8.2
    )

    toc_rows = [
        ("Sección 1.0", "Introducción y Resolución Definitiva de Desafíos PC4", "Objetivo SMART, alcance Semestre 1 y cierre de deuda técnica PC4."),
        ("Sección 2.0", "Implementación Final Integrada (Estado As-Built)", "Electrónica 4 nodos, CAD PETG + corte mecánico, fotos reales de taller y App iOS."),
        ("Sección 3.0", "Pruebas Finales y Validación Experimental (Banco, Cuerpo y Campo)", "55,735 muestras CSV, validación 4 nodos a 100 Hz y corrida real de 1.02 km en gimnasio."),
        ("Sección 4.0", "Matriz de Cumplimiento Final (PC2 vs. PC5)", "Cruce consolidado de 8 bloques sobre el 100% de requisitos RF, RP y RQ."),
        ("Sección 5.0", "Expediente de Auditoría, Desviaciones y Cierre del Proyecto", "5.1 Desviaciones (10%), 5.2 Cierre presupuestal (5%), 5.3 Gantt y GitHub (5%)."),
        ("Sección 6.0", "Conclusiones y Transición a Fase III (PC6)", "Dictamen técnico FAT vs. SAT y hoja de ruta hacia Memoria APA + Artículo IEEE."),
        ("Sección 7.0", "Referencias Técnicas y Normativas (APA 7ª Ed.)", "21 fuentes científicas, datasheets de hardware y normativas ISO/IEC citadas."),
    ]
    add_styled_table(
        doc, "0.3", "Mapa de Contenidos y Trazabilidad Directa con la Rúbrica Oficial de PC5",
        ["Sección", "Título Oficial", "Alcance y Evidencia Documentada"],
        toc_rows, [1.05, 2.55, 3.40], font_pt=8.2
    )

    add_callout(
        doc,
        "Declaración de Veracidad Científica y Trazabilidad (Candado 3 — Guía PC5)",
        [
            "Todas las cifras experimentales, curvas, dimensiones .STL, fotografías de hardware, capturas reales de iPhone "
            "y fotogramas de campo provienen directamente del prototipo físico KNTX y de sus 55,735 muestras .CSV en GitHub.",
            "Los ensayos presenciales aún programados en laboratorio de Mecatrónica o caminadora (oscilogramas SPI/latencia, "
            "descarga térmica 3 h, estudio Kinovea con 8–10 corredores e IP54/lavado) se reportan de forma transparente como "
            "'PARCIAL / PENDIENTE' sin fabricar datos."
        ],
        accent_hex=HEX_PETROLEO, bg_hex=HEX_NIEBLA_LT, title_rgb=RGB_PET_OSC
    )

    # ========================================================================
    # SECCIÓN 1.0 — INTRODUCCIÓN Y RESOLUCIÓN DE DESAFÍOS PC4
    # ========================================================================
    add_h1(doc, "1.0", "Introducción y Resolución Definitiva de Desafíos PC4")

    add_h2(doc, "1.1", "Resumen del Estado del Proyecto y Reafirmación del Objetivo SMART")
    add_body(
        doc,
        "El proyecto KNTX (Proyecto 10 — Categoría E: Biomecatrónica) aborda la brecha tecnológica y económica entre "
        "los sistemas comerciales de captura óptica/inercial de movimiento (p. ej., Movella Xsens MVN Awinda, ~240,000 MXN) "
        "y la necesidad de corredores amateur, entrenadores y fisioterapeutas de cuantificar su cinemática articular fuera "
        "del laboratorio. El objetivo general SMART establecido en el PC2 consiste en desarrollar e integrar un sistema "
        "wearable de captura de movimiento inercial con fusión sensorial a 100 Hz sostenidos, sincronización inalámbrica "
        "ESP-NOW y transmisión Bluetooth LE hacia una interfaz móvil para análisis biomecánico en diciembre de 2026."
    )
    add_body(
        doc,
        "Conforme al alcance acordado con el docente titular para el cierre del Semestre 1 (FAT / MVP completamente "
        "integrado de 1 extremidad inferior + segmento lumbar), el prototipo KNTX evolucionó desde el banco parcial en "
        "protoboard de 2 nodos evaluado en PC4 hasta un sistema wearable portátil de 4 módulos físicos autónomos "
        "(Nodo 0 Lumbar ESP32-S3, Nodo 1 Tibia BNO085, Nodo 2 Fémur BMI160 y Nodo 3 Pie BMI160), alimentados por "
        "baterías LiPo con módulo de carga y protección HW-373 (TP4056 + DW01A/FS8205A), alojados en carcasas diseñadas "
        "en SolidWorks e impresas en 3D en PETG, y conectados sin cables mediante BLE 5.0 a la aplicación nativa iOS KNTX."
    )

    add_h2(doc, "1.2", "Resolución de Raíz de los Desafíos Pendientes del PC4")
    add_body(
        doc,
        "En la entrega del PC4 quedaron registrados seis frentes de deuda técnica para consolidar el sistema As-Built "
        "del PC5. La Tabla 1.1 sintetiza la resolución de raíz ejecutada sobre cada uno de ellos."
    )

    res_pc4_rows = [
        ("1. Sustitución de sensores y bus SPI único",
         "En PC4 solo operaban 2 nodos (BNO085 en Tibia y MPU-6050 en Fémur en I2C/ESP32 WROOM-32); faltaban Fémur, Pie y Lumbar en SPI 3 MHz.",
         "Se consolidó la Arquitectura Híbrida avalada: Nodo 1 Tibia conserva Bosch BNO085 (SPI 3 MHz + INT) y Nodos 0, 2 y 3 migran a Bosch BMI160 por SPI 3 MHz (106 µs/lectura en S3) con filtro Madgwick adaptativo anti-aceleración."),
        ("2. Eliminación de protoboards (As-Built)",
         "Montaje provisional sobre protoboards con alimentación por cables USB sin autonomía portátil.",
         "Los 4 módulos fueron soldados en placas perforadas compactas con interruptor físico ON/OFF, batería LiPo 3.7 V y módulo HW-373 (DW01A+FS8205A), eliminando todo cableado provisional."),
        ("3. Encapsulado mecánico PETG",
         "En PC4 únicamente existía un modelo paramétrico preliminar en OpenSCAD sin validar ensamble final.",
         "Se rediseñaron las 4 piezas definitivas en SolidWorks (.SLDPRT / .STL) con ranuras para banda elástica, acceso a puerto USB-C, ventana de switch, labio de cierre y grabado de marca KNTX."),
        ("4. Deriva de yaw en cinemática sagital",
         "Al operar en 6-DOF sin magnetómetro (para inmunidad al hierro de caminadoras), la deriva en yaw contaminaba el cuaternión relativo al caminar.",
         "Se implementó el modelo sagital de Seel et al. (2014) proyectando el vector de gravedad local sobre la base ortonormal en postura neutral ('c') y ejes de bisagra calibrados, logrando ángulos inmunes a deriva yaw."),
        ("5. Coexistencia ESP-NOW + BLE 5.0 en S3",
         "En ESP32 Core 4.0.0 la inicialización asíncrona de Wi-Fi provocaba MAC 00:00:00:00:00:00 y el caché GATT de Windows dejaba sesiones BLE zombi.",
         "Se corrigió la espera a WiFi.STA.started(), esp_now_set_wake_window(65535), aislamiento BLE en Núcleo 0 con mailbox xQueueOverwrite(1) a 25 Hz y perfil anti-caída de 80 MHz (+3 dBm BLE / 8.5 dBm Wi-Fi Sync)."),
        ("6. Interfaz móvil de deportista (RF-06/08)",
         "En PC4 solo se contaba con un HMI de escritorio en Python por USB.",
         "Se desarrolló la aplicación nativa iOS KNTX en SwiftUI (27 módulos, CoreBluetooth BLE 5.0, pierna animada, cadencia, detector de pisadas, Coach de voz y Grabadora.swift a CSV) junto al dashboard auxiliar de laboratorio."),
    ]
    add_styled_table(
        doc, "1.1", "Cierre de Brechas y Resolución de Raíz de los Desafíos Pendientes del PC4",
        ["Desafío Pendiente PC4", "Estado al Cierre de PC4", "Solución Definitiva Implementada en PC5"],
        res_pc4_rows, [1.55, 2.35, 3.10], font_pt=8.3
    )

    # ========================================================================
    # SECCIÓN 2.0 — IMPLEMENTACIÓN FINAL INTEGRADA (AS-BUILT)
    # ========================================================================
    add_h1(doc, "2.0", "Implementación Final Integrada (Estado As-Built)")

    add_h2(doc, "2.1", "Arquitectura Electrónica y Firmware Dual-Core FreeRTOS v3.1")
    add_body(
        doc,
        "El sistema KNTX opera bajo una topología en estrella inalámbrica sobre ESP-NOW (canal fijo 1, tramas binarias "
        "empaquetadas de 36 bytes a 100 Hz por nodo) convergiendo en el Gateway Central ESP32-S3-WROOM-1 N16R8 ubicado "
        "en la espalda baja (L4–L5). La Figura 2.1 detalla la integración extremo a extremo y la segregación estricta de "
        "cargas entre ambos núcleos del procesador ESP32-S3 en su firmware final v3.1 (gateway_s3_freertos.ino)."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_01_arquitectura_asbuilt.png"),
        "2.1",
        "Arquitectura integral As-Built del sistema KNTX PC5: 3 satélites ESP32-C3 en SPI 3 MHz (15 dBm ESP-NOW), "
        "Gateway Lumbar Dual-Core ESP32-S3 (80 MHz, Núcleo 0 dedicado a radio ESP-NOW/BLE y Núcleo 1 a cinemática Seel 2014 "
        "a 100 Hz), aplicación nativa iOS SwiftUI por BLE 5.0 y suite Python de validación.",
        width_in=6.80
    )

    pinout_rows = [
        ("Nodo 0 · Lumbar\n(Gateway Central)", "ESP32-S3 N16R8\n+ Bosch BMI160", "FSPI 3 MHz: SCK=12, MISO=13,\nMOSI=11, CS=10 | Trig=GPIO4", "Core 0: ESP-NOW + BLE (+3 dBm)\nCore 1: BMI160 (106 µs) + Seel 2014", "LiPo 3.7 V + HW-373\n+ Switch -> Pin 5V"),
        ("Nodo 1 · Tibia\n(Impacto > 3.0 g)", "ESP32-C3 SuperMini\n+ Bosch BNO085", "SPI 3 MHz: SCK=4, MISO=5,\nMOSI=6, CS=7, INT=2, RST=3", "SH-2 Game Rotation Vector (6-DOF)\n+ Acel 100 Hz guiado por INT (1.37 ms)", "LiPo 3.7 V + HW-373\n+ Switch -> Pin 5V"),
        ("Nodo 2 · Fémur\n(Muslo Lateral)", "ESP32-C3 SuperMini\n+ Bosch BMI160", "SPI 3 MHz: SCK=4, MISO=5,\nMOSI=6, CS=7 | Trig=GPIO10", "Madgwick 6-DOF beta adaptativo\n(0.05..0.002) + auto-recuperación SPI", "LiPo 3.7 V + HW-373\n+ Switch -> Pin 5V"),
        ("Nodo 3 · Pie\n(Empeine Tenis)", "ESP32-C3 SuperMini\n+ Bosch BMI160", "SPI 3 MHz: SCK=4, MISO=5,\nMOSI=6, CS=7 | Trig=GPIO10", "Madgwick 6-DOF beta adaptativo\n+ calibración remota ('c') 15 dBm", "LiPo 3.7 V + HW-373\n+ Switch -> Pin 5V"),
    ]
    add_styled_table(
        doc, "2.1", "Especificación As-Built de Hardware, Pinout SPI 3 MHz y Firmware por Módulo KNTX",
        ["Segmento", "MCU + IMU", "Bus SPI 3 MHz / Pines", "Procesamiento Embebido", "Alimentación"],
        pinout_rows, [1.20, 1.30, 1.55, 1.75, 1.20], font_pt=8.1
    )

    add_h2(doc, "2.2", "Diseño Mecánico CAD en SolidWorks, Metrología STL y Presupuesto Másico")
    add_body(
        doc,
        "Las carcasas definitivas fueron modeladas paramétricamente en SolidWorks (hardware/carcasas/pc5/) y exportadas "
        "a malla cerrada .STL para manufactura aditiva en filamento PETG (resistente a humedad, sudor e impacto mecánico). "
        "Cada envolvente incorpora ranuras integradas para banda elástica de 25 mm, ventana superior para interruptor "
        "deslizante ON/OFF, acceso lateral ovalado para el puerto USB-C del cargador HW-373, labio perimetral de cierre "
        "antipolvo/antisalpicaduras y bajorrelieve con el logotipo tipográfico KNTX (Figura 2.2)."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_02_cad_solidworks_panel.png"),
        "2.2",
        "Vistas isométricas reales exportadas desde SolidWorks de las cuatro piezas definitivas en PETG: Base y Tapa del "
        "Gateway Lumbar ESP32-S3 (A–B) y Base y Tapa de los Módulos Satélite ESP32-C3 (C–D) con metrología extraída "
        "directamente de las mallas binarias .STL.",
        width_in=6.80
    )

    add_body(
        doc,
        "Para garantizar ensamble libre de holguras, protección del paquete LiPo y acceso ergonómico al interruptor físico "
        "KCD1 y al cargador USB-C HW-373 sin abrir ranuras laterales vulnerables al sudor, la carcasa se resolvió en "
        "dos piezas con cierre vertical envolvente (Base Cuna + Tapa Superior), según el corte de ingeniería de la Figura 2.3."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_13_corte_mecanico_carcasa.png"),
        "2.3",
        "Sección transversal de ensamble, distribución en planta y especificaciones constructivas de la carcasa PETG en "
        "dos piezas: aislamiento de LiPo en el fondo, collarín superior para interruptor KCD1 (21.6 × 15.6 mm), puerto "
        "USB-C al ras, almohadilla antideslizante EVA de 2 mm y 4 barrenos M2 ocultos desde la base.",
        width_in=6.80
    )

    stl_rows = [
        ("KNTX_Gateway_S3_Base.STL", "74.80 × 56.30 × 12.50 mm", "19.15 cm³", "~18.2 g (PETG 25%)", "Ranura cinturón + apoyo PCB S3"),
        ("KNTX_Gateway_S3_Tapa.STL", "74.80 × 56.30 × 16.50 mm", "13.28 cm³", "~12.6 g (PETG 25%)", "Switch + USB-C + grabado KNTX"),
        ("KNTX_Satelite_Base.STL",   "56.80 × 54.80 × 13.00 mm", "15.06 cm³", "~14.3 g (PETG 25%)", "Alojamiento LiPo 400 mAh + C3"),
        ("KNTX_Satelite_Tapa.STL",   "56.80 × 54.80 × 18.50 mm", "11.25 cm³", "~10.7 g (PETG 25%)", "Switch + USB-C + grabado KNTX"),
        ("TOTAL SATÉLITE ENSAMBLADO", "56.80 × 54.80 × ~26.5 mm", "26.31 cm³ (sólido)", "~42.3 g (incl. electrónica + LiPo)", "CUMPLE RP-09 (< 50 g)"),
    ]
    add_styled_table(
        doc, "2.2", "Metrología Dimensional y Másica Extraída de los Archivos CAD SolidWorks (.STL) de PC5",
        ["Archivo CAD / Ensamble", "Dimensiones Exteriores", "Volumen Sólido STL", "Masa Estimada (PETG)", "Observación / Criterio RP-09"],
        stl_rows, [1.65, 1.45, 1.15, 1.35, 1.40], font_pt=8.1
    )

    add_body(
        doc,
        "Nota metrológica honesta sobre RP-09: la masa total estimada del satélite ensamblado (~42.3 g, que se confirmará "
        "en báscula digital en la prueba PV-10) cumple holgadamente el criterio de < 50 g. El volumen exterior de la "
        "envolvente satélite soldada sobre placa perforada (~82.5 cm³ envolvente rectangular para alojar placa preperforada, "
        "switch, conector HW-373 y batería LiPo sin riesgo de cortocircuito) excede la cota preliminar de 40 cm³ pensada en "
        "PC2 para PCB SMD miniaturizada de 4 capas; esta desviación constructiva se analiza en el Expediente de Desviaciones "
        "(Sección 5.1) y se resolverá en la migración a PCB SMD de Fase III."
    )

    add_h2(doc, "2.3", "Evidencia Fotográfica Real de Módulos Soldados y Colocación Anatómica")
    add_body(
        doc,
        "A diferencia de la etapa PC4 (protoboards sobre mesa), los cuatro módulos KNTX fueron consolidados físicamente "
        "en placas perforadas soldadas, equipados con baterías LiPo de 3.7 V y 400 mAh (1.48 Wh), cargador-protector "
        "HW-373 (TP4056 + DW01A), interruptor KCD1 de corte total y bandas elásticas de sujeción con Velcro (Figura 2.4). "
        "La Figura 2.5 detalla su ubicación corporal estandarizada y ejes de bisagra uHinge para el modelo Seel (2014)."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_10_hardware_asbuilt_real.png"),
        "2.4",
        "Evidencia fotográfica real de taller de los cuatro módulos KNTX soldados y autónomos en batería: Nodo 0 Lumbar "
        "(Gateway ESP32-S3 DevKitC-1), Nodo 1 Tibia (ESP32-C3 + GY-BNO085), Nodo 2 Fémur (ESP32-C3 + BMI160) y Nodo 3 "
        "Pie (ESP32-C3 + BMI160), cada uno montado con HW-373, LiPo 400 mAh, interruptor físico y banda elástica Velcro.",
        width_in=6.80
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_03_montaje_anatomico_kntx.png"),
        "2.5",
        "Guía anatómica As-Built de colocación corporal y marcos de referencia locales (ISB / Seel et al., 2014) para los "
        "cuatro módulos KNTX. Al presionar calibrar ('c') en postura neutral (N-Pose), cada nodo alinea automáticamente su "
        "vector de gravedad local eliminando la necesidad de magnetómetro.",
        width_in=6.75
    )

    add_h2(doc, "2.4", "Aplicación Nativa iOS KNTX (SwiftUI / BLE 5.0) y Evidencia Real en iPhone")
    add_body(
        doc,
        "Como interfaz final de usuario (RF-06 y RF-08), se desarrolló la aplicación móvil nativa KNTX para iOS 17+ en "
        "SwiftUI y Swift 6 (compilada desde Windows + WSL Ubuntu 24.04 con xtool e instalada en iPhone real vía Sideloadly), "
        "bajo la dirección visual de marca 'Laboratorio Editorial · Paleta Petróleo' (#0F4C5C, #F1EFEA, #111111). "
        "Bajo el principio de diseño 'el atleta ve resultados, nunca ángulos', la app traduce la telemetría BLE 5.0 de "
        "14 campos en métricas deportivas respaldadas por literatura: índice de técnica 0–100 (impacto tibial, flexión de "
        "rodilla al contacto ~12–30° según Heiderscheit et al., 2011, cadencia y constancia), umbral de pisada fuerte "
        "(≥ 3.0 g caminando; ≥ 7.8 g corriendo ante la saturación física de ±8 g del BNO085, Crowell & Davis, 2011; "
        "Milner et al., 2006), trazado cinemático del tobillo en 40 puntos por ciclo, coach de voz, modo básquetbol "
        "(altura de salto h = g·t²/8 por tiempo de vuelo), motor de alertas de salud de 3 niveles (Nielsen et al., 2014), "
        "expediente PDF de 2 páginas para fisioterapeuta y grabación continua en segundo plano con exportación a .CSV "
        "(Grabadora.swift). La Figura 2.6 muestra capturas reales tomadas directamente en iPhone conectado a los 4 módulos."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_11_app_ios_evidencia_real.png"),
        "2.6",
        "Evidencia real de la aplicación nativa iOS KNTX ejecutándose en iPhone: (A) LabView conectado por BLE 5.0 a "
        "KNTX_Gateway_S3 con 4/4 sensores activos (100/99/99/99 Hz, 34 paq/s); (B) consola de tramas crudas de 14 campos "
        "cada 30 ms; (C) pantalla Inicio con sesiones reales grabadas (carrera 1.02 km y básquet 46 cm); (D) Progreso con "
        "regla de sobrecarga semanal >30% (Nielsen et al., 2014); y (E) Moments con hitos reales del corredor.",
        width_in=6.85
    )

    app_rows = [
        ("BLEManager.swift", "CoreBluetooth BLE 5.0 (iOS)", "Enlace con KNTX_Gateway_S3 (UUIDs ...def0/def1/def2), decodificación CSV de 14 campos, cadencia SPM = 120/dt, detección de pisadas fuertes y remuestreo de ciclos a 40 puntos."),
        ("EnVivoView.swift + PiernaView.swift", "Interfaz Deportista (SwiftUI)", "Carrera en vivo con pierna anatómica articulada, cadencia, mapa GPS (MapaRutaView), coach de voz + metrónomo (Coach.swift), registro de dolor (DolorView) y grabación en segundo plano."),
        ("Grabadora.swift + LabView.swift", "Instrumentación y Exportación CSV", "Graba cada trama BLE cruda con sello de tiempo y eventos en Archivos › iPhone › KNTX; pantalla oculta de Laboratorio (Hz por nodo, ángulos, g y comandos 'c','f','t','0')."),
        ("Salud.swift + Expediente.swift + Compartir.swift", "Salud Clínica y Reportes", "Check-in matutino, reglas de 3 niveles (Atención / Dolor vigilado / Consulta), PDF de 2 páginas para fisioterapeuta, revelación animada del trazo y 8 plantillas de exportación."),
        ("kntx_athlete_app.py + analysis.py", "Suite Laboratorio PC (Python)", "Dashboard auxiliar HTTP/SSE (puerto 8765) con auto-transición USB COM4 → BLE 5.0, registro RF-08 de 12 columnas y análisis Grood & Suntay, Bland-Altman, ICC y deriva yaw."),
    ]
    add_styled_table(
        doc, "2.3", "Arquitectura de Software As-Built: Aplicación Nativa iOS KNTX y Suite de Validación",
        ["Módulo / Archivo", "Plataforma / Rol", "Funcionalidad Verificada en PC5"],
        app_rows, [1.75, 1.55, 3.70], font_pt=8.1
    )

    add_callout(
        doc,
        "Evidencia Multimedia Continua As-Built (Video Verificado en YouTube — Acceso por Enlace)",
        [
            "• Video Oficial PC5 — Demostración Continua Sin Cortes (49 s, YouTube Oculto): https://youtube.com/shorts/xYuzkdGX-VQ "
            "— Muestra en una sola toma el encendido en batería de los 4 módulos colocados sobre el cuerpo (Lumbar S3, Fémur, Tibia y Pie), "
            "el enlace inalámbrico BLE 5.0 con la app nativa iOS ('Tus sensores están listos'), la calibración postural ('Párate derecho y quieto') y el registro en vivo.",
            "• Video Complementario de Campo (63.2 s, Gimnasio Universidad Modelo) y Recorrido App iOS (11.7 s): Fotogramas de "
            "validación en duela (carrera 1.02 km y salto vertical 46 cm) integrados en las Figuras 2.6 y 3.5."
        ],
        accent_hex=HEX_PETROLEO, bg_hex=HEX_NIEBLA_LT, title_rgb=RGB_PET_OSC
    )

    # ========================================================================
    # SECCIÓN 3.0 — PRUEBAS FINALES Y VALIDACIÓN DE REQUISITOS
    # ========================================================================
    add_h1(doc, "3.0", "Pruebas Finales y Validación Experimental de Requisitos")

    add_h2(doc, "3.1", "Inventario de Registros Crudos Verificables (.CSV en GitHub)")
    add_body(
        doc,
        "A lo largo de la integración de PC4 y la consolidación de 4 nodos de PC5 se acumularon 55,735 muestras reales "
        "almacenadas en formato abierto .CSV (RF-08) dentro del directorio docs/evidencias/ del repositorio público. "
        "La Tabla 3.1 concentra la trazabilidad completa de las corridas experimentales analizadas en este reporte."
    )

    csv_rows = [
        ("EXP-01", "evidencia_antes_uart115200.csv", "2,071", "2 (N1, N2)", "Línea base UART 115.2k (cuello de botella: ~69.2 Hz, P95 = 10 ms)."),
        ("EXP-02", "pv01_pv03_pv06_reposo_60s.csv", "12,016", "2 (N1, N2)", "Reposo 60 s (PV-01/03/06): 100.0 Hz, Jitter P95 ≤ 1 ms, deriva 0.021 y 0.977 °/min."),
        ("EXP-03", "pv07_gimballock_failsafe_oficial.csv", "4,852", "2 (N1, N2)", "Barrido 0°→136.4° sin Gimbal Lock, impacto 3.59 g y Fail-Safe en vivo (12.8 s)."),
        ("EXP-04", "kntx_live_20261124_114104.csv", "12,344", "2 (N1, N2)", "Sesión dinámica 61.6 s a 100.00 Hz (0.19° a 166.99°, 100% paquetes)."),
        ("EXP-05", "kntx_live_20261124_115539.csv", "17,387", "2 (N1, N2)", "Multi-patrón con signo 86.9 s (-83.87° a +157.34°, picos 4.31 g, 100.00 Hz)."),
        ("EXP-06 (PC5)", "kntx_4nodos_banco_pc5.csv", "3,200", "4 (N0..N3)", "4 nodos simultáneos en banco (399.95 Hz agregados, P95 = 0.00 ms, σ=0.01°)."),
        ("EXP-07 (PC5)", "kntx_4nodos_calibrado_cuerpo_pc5.csv", "3,865", "4 (N0..N3)", "4 nodos portátiles en cuerpo tras calibración remota ('c'): Rodilla y Tobillo estables."),
        ("TOTAL", "7 archivos .CSV auditables", "55,735", "Hasta 4 nodos", "100% trazables en GitHub (docs/evidencias/) + prueba BLE 5.0 13,657 tramas."),
    ]
    add_styled_table(
        doc, "3.1", "Inventario de Corridas Experimentales Reales (.CSV) Ejecutadas en PC4–PC5",
        ["ID Corrida", "Archivo en docs/evidencias/", "Muestras", "Nodos", "Hallazgo Cuantitativo Verificado"],
        csv_rows, [0.85, 2.05, 0.72, 0.78, 2.60], font_pt=8.0
    )

    add_h2(doc, "3.2", "Validación Multi-Nodo Simultánea a 100 Hz y Sincronía SNTP (PV-01 / PV-03)")
    add_body(
        doc,
        "En el ensayo EXP-06 (kntx_4nodos_banco_pc5.csv, duración 8.001 s) los cuatro módulos físicos —Gateway Lumbar "
        "ESP32-S3 + Bosch BMI160 local y tres satélites inalámbricos ESP32-C3 (Tibia BNO085, Fémur BMI160 y Pie BMI160)— "
        "transmitieron simultáneamente hacia la cola FreeRTOS g_rxQueue (1,000 espacios). Se registraron exactamente "
        "800 muestras por nodo (3,200 totales, 399.95 Hz agregados) con 0 desbordamientos de cola, periodo mediano "
        "exacto de 10.00 ms y jitter percentil 95 de 0.00 ms, cumpliendo con amplio margen el requisito más crítico RP-01 "
        "(100 Hz efectivos, ≥ 95% paquetes y jitter < 5 ms). Los resultados se presentan en la Figura 3.1 y Tabla 3.2."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_04_validacion_4nodos_banco.png"),
        "3.1",
        "Resultados experimentales de los 4 nodos simultáneos en banco (EXP-06, 3,200 muestras): (A) frecuencia sostenida "
        "entre 99.94 y 100.00 Hz por segmento; (B) verificación estática de gravedad |a| ≈ 1.00 g; (C) histograma de periodo "
        "inter-muestra centrado en 10.00 ms con jitter P95 = 0.00 ms; (D) estabilidad de ángulo de rodilla (-0.004° ± 0.007°).",
        width_in=6.80
    )

    t32_rows = [
        ("Nodo 0 · Lumbar (S3 + BMI160 SPI)", "800 / 800", "100.00 Hz", "10.00 ms", "0.00 ms", "0.98 ± 0.004 g", "CUMPLE"),
        ("Nodo 1 · Tibia (C3 + BNO085 SPI)",  "800 / 800", "99.99 Hz",  "10.00 ms", "0.00 ms", "1.03 ± 0.003 g", "CUMPLE"),
        ("Nodo 2 · Fémur (C3 + BMI160 SPI)",  "800 / 800", "99.94 Hz",  "10.00 ms", "0.00 ms", "1.00 ± 0.002 g", "CUMPLE"),
        ("Nodo 3 · Pie (C3 + BMI160 SPI)",    "800 / 800", "99.94 Hz",  "10.00 ms", "0.00 ms", "1.00 ± 0.003 g", "CUMPLE"),
    ]
    add_styled_table(
        doc, "3.2", "Métricas Cuantitativas por Nodo en Operación Simultánea de 4 Segmentos (EXP-06)",
        ["Módulo Instrumentado", "Muestras", "Frec. Efectiva", "Δt Mediana", "Jitter P95", "Aceleración |a|", "Dictamen"],
        t32_rows, [1.85, 0.80, 0.90, 0.80, 0.78, 1.07, 0.80], font_pt=8.1
    )

    add_h2(doc, "3.3", "Validación Integrada en Cuerpo con Calibración Remota y Seel 2014 (RF-02 / RF-03)")
    add_body(
        doc,
        "Tras colocar los cuatro módulos encapsulados sobre la pierna derecha y espalda baja mediante bandas elásticas, "
        "se ejecutó el comando de calibración remota en postura neutral ('c', duración total < 2 s frente al límite de "
        "7 min de RF-03). El Gateway transmitió la orden reset_calib=1 por broadcast ESP-NOW para recalibrar sesgos "
        "giroscópicos de los 3 BMI160 y fijar el vector de gravedad local eUp (Seel et al., 2014). En EXP-07 (3,865 "
        "muestras, Figura 3.2) todos los nodos reportaron Calib_Status = 3 y mantuvieron ángulos sagitales estables en "
        "bipedestación (Rodilla = 13.06° ± 0.38°; Tobillo = 6.66° ± 0.44°) sin ninguna deriva atribuible al eje yaw."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_05_validacion_4nodos_cuerpo.png"),
        "3.2",
        "Validación de los 4 nodos colocados en cuerpo tras calibración remota N-Pose (EXP-07, 3,865 muestras): "
        "(A) estabilidad de flexión de rodilla (13.05° ± 0.40°) y ángulo de tobillo (6.68° ± 0.49°) sin deriva por yaw; "
        "(B) aceleración simultánea en los cuatro segmentos anatómicos.",
        width_in=6.75
    )

    add_h2(doc, "3.4", "Estabilidad de Orientación (PV-06), Inmunidad a Gimbal Lock, Impacto > 3.0 g y Fail-Safe")
    add_body(
        doc,
        "La Figura 3.3 consolida la validación de tres requisitos críticos de confiabilidad: (A) en reposo continuo "
        "de 60 s en modo 6-DOF sin magnetómetro (EXP-02, 12,016 muestras), la deriva de yaw medida fue de 0.021 °/min "
        "en el BNO085 y de 0.977 °/min en Madgwick 6-DOF (y 0.680 °/min en el BMI160 Lumbar en EXP-06), todos muy por "
        "debajo del criterio RP-03 (< 3.0 °/min); (B) en EXP-03 se verificó un barrido continuo hasta 136.36° superando "
        "la singularidad de 90° sin Gimbal Lock y una desconexión física deliberada del Nodo 2 (t = 17.2 s a 30.0 s) "
        "aislada limpiamente por el mecanismo Fail-Safe sin interrumpir el Nodo 1 ni el enlace BLE, con auto-reconexión "
        "instantánea al energizar nuevamente el satélite; y (C) detección en vivo de impacto tibial de 3.59 g (> 3.0 g RF-05)."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_06_deriva_y_failsafe.png"),
        "3.3",
        "Validación de estabilidad y tolerancia a fallos: (A) deriva acumulada de yaw en 60 s (PV-06) por debajo del umbral "
        "RP-03 de 3.0 °/min; (B) barrido angular continuo hasta 136.36° sin Gimbal Lock y aislamiento Fail-Safe durante "
        "12.8 s de desconexión física del Nodo 2; (C) detección de impacto tibial de 3.59 g superando el umbral de 3.0 g (RF-05).",
        width_in=6.80
    )

    add_body(
        doc,
        "Adicionalmente, la Figura 3.4 muestra el ensayo dinámico multi-patrón de 86.9 s (EXP-05, 17,387 muestras a "
        "100.00 Hz exactos y 0% pérdida), demostrando la linealidad con signo de la descomposición articular desde "
        "-83.87° (extensión) hasta +157.34° (flexión profunda) con retorno consistente a 0.0° y registro simultáneo de "
        "picos acelerométricos de hasta 4.31 g. En la prueba inalámbrica BLE 5.0 de integración (v3.1) se validaron "
        "13,657 tramas continuas de 14 campos hacia el cliente BLE y comunicación bidireccional de comandos ('c', 'f', 't', '0', 'g')."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_07_dinamico_signo_twist.png"),
        "3.4",
        "Ensayo dinámico continuo de 86.91 s (EXP-05, 17,387 muestras a 100.00 Hz): (A) trayectoria angular con signo "
        "(-83.87° a +157.34°) sin discontinuidades de cuadrante; (B) aceleración dinámica simultánea con picos de hasta 4.31 g.",
        width_in=6.75
    )

    add_h2(doc, "3.5", "Validación Dinámica de Campo en Gimnasio Universidad Modelo (Carrera 1.02 km y Salto)")
    add_body(
        doc,
        "Para demostrar la operación integral sin cables en un entorno deportivo real (fuera del banco de laboratorio), el "
        "8 de diciembre de 2026 se ejecutaron pruebas de campo en el gimnasio de duela de la Universidad Modelo (Campus "
        "Mérida) con los cuatro módulos operando íntegramente en batería LiPo y enlazados por BLE 5.0 a la aplicación "
        "nativa iOS KNTX en iPhone. Durante la jornada se registraron dos sesiones completas: (1) una corrida continua de "
        "1.02 km (duración 5:56 min, ritmo medio 5:51 /km, índice de técnica 57/100, trazo cinemático del tobillo capturado "
        "y video continuo de 63.2 s sin cortes) y (2) una prueba explosiva de básquetbol (3 saltos verticales con altura "
        "medida de 46 cm mediante tiempo de vuelo h = g·t²/8). Asimismo, en verificación simultánea desde LabView se "
        "documentaron los 4/4 sensores activos (Lumbar 100 Hz, Tibia 100 Hz, Fémur 99 Hz, Pie 100 Hz) a 34 paq/s BLE "
        "(tramas crudas cada 30 ms, máscara = 15) sin desconexiones (Figura 3.5 y Tabla 3.3)."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_12_prueba_campo_gimnasio.png"),
        "3.5",
        "Evidencia fotográfica real extraída del video continuo de 63.2 s en el gimnasio de la Universidad Modelo: "
        "corredor instrumentado en batería desplazándose libremente sobre la cancha con recepción BLE en iPhone y "
        "resumen cuantitativo de las sesiones reales registradas el 8 de diciembre de 2026 (1.02 km carrera y 46 cm salto).",
        width_in=6.80
    )

    campo_rows = [
        ("Enlace BLE 5.0 en iPhone (LabView)", "4/4 nodos (mask=15)", "Lumbar 100 Hz · Tibia 100 Hz · Fémur 99 Hz · Pie 100 Hz; 34 paq/s (Δt BLE = 30 ms); Calibrado OK."),
        ("Sesión de Carrera Real en Duela", "1.02 km · 5:56 min", "Ritmo 5:51 /km; Índice de Técnica 57/100; 7/20 pisadas suaves; trazo cinemático de tobillo generado."),
        ("Prueba Explosiva Básquetbol", "3 saltos · 0:32 min", "Altura vertical calculada de 46 cm (h = g·t²/8 por tiempo de vuelo), registrada en Inicio y Moments."),
        ("Video Continuo de Integración", "63.2 s sin cortes", "Corrida libre en cancha completa (Gimnasio Universidad Modelo) demostrando autonomía y robustez RF."),
    ]
    add_styled_table(
        doc, "3.3", "Resultados Cuantitativos de la Validación de Campo Real (Gimnasio Universidad Modelo)",
        ["Prueba de Campo Ejecutada", "Magnitud Registrada", "Evidencia Verificada en App iOS y Video Continuo"],
        campo_rows, [1.85, 1.35, 3.80], font_pt=8.0
    )

    add_h2(doc, "3.6", "Pruebas Presenciales de Laboratorio y Campo en Curso (PV-02, PV-04, PV-05, PV-08 a PV-11)")
    add_body(
        doc,
        "En cumplimiento estricto de los candados de integridad científica de la Guía PC5 (prohibición de fabricar cifras), "
        "la Tabla 3.4 documenta los protocolos instrumentales que requieren captura física en laboratorio de Mecatrónica "
        "o estudio en caminadora con corredores control, detallando qué parte ya fue verificada en banco/campo y qué "
        "medición física se anexará al completar las sesiones presenciales."
    )

    pend_rows = [
        ("PV-02 / PV-04\n(Osciloscopio)", "Tiempos de subida SPI < 50 ns, latencia aire GPIO10→GPIO4 < 2 ms, BER 0% en 1 h.",
         "Lectura SPI medida en firmware: 1.37 ms (BNO085) y 106 µs (BMI160); pistas < 5 cm; pulsos GPIO10 y GPIO4 activos.",
         "[PENDIENTE: capturar oscilogramas reales en laboratorio de Mecatrónica y adjuntar capturas]"),
        ("PV-05 / PV-10\n(Térmica, 3 h, IP54, Lavado)", "3×30 min sin caídas, autonomía > 3 h, T < 40 °C, IP54, 10–15 lavados, cortes 4.2 V / 2.5 V.",
         "Protección HW-373 (DW01A/FS8205A) integrada en los 4 módulos; perfil bajo consumo S3 80 MHz validado en cancha.",
         "[PENDIENTE: registrar cronómetro de descarga > 3 h, termómetro IR < 40 °C, prueba salpicaduras y 10 lavados]"),
        ("PV-07 / PV-08\n(Goniómetro + Kinovea)", "Estática RMSE ≤ 3° (goniómetro); trote 10–12 km/h con 8–10 corredores: Bland-Altman ≤ ±5°, foot-strike ≤ 8.3 ms, banda ±1 DE.",
         "Algoritmos Bland-Altman, Spline 101 pts y banda ±1 DE programados en kntx_biomechanics_analysis.py y Grabadora.swift listos.",
         "[PENDIENTE: ejecutar prueba goniométrica 3 ángulos y sesiones en caminadora con video 120 fps en Kinovea]"),
        ("PV-09 / PV-11\n(ICC + SUS)", "Repetibilidad 3 recolocaciones ICC > 0.85; colocación < 5 min; cuestionario SUS > 75.",
         "Bandas elásticas ajustables colocadas en cancha en ~2 min; prueba real de campo ejecutada con éxito.",
         "[PENDIENTE: aplicar 3 recolocaciones, cronometrar 5 ciclos y recopilar cuestionarios SUS + consentimientos firmados]"),
    ]
    add_styled_table(
        doc, "3.4", "Estado Transparente de Pruebas Instrumentales y de Campo del Plan de Validación PC2",
        ["Prueba PC2", "Criterio de Aceptación", "Avance Técnico Verificado Hoy", "Registro Presencial por Anexar"],
        pend_rows, [1.10, 1.75, 2.05, 2.10], font_pt=8.0
    )

    # ========================================================================
    # SECCIÓN 4.0 — MATRIZ DE CUMPLIMIENTO FINAL (PC2 VS. PC5)
    # ========================================================================
    add_h1(doc, "4.0", "Matriz de Cumplimiento Final (PC2 vs. PC5)")
    add_body(
        doc,
        "La Tabla 4.1 cruza de forma consolidada el 100% de los Requisitos Funcionales (RF-01 a RF-09), de Rendimiento "
        "(RP-01 a RP-10) y de Calidad/Normativos (RQ-01 a RQ-06) comprometidos en el PC2 frente a los resultados "
        "cuantitativos obtenidos en las pruebas ejecutadas y su evidencia verificable, siguiendo exactamente la plantilla "
        "de ocho bloques de la Guía de Evaluación KNTX."
    )

    matrix_rows = [
        ("RF-01 / RP-01 /\nRQ-03",
         "Muestreo simultáneo a 100 Hz efectivos por nodo, ≥ 95% de paquetes recibidos y sincronía (jitter) < 5 ms.",
         "4 nodos simultáneos (EXP-06): 99.94–100.00 Hz (399.95 Hz agregados), 100% paquetes (800/800 por nodo), Δt mediana = 10.00 ms, jitter P95 = 0.00 ms. En 60 s (EXP-02): P95 ≤ 1.0 ms, 0 overflows.",
         "Sec. 3.2, Fig. 3.1, Tabla 3.2, EXP-02 y EXP-06 (.CSV).",
         "CUMPLE"),
        ("RF-02 / RF-03 /\nRP-02",
         "Calibración < 7 min; exactitud estática RMSE ≤ 3° (goniómetro) y en trote (10–12 km/h) RMSE ≤ 5° (Kinovea).",
         "Calibración remota N-Pose ('c') < 2 s (< 7 min) con Calib_Status=3 en 4 nodos; rango continuo -83.87° a +157.34° sin Gimbal Lock y retorno 0.00° ± 0.01°. Goniómetro y Kinovea pendientes en laboratorio.",
         "Sec. 3.3–3.4, Fig. 3.2, Fig. 3.4, EXP-05 y EXP-07 (.CSV).",
         "PARCIAL\n(Falta Goniómetro / Kinovea)"),
        ("RF-04 / RP-03",
         "Inicialización estática de 10 s y deriva de yaw < 1 °/min (con mag) y < 3 °/min (sin mag).",
         "Inicialización estática automatizada (Calib_Status=3). Deriva 6-DOF sin mag: BNO085 = 0.021 °/min; BMI160 Lumbar = 0.680 °/min; Madgwick = 0.977 °/min (todos < 3.0 °/min) + cinemática sagital Seel 2014 inmune a yaw.",
         "Sec. 3.4, Fig. 3.3A, EXP-02 y EXP-06 (.CSV).",
         "CUMPLE"),
        ("RF-05 / RF-07",
         "Detección de contacto inicial ≤ 8.3 ms en > 90% de ≥ 100 ciclos y comparación contra banda normativa (8–10 sujetos).",
         "Detector 100 Hz operativo (resolución 10 ms; picos 3.59 g y 4.31 g capturados > 3.0 g; ventana unilateral 720/520 ms sin doble conteo) y Spline 101 pts listo. Estudio de 8–10 corredores pendiente en PV-08.",
         "Sec. 3.4, Fig. 3.3C, Fig. 3.4B, BLEManager.swift y EXP-03/05.",
         "PARCIAL\n(Falta estudio PV-08)"),
        ("RF-06 / RP-05 /\nRP-08 / RQ-02",
         "Latencia aire < 2 ms (P95 extremo a extremo < 25 ms), 3×30 min sin caídas, autonomía > 3 h y T < 40 °C.",
         "ESP-NOW + BLE 5.0 14 campos validado en iPhone real (34 paq/s, 4/4 sensores 100/100/99/100 Hz) y en campo (1.02 km en 5:56 min + 13,657 tramas continuas). Faltan oscilograma de latencia aire, descarga 3 h y termografía < 40 °C.",
         "Sec. 2.4, Sec. 3.5, Fig. 2.6, Fig. 3.5 y Tabla 3.3–3.4.",
         "PARCIAL\n(Validado en campo; falta PV-04/05)"),
        ("RP-04 / RQ-01",
         "Bus SPI a 3 MHz con lectura ≤ 1.5 ms, flancos < 50 ns, pistas < 10 cm, > 99% éxito y BER = 0% en 1 h.",
         "SPI 3 MHz verificado en los 4 módulos: lectura BNO085 = 1.37–1.40 ms (≤ 1.5 ms), BMI160 Lumbar = 106 µs (0.106 ms), pistas soldadas < 5 cm, modelo RC tr = 5.7 ns. Faltan oscilogramas de flancos y corrida continua 1 h.",
         "Sec. 2.1, Tabla 2.1, logs seriales S3/C3 y Tabla 3.4.",
         "PARCIAL\n(Falta oscilograma 1 h)"),
        ("RP-06 / RP-07",
         "Repetibilidad entre 3 recolocaciones ICC > 0.85 y concordancia de rodilla en Bland-Altman ≤ ±5°.",
         "Pipeline estadístico ICC (Koo & Li, 2016) y Bland-Altman implementado en kntx_biomechanics_analysis.py; pendiente recolección experimental con 8–10 corredores en caminadora.",
         "Sec. 3.6, Tabla 3.4 y suite software/analysis/.",
         "PENDIENTE\n(Ensayo PV-08 / PV-09)"),
        ("RF-08 / RF-09 /\nRP-09 / RP-10 /\nRQ-04..06",
         "CSV íntegro, colocación < 5 min, nodo < 50 g / < 40 cm³, IP54, 10–15 lavados, corte LiPo (4.2 V/2.5 V) y SUS > 75.",
         "CSV 12 cols RF-08 + Grabadora.swift 100% válidos (55,735 muestras); masa satélite ~42.3 g (< 50 g); HW-373 (DW01A) integrado; vol. envolvente placa perforada ~82.5 cm³ (desviación documentada). Pendiente PV-10/PV-11 físicos.",
         "Sec. 2.2, Fig. 2.2, Tabla 2.2, Tabla 3.1 y Sec. 5.1.",
         "PARCIAL\n(Cumple CSV/masa; falta PV-10/11)"),
    ]
    add_styled_table(
        doc, "4.1", "Matriz de Cumplimiento Final Consolidada (PC2 vs. PC5 — 8 Bloques Oficiales)",
        ["ID Req. (PC2)", "Requisito y Criterio de Aceptación", "Resultado Medido en PC5 (Con Unidades)", "Evidencia Directa", "Dictamen"],
        matrix_rows, [0.95, 1.55, 2.35, 1.25, 0.90], font_pt=7.8
    )

    # ========================================================================
    # SECCIÓN 5.0 — EXPEDIENTE DE AUDITORÍA Y CIERRE DEL PROYECTO
    # ========================================================================
    add_h1(doc, "5.0", "Expediente de Auditoría, Desviaciones y Cierre del Proyecto")

    add_h2(doc, "5.1", "Análisis de Desviaciones de Integración (10% — Bitácora Honesta de Taller)")
    add_body(
        doc,
        "Durante la transición del prototipo en banco (PC4) a los 4 módulos portátiles soldados con radio BLE 5.0 "
        "simultánea (PC5), surgieron siete desviaciones reales de integración física, eléctrica y de firmware. Conforme "
        "al criterio de honestidad científica de la rúbrica, la Tabla 5.1 documenta cada falla, su causa raíz verificada "
        "y la acción correctiva aplicada."
    )

    dev_rows = [
        ("D-01", "Pérdida total de paquetes ESP-NOW en S3 tras actualizar a ESP32 Core 4.0.0 (MAC impresa 00:00:00:00:00:00).",
         "En arduino-esp32 4.0.0, WiFi.mode(WIFI_STA) levanta la interfaz de red de forma asíncrona; invocar disconnect(), setChannel() y macAddress() antes de WiFi.STA.started() dejaba el radio sin canal fijado ni ventana RX.",
         "Se añadió espera explícita a WiFi.STA.started(), WiFi.setSleep(true) para el árbitro de coexistencia y esp_now_set_wake_window(65535). Verificado: MAC E0:72:A1:F4:EB:D8, Canal 1 y 100 Hz por nodo."),
        ("D-02", "Desaparición de anuncio BLE ('KNTX advertising: False') al reconectar en PC/Windows.",
         "Al añadir la característica bidireccional de comandos (KNTX_BLE_CMD_UUID), Windows WinRT consultaba su caché GATT obsoleta, fallaba con UNREACHABLE y dejaba una sesión GAP zombi abierta sin suscriptor.",
         "Se forzó winrt={'use_cached_services': False} en BleakClient, envío de notify() solo con onSubscribe activo, eliminación de adv.stop() redundante y watchdog en Core 0 que libera sesiones GAP sin suscriptor (> 15 s)."),
        ("D-03", "Desconexiones BLE cíclicas en batería tras ~6.8 min (13,657 tramas → 36 s → 16 s → apagado).",
         "El HW-373 (TP4056) entrega tensión directa de LiPo (3.6–4.2 V) al Pin 5V del DevKit S3 (regulador AMS1117-3.3 con dropout ~0.95 V). Con CPU a 240 MHz + BLE +9 dBm + Wi-Fi 15 dBm (~360 mA pico), la línea 3.3 V caía bajo 2.80 V (brownout).",
         "Se implementó el perfil Low-Dropout v3.1: CPU Dual-Core a 80 MHz (-42 mA continuos, SPI BMI160 en 106 µs), Wi-Fi Sync a 8.5 dBm y BLE a +3 dBm (~140 mA pico), reduciendo el dropout a la mitad."),
        ("D-04", "Contención entre núcleos S3 y congestión L2CAP al caminar alejándose del receptor.",
         "taskMatrixAndOutput (Núcleo 1, 100 Hz) invocaba notify() y getSubscribedCount() directamente sobre el stack Bluedroid alojado en Núcleo 0, acumulando buffers cuando bajaba el RSSI.",
         "Se creó taskBleTxAndWatchdog anclada al Núcleo 0 alimentada por un mailbox sin bloqueo xQueueOverwrite(1) a 25 Hz desde Núcleo 1: cero bloqueos entre núcleos y cero retraso acumulado."),
        ("D-05", "Deriva de yaw en Nodo 3 Pie (19.6 °/min en prueba inicial EXP-06) y oclusión corporal a 11 dBm (87 Hz en EXP-07).",
         "El sesgo giroscópico inicial al encender en movimiento y la atenuación del cuerpo humano entre empeine y lumbar degradaban la estabilidad del cuaternión y la tasa efectiva del Pie.",
         "Se integró calibración remota simultánea ('c') ya colocado en el cuerpo, proyección sagital Seel (2014) inmune a deriva yaw, beta Madgwick adaptativo anti-aceleración y potencia TX satelital a 15 dBm."),
        ("D-06", "Conteo doble de pasos en marcha (2 pasos registrados por cada paso real).",
         "La ventana refractaria inicial de 330 ms en sensor unilateral (pierna derecha) disparaba +1 en contacto de talón (0 ms) y otro +1 en el despegue de punta (~480 ms del mismo paso).",
         "Se ajustó la ventana refractaria unilateral a 720 ms en marcha y 520 ms en carrera con balanceo mínimo de 18°, alineando 1 incremento de steps = 1 zancada exacta para BLEManager.swift (cadencia = 120/dt)."),
        ("D-07", "Volumen exterior de carcasa satélite soldada (~82.5 cm³) superior a la meta PC2 (< 40 cm³) y saturación BNO085 a ±8 g.",
         "Las placas preperforadas soldadas con HW-373 + switch + LiPo requieren 56.8 × 54.8 × 26.5 mm por seguridad eléctrica; además, el acelerómetro del BNO085 en modo SH-2 satura en ±8 g durante impactos severos de carrera.",
         "Se cumplió la masa (< 50 g; ~42.3 g) y se ajustó el umbral de impacto fuerte en carrera a ≥ 7.8 g en BLEManager.swift (Crowell & Davis, 2011). La compactación < 40 cm³ y migración a ±16 g en Tibia pasan a PCB SMD (SAT)."),
    ]
    add_styled_table(
        doc, "5.1", "Expediente de Desviaciones de Integración PC4 → PC5 (Causa Raíz y Corrección Verificada)",
        ["ID", "Desviación Detectada en Pruebas", "Causa Raíz Física / Eléctrica / Lógica", "Acción Correctiva y Verificación"],
        dev_rows, [0.48, 1.72, 2.35, 2.45], font_pt=7.8
    )

    add_h2(doc, "5.2", "Bitácora de Cierre Presupuestal y Análisis de Desviación Financiera (5%)")
    add_body(
        doc,
        "El presupuesto preliminar del PC2 proyectó $6,209 MXN en componentes base ($7,451 MXN con 20% de contingencia) "
        "para una arquitectura homogénea de 12 nodos con sensores Bosch BNO085 ($380 MXN/u en cotización inicial). "
        "Durante la ejecución real de Fase II, dos factores explican una desviación financiera favorable del -68.6% "
        "($2,340 MXN ejecutados estimados para los 4 módulos integrados vs. $7,451 MXN presupuestados para 12 nodos): "
        "(1) el desabasto e incremento del BNO085 en el mercado local (~$1,000 MXN/u, +163%), resuelto sustituyendo "
        "3 sensores por Bosch BMI160 SPI 3 MHz (~$140 MXN/u); y (2) la consolidación aprobada del alcance Semestre 1 "
        "en 4 módulos completos (pierna derecha + lumbar). Incluso proyectando el escalado completo a 12 nodos con "
        "arquitectura híbrida ($5,680 MXN), KNTX representa menos del 2.4% del precio de Movella Xsens MVN Awinda "
        "(~$240,000 MXN), y el prototipo funcional PC5 equivale al 0.98% (Tabla 5.2 y Figura 5.1)."
    )

    bud_rows = [
        ("Sensores IMU (BNO085 / BMI160)", "12× BNO085", "$4,560", "1× BNO085 ($460) + 3× BMI160 ($420)", "$880*", "-80.7% (Híbrido + 4 nodos)"),
        ("Microcontroladores ESP32", "12× C3 + 1× S3", "$1,061", "3× ESP32-C3 ($300) + 1× ESP32-S3 ($260)", "$560*", "-47.2% (Alcance 4 nodos)"),
        ("Baterías LiPo + Carga/Protección", "12× LiPo 400 mAh", "$588", "4× LiPo 3.7 V + 4× HW-373 + switches", "$440*", "-25.2% (Incluye HW-373)"),
        ("Manufactura, PETG, PCBs y Bandas", "Contingencia 20%", "$1,242", "Filamento PETG, FR4, soldadura, Velcro", "$460*", "-63.0% (Impresión propia)"),
        ("TOTAL EJECUTADO (MXN)", "12 nodos (PC2)", "$7,451", "4 nodos As-Built completos (PC5)", "$2,340*", "-68.6% (Ahorro justificado)"),
    ]
    add_styled_table(
        doc, "5.2", "Cierre Presupuestal Comparativo (Estimado PC2 vs. Gasto Real Ejecutado PC5 en MXN)",
        ["Partida", "Base PC2", "Presup. PC2", "Ejecución Real PC5*", "Gasto PC5*", "Desviación y Justificación"],
        bud_rows, [1.45, 0.95, 0.78, 1.70, 0.75, 1.37], font_pt=7.9
    )
    add_body(
        doc,
        "*Nota administrativa: confirmar y ajustar en su caso los precios unitarios exactos con los tickets/facturas "
        "finales de compra de los integrantes antes del envío definitivo a plataforma.",
        space_after=4
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_08_presupuesto.png"),
        "5.1",
        "Cierre financiero del Proyecto KNTX: (A) comparativa por partida entre el presupuesto preliminar PC2 (12 nodos "
        "BNO085) y la ejecución híbrida PC5 (4 nodos completos); (B) posicionamiento económico en escala logarítmica "
        "frente al sistema comercial de referencia Movella Xsens MVN Awinda (~$240,000 MXN).",
        width_in=6.75
    )

    add_h2(doc, "5.3", "Cierre del Cronograma (Gantt Final) y Trazabilidad en Repositorio GitHub (5%)")
    add_body(
        doc,
        "La Figura 5.2 muestra el Diagrama de Gantt cerrado al 8 de diciembre de 2026, reflejando el 100% de avance en "
        "las ocho actividades de diseño, manufactura, integración electrónica/mecánica y software, y un 90% en el bloque "
        "final de documentación y validación presencial para la transición ordenada a Fase III (PC6). Paralelamente, la "
        "Tabla 5.3 detalla la estructura consolidada del repositorio público GitHub lista para etiquetarse como v3-AsBuilt."
    )
    add_figure(
        doc,
        os.path.join(FIG_DIR, "fig_pc5_09_gantt_final.png"),
        "5.2",
        "Diagrama de Gantt final de cierre de Fase II (octubre–diciembre 2026), detallando responsabilidades por integrante "
        "(Yael Yah y Jorge Contreras) y el hito de transición hacia PC6 (Memoria Técnica APA + Artículo IEEE).",
        width_in=6.75
    )

    repo_rows = [
        ("firmware/common/kntx_protocol.h", "Protocolo binario ESP-NOW (36 B datos / 10 B sync) y álgebra de cuaterniones."),
        ("firmware/gateway/gateway_s3_freertos/", "Gateway Dual-Core ESP32-S3 v3.1 (80 MHz, Seel 2014, BLE Core 0, pasos unilateral)."),
        ("firmware/satelite/nodo1_c3_bno085/", "Satélite Nodo 1 Tibia (ESP32-C3 + BNO085 SPI 3 MHz guiado por INT + 15 dBm)."),
        ("firmware/satelite/nodo_c3_bmi160/", "Firmware unificado Nodos 2 y 3 (ESP32-C3 + BMI160 SPI 3 MHz, Madgwick adaptativo)."),
        ("hardware/carcasas/pc5/", "Modelos paramétricos SolidWorks (.SLDPRT) y mallas cerradas (.STL) de Gateway y Satélite."),
        ("software/ios_app/ + software/capture/", "Código fuente SwiftUI de la app iOS KNTX (27 módulos), dashboard SSE y scripts de análisis."),
        ("docs/evidencias/ + docs/reportes/", "55,735 muestras reales (.CSV), fotos reales hardware/campo, 6 capturas iOS, 13 figuras PC5 y Reporte PC5 (.docx/.pdf)."),
    ]
    add_styled_table(
        doc, "5.3", "Estructura Consolidada del Repositorio Digital GitHub (Etiqueta v3-AsBuilt)",
        ["Ruta en Repositorio GitHub", "Contenido Técnico Trazable para Auditoría PC5 y Fase III (PC6)"],
        repo_rows, [2.55, 4.45], font_pt=8.2
    )

    # ========================================================================
    # SECCIÓN 6.0 — CONCLUSIONES Y TRANSICIÓN HACIA FASE III (PC6)
    # ========================================================================
    add_h1(doc, "6.0", "Conclusiones y Transición hacia Fase III (PC6)")
    add_body(
        doc,
        "El cierre de la Fase II acredita la consolidación de KNTX como un sistema wearable de captura biomecánica "
        "inercial funcional, inalámbrico y portátil de cuatro módulos sincronizados a 100 Hz efectivos, resuelto con un "
        "costo inferior al 1% de su contraparte comercial ($2,340 MXN frente a ~$240,000 MXN). La adopción de la "
        "arquitectura sensorial híbrida (BNO085 en Tibia + 3× Bosch BMI160 en SPI 3 MHz), la cinemática sagital sin "
        "deriva de yaw (Seel et al., 2014), la segregación estricta Dual-Core del ESP32-S3 a 80 MHz con mailbox BLE en "
        "Núcleo 0 y la aplicación nativa iOS KNTX resuelven de raíz todas las deudas técnicas arrastradas desde el PC4."
    )
    add_body(
        doc,
        "En estricto apego al enfoque FAT vs. SAT de la Guía General de Evidencias, las pruebas en banco, cuerpo y "
        "campo demuestran cuantitativamente la integridad del enlace ESP-NOW/BLE 5.0 (399.95 Hz agregados, jitter P95 = "
        "0.00 ms, 0 overflows), la baja deriva estática (< 1.0 °/min en 6-DOF sin magnetómetro), la inmunidad al Gimbal "
        "Lock (-83.87° a +157.34°), la detección de impactos > 3.0 g, la resiliencia Fail-Safe y la operación real "
        "autónoma en el gimnasio de la Universidad Modelo (carrera continua de 1.02 km en 5:56 min y salto vertical de "
        "46 cm recibidos en vivo en iPhone). Como paso inmediato previo a la Fase III (PC6-A Memoria Técnica APA y PC6-B "
        "Artículo Científico IEEE), el equipo completará las capturas de osciloscopio (PV-02/04), descarga térmica de "
        "3 h (PV-05), pruebas IP54/lavado (PV-10) y el estudio comparativo en caminadora con Kinovea (PV-08/09/11). "
        "Asimismo, la migración a PCB SMD (< 40 cm³), la lectura de porcentaje de batería por divisor resistivo de "
        "100 kΩ y la expansión bilateral a 12 nodos quedan formalmente delimitadas como trabajo de puesta en marcha (SAT)."
    )

    # ========================================================================
    # SECCIÓN 7.0 — REFERENCIAS (APA 7ª EDICIÓN)
    # ========================================================================
    add_h1(doc, "7.0", "Referencias Técnicas y Normativas (Formato APA 7ª Ed.)")
    refs = [
        "Asociación Médica Mundial [AMM]. (2013). Declaración de Helsinki: Principios éticos para las investigaciones médicas en seres humanos. AMM.",
        "Bland, J. M., & Altman, D. G. (1986). Statistical methods for assessing agreement between two methods of clinical measurement. The Lancet, 327(8476), 307–310.",
        "Bosch Sensortec. (2020). BMI160: Small, low power inertial measurement unit — Data sheet (BST-BMI160-DS000-09). Bosch Sensortec GmbH.",
        "Brooke, J. (1996). SUS: A 'quick and dirty' usability scale. En P. W. Jordan, B. Thomas, B. A. Weerdmeester, & I. L. McClelland (Eds.), Usability evaluation in industry (pp. 189–194). Taylor & Francis.",
        "Cereatti, A., Gurchiek, R., Mündermann, A., Fantozzi, S., Horak, F., Delp, S., & Aminian, K. (2024). ISB recommendations on the definition, estimation, and reporting of joint kinematics in human motion analysis applications using wearable inertial measurement technology. Journal of Biomechanics, 173, 112225.",
        "Ceriola, L., Molinaro, L., Taborri, J., Patanè, F., & Mileti, I. (2026). IMU- and vision-based measurement techniques for joint kinematics: A narrative review. Sensors, 26(16), 5063.",
        "CEVA / Hillcrest Labs. (2020). BNO080 / BNO085 / BNO086 9-axis System in Package (SiP) Data Sheet (1000-3927 v1.16). CEVA Inc.",
        "Crowell, H. P., & Davis, I. S. (2011). Gait retraining to reduce lower extremity loading in runners. Clinical Biomechanics, 26(1), 78–83.",
        "Espressif Systems. (2023). ESP32-C3 Series Datasheet, ESP32-S3-WROOM-1 Datasheet & ESP-NOW User Guide. Espressif Systems (Shanghai) Co., Ltd.",
        "Grood, E. S., & Suntay, W. J. (1983). A joint coordinate system for the clinical description of three-dimensional motions: Application to the knee. Journal of Biomechanical Engineering, 105(2), 136–144.",
        "Heiderscheit, B. C., Chumanov, E. S., Michalski, M. P., Wille, C. M., & Ryan, M. B. (2011). Effects of step rate manipulation on joint mechanics during running. Medicine & Science in Sports & Exercise, 43(2), 296–302.",
        "International Electrotechnical Commission [IEC]. (2013). IEC 60529: Degrees of protection provided by enclosures (IP Code). IEC.",
        "International Electrotechnical Commission [IEC]. (2017). IEC 62133-2: Secondary cells and batteries containing alkaline or other non-acid electrolytes — Safety requirements for portable sealed secondary lithium cells. IEC.",
        "International Organization for Standardization [ISO]. (2021). ISO 6330: Textiles — Domestic washing and drying procedures for textile testing. ISO.",
        "Koo, T. K., & Li, M. Y. (2016). A guideline of selecting and reporting intraclass correlation coefficients for reliability research. Journal of Chiropractic Medicine, 15(2), 155–163.",
        "Madgwick, S. O. H., Harrison, A. J. L., & Vaidyanathan, R. (2011). Estimation of IMU and MARG orientation using a gradient descent algorithm. IEEE International Conference on Rehabilitation Robotics (ICORR), 1–7.",
        "Milner, C. E., Ferber, R., Pollard, C. D., Hamill, J., & Davis, I. S. (2006). Biomechanical factors associated with tibial stress fracture in female runners. Medicine & Science in Sports & Exercise, 38(2), 323–328.",
        "Nielsen, R. Ø., Parner, E. T., Nohr, E. A., Sørensen, H., Lind, M., & Rasmussen, S. (2014). Excessive progression in weekly running distance and risk of running-related injuries: An association which varies according to type of injury. Journal of Orthopaedic & Sports Physical Therapy, 44(10), 739–747.",
        "Peters, A., Galna, B., Sangeux, M., Morris, M., & Baker, R. (2010). Quantification of soft tissue artifact in lower limb human motion analysis: A systematic review. Gait & Posture, 31(1), 1–8.",
        "Seel, T., Raisch, J., & Schauer, T. (2014). IMU-based joint angle measurement for gait analysis. Sensors, 14(4), 6891–6909.",
        "Wu, G., Siegler, S., Allard, P., Kirtley, C., Leardini, A., Rosenbaum, D., Whittle, M., D'Lima, D. D., Cristofolini, L., Witte, H., Schmid, O., & Stokes, I. (2002). ISB recommendation on definitions of joint coordinate system of various joints for the reporting of human joint motion — Part I: Ankle, hip, and spine. Journal of Biomechanics, 35(4), 543–548.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.line_spacing = 1.06
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2.0)
        r = p.add_run(ref)
        r.font.name = "Segoe UI"; r.font.size = Pt(8.3); r.font.color.rgb = RGB_TINTA

    os.makedirs(os.path.dirname(OUT_DOCX), exist_ok=True)
    doc.save(OUT_DOCX)
    print("OK DOCX generado:", OUT_DOCX)


if __name__ == "__main__":
    build_report()
