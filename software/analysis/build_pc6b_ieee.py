# -*- coding: utf-8 -*-
"""
Constructor del Artículo Técnico-Científico IEEE (PC6-B · Plantilla IEEE A4 a 2 Columnas)
Límite estricto: MÁXIMO 6 PÁGINAS A4 (sin alterar tipografía estándar IEEE Times New Roman 10 pt).
Proyecto KNTX — Universidad Modelo, Escuela de Ingeniería, Ingeniería Mecatrónica.
"""

import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

REPO     = r"c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU"
PC5_FIG  = os.path.join(REPO, "docs", "evidencias", "pc5_figuras")
PC6_FIG  = os.path.join(REPO, "docs", "evidencias", "pc6_figuras")
OUT_DOCX = os.path.join(REPO, "docs", "reportes", "PC6B_Articulo_Cientifico_IEEE_KNTX.docx")

RGB_BLACK    = RGBColor(0x00, 0x00, 0x00)
RGB_PET_OSC  = RGBColor(0x0A, 0x37, 0x42)
RGB_GRAY     = RGBColor(0x44, 0x44, 0x44)
HEX_PET_OSC  = "0A3742"
HEX_LIGHT    = "F2F5F5"
HEX_RULE     = "333333"


def set_section_columns(section, num_cols=2, space_in=0.25):
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:cols")):
        sectPr.remove(old)
    cols = OxmlElement("w:cols")
    cols.set(qn("w:num"), str(num_cols))
    cols.set(qn("w:space"), str(int(round(space_in * 1440))))
    cols.set(qn("w:equalWidth"), "1")
    sectPr.append(cols)


def set_table_widths(table, widths_in):
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    total_twips = int(round(sum(widths_in) * 1440))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_twips}" w:type="dxa"/>'))
    tblGrid = table._tbl.tblGrid
    if tblGrid is not None:
        for ch in list(tblGrid):
            tblGrid.remove(ch)
        for w in widths_in:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(int(round(w * 1440))))
            tblGrid.append(gc)
    for row in table.rows:
        for cell, w in zip(row.cells, widths_in):
            tcPr = cell._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(int(round(w * 1440))))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)


def set_cell_margins(cell, top=36, bottom=36, left=55, right=55):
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


def set_cell_shading(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_ieee_table_borders(table):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="double" w:sz="4" w:space="0" w:color="{HEX_RULE}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{HEX_RULE}"/>'
        f'<w:insideH w:val="single" w:sz="2" w:space="0" w:color="CCCCCC"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))


def set_no_borders(table):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/><w:bottom w:val="none"/><w:left w:val="none"/>'
        f'<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))


def add_ieee_h1(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text.upper())
    r.font.name = "Times New Roman"; r.font.size = Pt(10.0); r.font.bold = True; r.font.color.rgb = RGB_BLACK
    return p


def add_ieee_h2(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"; r.font.size = Pt(10.0); r.font.italic = True; r.font.color.rgb = RGB_BLACK
    return p


def add_ieee_body(doc, text, indent=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        p.paragraph_format.first_line_indent = Inches(0.15)
    p.paragraph_format.line_spacing = 1.04
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3.0)
    r = p.add_run(text)
    r.font.name = "Times New Roman"; r.font.size = Pt(10.0); r.font.color.rgb = RGB_BLACK
    return p


def add_ieee_eq(doc, eq_str, num):
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_no_borders(tbl)
    set_table_widths(tbl, [2.95, 0.40])
    row = tbl.rows[0]
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    c0, c1 = row.cells
    set_cell_margins(c0, top=28, bottom=28, left=10, right=10)
    set_cell_margins(c1, top=28, bottom=28, left=5, right=5)
    p0 = c0.paragraphs[0]; p0.alignment = WD_ALIGN_PARAGRAPH.CENTER; p0.paragraph_format.space_after = Pt(0)
    r0 = p0.add_run(eq_str)
    r0.font.name = "Cambria Math"; r0.font.size = Pt(8.6); r0.font.color.rgb = RGB_BLACK
    p1 = c1.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT; p1.paragraph_format.space_after = Pt(0)
    r1 = p1.add_run(f"({num})")
    r1.font.name = "Times New Roman"; r1.font.size = Pt(9.5); r1.font.color.rgb = RGB_BLACK


def add_ieee_fig(doc, img_path, fig_num, caption_text, width_in=3.34):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_path, width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.line_spacing = 1.02
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(5)
    r1 = p_cap.add_run(f"Fig. {fig_num}. ")
    r1.font.name = "Times New Roman"; r1.font.size = Pt(8.0); r1.font.bold = True; r1.font.color.rgb = RGB_BLACK
    r2 = p_cap.add_run(caption_text)
    r2.font.name = "Times New Roman"; r2.font.size = Pt(8.0); r2.font.color.rgb = RGB_BLACK


def add_ieee_table(doc, roman_num, title_upper, headers, rows, col_widths):
    p_t1 = doc.add_paragraph()
    p_t1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t1.paragraph_format.space_before = Pt(6)
    p_t1.paragraph_format.space_after = Pt(1)
    p_t1.paragraph_format.keep_with_next = True
    rt1 = p_t1.add_run(f"TABLA {roman_num}")
    rt1.font.name = "Times New Roman"; rt1.font.size = Pt(8.5); rt1.font.bold = True; rt1.font.color.rgb = RGB_BLACK

    p_t2 = doc.add_paragraph()
    p_t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t2.paragraph_format.space_before = Pt(0)
    p_t2.paragraph_format.space_after = Pt(3)
    p_t2.paragraph_format.keep_with_next = True
    rt2 = p_t2.add_run(title_upper.upper())
    rt2.font.name = "Times New Roman"; rt2.font.size = Pt(8.0); rt2.font.color.rgb = RGB_BLACK

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_ieee_table_borders(tbl)
    set_table_widths(tbl, col_widths)

    hr = tbl.rows[0]
    hr._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    hr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    for j, htxt in enumerate(headers):
        c = hr.cells[j]
        set_cell_shading(c, HEX_LIGHT)
        set_cell_margins(c, top=38, bottom=38, left=38, right=38)
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(htxt)
        r.font.name = "Times New Roman"; r.font.size = Pt(7.8); r.font.bold = True; r.font.color.rgb = RGB_BLACK

    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for j, val in enumerate(rdata):
            c = row.cells[j]
            set_cell_margins(c, top=30, bottom=30, left=38, right=38)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.02
            r = p.add_run(str(val))
            r.font.name = "Times New Roman"; r.font.size = Pt(7.6); r.font.color.rgb = RGB_BLACK
            if j == 0:
                r.font.bold = True

    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(3)


def build_pc6b():
    doc = Document()

    # Configurar A4 (8.27 x 11.69 in) con márgenes IEEE estándar
    sec0 = doc.sections[0]
    sec0.page_width = Inches(8.27)
    sec0.page_height = Inches(11.69)
    sec0.top_margin = Inches(0.68)
    sec0.bottom_margin = Inches(0.75)
    sec0.left_margin = Inches(0.625)
    sec0.right_margin = Inches(0.625)
    sec0.different_first_page_header_footer = False

    # Encabezado sutil IEEE
    hp = sec0.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rh = hp.add_run("PROYECTOS VII (25781) · UNIVERSIDAD MODELO · ARTÍCULO TÉCNICO-CIENTÍFICO PC6-B (IEEE)")
    rh.font.name = "Times New Roman"; rh.font.size = Pt(7.5); rh.font.italic = True; rh.font.color.rgb = RGB_GRAY

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.0)
    normal.font.color.rgb = RGB_BLACK

    # ========================================================================
    # CABECERA A 1 COLUMNA: TÍTULO, AUTORES Y AFILIACIÓN (IEEE)
    # ========================================================================
    p_tit = doc.add_paragraph()
    p_tit.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tit.paragraph_format.space_before = Pt(0)
    p_tit.paragraph_format.space_after = Pt(8)
    rt = p_tit.add_run(
        "KNTX: Sistema Wearable Inercial Híbrido a 100 Hz con Cinemática Sagital Inmune a "
        "Deriva de Yaw y Telemetría BLE 5.0 para Biomecánica del Corredor"
    )
    rt.font.name = "Times New Roman"; rt.font.size = Pt(20.0); rt.font.bold = True; rt.font.color.rgb = RGB_BLACK

    # Tabla limpia de 2 autores (estándar IEEE Conference)
    atbl = doc.add_table(rows=1, cols=2)
    atbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_no_borders(atbl)
    set_table_widths(atbl, [3.51, 3.51])
    authors = [
        ("Yael Alejandro Yah Hernández",
         "Escuela de Ingeniería, Ingeniería Mecatrónica\nUniversidad Modelo, Campus Mérida\nMérida, Yucatán, México\n15234422@modelo.edu.mx"),
        ("Jorge Carlos Contreras Rodríguez",
         "Escuela de Ingeniería, Ingeniería Mecatrónica\nUniversidad Modelo, Campus Mérida\nMérida, Yucatán, México\n15233640@modelo.edu.mx"),
    ]
    for j, (name, aff) in enumerate(authors):
        c = atbl.cell(0, j)
        set_cell_margins(c, top=20, bottom=60, left=40, right=40)
        p1 = c.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.CENTER; p1.paragraph_format.space_after = Pt(1)
        rn = p1.add_run(name)
        rn.font.name = "Times New Roman"; rn.font.size = Pt(10.5); rn.font.bold = True; rn.font.color.rgb = RGB_BLACK
        p2 = c.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER; p2.paragraph_format.space_after = Pt(0); p2.paragraph_format.line_spacing = 1.03
        ra = p2.add_run(aff)
        ra.font.name = "Times New Roman"; ra.font.size = Pt(8.8); ra.font.italic = True; ra.font.color.rgb = RGB_BLACK

    # Línea de asesor académico
    p_adv = doc.add_paragraph()
    p_adv.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_adv.paragraph_format.space_before = Pt(0); p_adv.paragraph_format.space_after = Pt(8)
    radv = p_adv.add_run("Asesor académico: Dr. Rodrigo Daniel Solís Ortega (rodrigo.solis@modelo.edu.mx)")
    radv.font.name = "Times New Roman"; radv.font.size = Pt(8.5); radv.font.italic = True; radv.font.color.rgb = RGB_GRAY

    # ========================================================================
    # SECCIÓN CONTINUA A 2 COLUMNAS (ESTÁNDAR IEEE A4)
    # ========================================================================
    sec2 = doc.add_section(WD_SECTION.CONTINUOUS)
    sec2.page_width = Inches(8.27)
    sec2.page_height = Inches(11.69)
    sec2.top_margin = Inches(0.68)
    sec2.bottom_margin = Inches(0.75)
    sec2.left_margin = Inches(0.625)
    sec2.right_margin = Inches(0.625)
    set_section_columns(sec2, num_cols=2, space_in=0.25)

    # ABSTRACT E INDEX TERMS (9 pt bold/italic)
    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.line_spacing = 1.03
    p_abs.paragraph_format.space_after = Pt(4)
    ra1 = p_abs.add_run("Resumen—")
    ra1.font.name = "Times New Roman"; ra1.font.size = Pt(9.0); ra1.font.bold = True; ra1.font.italic = True
    ra2 = p_abs.add_run(
        "El monitoreo objetivo de la cinemática de extremidad inferior durante la carrera es esencial para mitigar "
        "lesiones por sobreuso; no obstante, los laboratorios ópticos y trajes inerciales comerciales superan los "
        "$240,000 MXN y dificultan la evaluación fuera del laboratorio. Este artículo presenta el diseño, integración "
        "As-Built y validación experimental de KNTX, un sistema wearable inercial de cuatro nodos autónomos en batería "
        "basado en una arquitectura sensorial híbrida sobre bus SPI a 3 MHz (un Bosch BNO085 en tibia y tres Bosch "
        "BMI160 en lumbar, fémur y pie) interconectados por ESP-NOW hacia un Gateway Dual-Core ESP32-S3 (80 MHz) y "
        "una aplicación nativa iOS vía Bluetooth Low Energy 5.0. Mediante proyección sagital sobre el vector gravedad "
        "sin magnetómetro, el sistema elimina la deriva de yaw en entornos ferromagnéticos. Sobre 55,735 muestras "
        "crudas verificables se acreditaron 399.95 Hz agregados (99.94–100.00 Hz por nodo), jitter P95 de 0.00 ms, "
        "deriva estática < 1.0 °/min, rango angular continuo de -83.87° a +157.34° sin Gimbal Lock y operación real "
        "en campo (1.02 km de carrera y 46 cm de salto vertical) con un costo de $2,340 MXN (< 1% del estándar comercial)."
    )
    ra2.font.name = "Times New Roman"; ra2.font.size = Pt(9.0); ra2.font.bold = True

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.line_spacing = 1.03
    p_kw.paragraph_format.space_after = Pt(6)
    rk1 = p_kw.add_run("Palabras clave—")
    rk1.font.name = "Times New Roman"; rk1.font.size = Pt(9.0); rk1.font.bold = True; rk1.font.italic = True
    rk2 = p_kw.add_run("Biomecánica del corredor, cinemática sagital, ESP-NOW, filtro de Madgwick, sensores IMU wearables.")
    rk2.font.name = "Times New Roman"; rk2.font.size = Pt(9.0); rk2.font.bold = True; rk2.font.italic = True

    # ========================================================================
    # I. INTRODUCCIÓN (SÍNTESIS FLUIDA ORIGINAL — CERO COPY-PASTE)
    # ========================================================================
    add_ieee_h1(doc, "I. Introducción")
    add_ieee_body(
        doc,
        "La carrera de fondo somete a las estructuras osteomusculares del miembro inferior a miles de ciclos de carga "
        "repetitiva por entrenamiento [1]. Cuando coexisten impactos tibiales elevados, flexión inadecuada de rodilla "
        "al contacto inicial o incrementos abruptos de volumen semanal, se dispara la incidencia de lesiones por "
        "sobreuso —las cuales concentran hasta el 55% de las lesiones deportivas en corredores— [2]–[4]. Cuantificar "
        "estas variables cinemáticas en condiciones reales de entrenamiento constituye un desafío abierto en la "
        "ingeniería biomecatrónica.",
        indent=False
    )
    add_ieee_body(
        doc,
        "Aunque la captura óptica optoelectrónica representa el patrón de referencia clínico, su infraestructura fija "
        "y costo superior al millón de pesos impiden su uso en pistas o gimnasios [5]. Alternativamente, los trajes "
        "inerciales comerciales como Movella Xsens MVN Awinda (~$240,000 MXN) o Noraxon Ultium Motion ofrecen alta "
        "fidelidad a un precio inaccesible para atletas y universidades locales, mientras que los prototipos académicos "
        "de bajo costo basados en buses I2C y sensores MPU6050 sufren baja tasa efectiva, cableado corporal intrusivo "
        "y deriva magnética cerca de estructuras metálicas [6]."
    )
    add_ieee_body(
        doc,
        "Para cerrar esta brecha, el presente trabajo propone y valida KNTX: una plataforma wearable inalámbrica de "
        "cuatro módulos autónomos encapsulados en PETG con bus SPI local a 3 MHz, red ESP-NOW, procesamiento Dual-Core "
        "FreeRTOS con proyección sagital libre de magnetómetro y visualización en tiempo real en iPhone por BLE 5.0. "
        "El artículo detalla el diseño del sistema en la Sección II, presenta la evidencia experimental de banco, "
        "cuerpo y campo en la Sección III, y expone las conclusiones y proyección futura en la Sección IV."
    )

    # ========================================================================
    # II. DISEÑO DEL SISTEMA (SYSTEM DESIGN)
    # ========================================================================
    add_ieee_h1(doc, "II. Diseño del Sistema")

    add_ieee_h2(doc, "A. Arquitectura Híbrida de Hardware y Energía")
    add_ieee_body(
        doc,
        "Frente al incremento de precio y desabasto del sensor Bosch BNO085 en el mercado local, se diseñó una "
        "arquitectura sensorial híbrida en topología estrella (véase Fig. 1) que conserva un Bosch BNO085 [7] en el "
        "Nodo 1 (Tibia derecha, punto crítico de aceleración de impacto) y despliega tres unidades industriales Bosch "
        "BMI160 [8] en el Nodo 0 (Lumbar L4–L5), Nodo 2 (Fémur derecho) y Nodo 3 (Pie derecho). Los tres satélites "
        "emplean microcontroladores ESP32-C3 SuperMini [9] comunicados con su IMU por SPI de 4 hilos a 3 MHz (pistas "
        "soldadas < 5 cm, tiempo de subida RC modelado de 5.7 ns), logrando tiempos de adquisición de 1.37 ms en el "
        "BNO085 (guiado por interrupción INT) y 106 µs en el BMI160 del Gateway ESP32-S3."
    )
    add_ieee_fig(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_01_arquitectura_asbuilt.png"),
        1,
        "Arquitectura integral As-Built del sistema KNTX: tres satélites ESP32-C3 en SPI 3 MHz (ESP-NOW 15 dBm), "
        "Gateway Dual-Core ESP32-S3 a 80 MHz y enlace BLE 5.0 hacia la aplicación nativa iOS."
    )
    add_ieee_body(
        doc,
        "Cada módulo integra una batería LiPo de 3.7 V y 400 mAh (1.48 Wh), un módulo cargador-protector HW-373 "
        "(TP4056 + DW01A + FS8205A con cortes de seguridad a 4.25 V / 2.50 V en el riel negativo conforme a IEC "
        "62133-2 [10]) y un interruptor físico KCD1 de corte total. Las envolventes se modelaron paramétricamente en "
        "SolidWorks y se imprimieron en PETG negro mate (pared de 2.0 mm, cierre vertical con 4 tornillos M2, puerto "
        "USB-C al ras y bandas elásticas de 25 mm), resultando en dimensiones de 74.8 × 56.3 × 29.0 mm para el "
        "Gateway y 56.8 × 54.8 × 26.5 mm (~42.3 g ensamblado) para cada satélite (véase Fig. 2)."
    )
    add_ieee_fig(
        doc,
        os.path.join(PC6_FIG, "fig_pc6_01_carcasas_petg_reales_estudio.png"),
        2,
        "Prototipo físico As-Built KNTX: envolventes definitivas en PETG negro mate (izquierda) y placas soldadas "
        "internas con ESP32, IMUs Bosch, HW-373 y batería LiPo de 400 mAh (derecha)."
    )

    add_ieee_h2(doc, "B. Modelo Cinemático 6-DOF Inmune a Deriva de Yaw")
    add_ieee_body(
        doc,
        "Para operar con inmunidad total ante perturbaciones ferromagnéticas de caminadoras y canchas metálicas, los "
        "cuatro nodos prescinden del magnetómetro. Mientras el Nodo 1 ejecuta fusión 6-DOF interna (Game Rotation "
        "Vector), los Nodos 0, 2 y 3 actualizan su cuaternión unitario mediante el filtro de Madgwick [11] con "
        "ganancia adaptativa anti-aceleración:"
    )
    add_ieee_eq(doc, "q̇_t = ½ (q_t-1 ⊗ ω_t) − β · ∇f(q_t-1, a_t) / ‖∇f‖", 1)
    add_ieee_body(
        doc,
        "donde β se atenúa de 0.05 a 0.002 cuando |‖a_t‖ − 1 g| > 0.15 g para impedir que los impactos de zancada "
        "distorsionen la vertical estimada. A fin de eliminar la deriva residual de yaw sobre ángulos articulares, se "
        "adoptó la proyección sagital sobre el vector gravedad local y el eje de bisagra anatómico u_h [12], [13]. "
        "Tras recibir el comando remoto de calibración en postura neutral ('c'), cada módulo fija su base ortonormal "
        "(e_up, e_fwd) y proyecta la gravedad rotada g_t:"
    )
    add_ieee_eq(doc, "e_up = g_0 / ‖g_0‖ ,   e_fwd = (u_h × e_up) / ‖u_h × e_up‖", 2)
    add_ieee_eq(doc, "θ_seg(t) = atan2(g_t · e_fwd , g_t · e_up) · (180 / π)", 3)
    add_ieee_body(
        doc,
        "Los ángulos de rodilla y tobillo se obtienen por diferencia directa θ_rod = θ_fémur − θ_tibia y "
        "θ_tob = θ_pie − θ_tibia. Adicionalmente, en el modo de salto vertical se calcula la altura de salto a partir "
        "del tiempo de vuelo t_v:"
    )
    add_ieee_eq(doc, "h_salto = (g · t_v²) / 8 ,   g = 9.80665 m/s²", 4)

    add_ieee_h2(doc, "C. Firmware Dual-Core FreeRTOS y Aplicación Nativa iOS")
    add_ieee_body(
        doc,
        "Las pruebas en batería evidenciaron caídas de tensión en el regulador AMS1117-3.3 del Gateway S3 cuando "
        "operaba a 240 MHz con picos de ~360 mA, así como contención cuando el Núcleo 1 invocaba notificaciones BLE "
        "directamente sobre Bluedroid. En el firmware final v3.1 se aplicó un perfil Low-Dropout (CPU Dual-Core a "
        "80 MHz, BLE +3 dBm y Wi-Fi Sync 8.5 dBm, ~140 mA pico) y segregación estricta: el Núcleo 0 gestiona la cola "
        "ESP-NOW g_rxQueue (1,000 espacios), la sincronización SNTP cada 1,000 ms y la tarea taskBleTxAndWatchdog "
        "(tramas CSV BLE de 14 campos a 25–34 Hz alimentadas por buzón sin bloqueo xQueueOverwrite(1) y limpieza de "
        "sesiones GAP zombi > 15 s); el Núcleo 1 ejecuta la lectura BMI160, el aislamiento Fail-Safe a 500 ms, la "
        "cinemática (2)–(3) y un detector de pasos unilateral con ventana refractaria de 720 ms en marcha y 520 ms en "
        "carrera (balanceo ≥ 18°) para erradicar el doble conteo talón-punta."
    )
    add_ieee_body(
        doc,
        "En el extremo móvil se desarrolló la aplicación nativa iOS KNTX en SwiftUI (28 módulos Swift 6), la cual "
        "decodifica la trama BLE 5.0 (UUIDs ...def0/def1/def2), anima la pierna sagital en tiempo real, estima "
        "cadencia (SPM = 120/Δt), alerta sobre pisadas fuertes (≥ 3.0 g marcha; ≥ 7.8 g carrera ante la saturación "
        "física de ±8 g del BNO085 [3], [4]), evalúa progresión semanal > 30% [14], exporta expedientes PDF para "
        "fisioterapeutas y graba registros crudos en formato .CSV en segundo plano."
    )

    # ========================================================================
    # III. RESULTADOS Y VALIDACIÓN
    # ========================================================================
    add_ieee_h1(doc, "III. Resultados y Validación")
    add_ieee_body(
        doc,
        "La validación experimental consolidó 55,735 muestras crudas en siete corridas .CSV auditables en el "
        "repositorio público (etiqueta v3-AsBuilt), complementadas con pruebas reales en cancha y demostración en "
        "Expotrónica 2026.",
        indent=False
    )

    add_ieee_h2(doc, "A. Integridad de Red a 100 Hz y Sincronía Multi-Nodo")
    add_ieee_body(
        doc,
        "En el ensayo simultáneo de los cuatro módulos en banco (EXP-06, 8.001 s) se capturaron exactamente 800/800 "
        "paquetes por segmento (3,200 muestras, 399.95 Hz agregados) sin desbordamientos de cola, con periodo mediano "
        "de 10.00 ms y jitter percentil 95 de 0.00 ms (véase Fig. 3 y Tabla I), superando ampliamente el objetivo de "
        "jitter < 5 ms y recepción ≥ 95%."
    )
    add_ieee_fig(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_04_validacion_4nodos_banco.png"),
        3,
        "Validación simultánea de 4 nodos en banco (EXP-06: 3,200 muestras): (A) frecuencia 99.94–100.00 Hz, "
        "(B) gravedad estática |a| ≈ 1.00 g, (C) histograma Δt (mediana 10.00 ms, P95 = 0.00 ms) y (D) rodilla (-0.004° ± 0.007°)."
    )

    t1_rows = [
        ("N0 Lumbar (S3/BMI160)", "100.00", "0.00", "0.98 ± 0.004", "0.106"),
        ("N1 Tibia (C3/BNO085)",  "99.99",  "0.00", "1.03 ± 0.003", "1.370"),
        ("N2 Fémur (C3/BMI160)",  "99.94",  "0.00", "1.00 ± 0.002", "0.110"),
        ("N3 Pie (C3/BMI160)",    "99.94",  "0.00", "1.00 ± 0.003", "0.110"),
    ]
    add_ieee_table(
        doc, "I", "Métricas de Adquisición Simultánea por Nodo (EXP-06, 800/800 Paquetes)",
        ["Segmento (MCU/IMU)", "Frec. (Hz)", "Jitter P95 (ms)", "|a| (g)", "SPI (ms)"],
        t1_rows, [1.26, 0.54, 0.56, 0.58, 0.41]
    )

    add_ieee_h2(doc, "B. Deriva 6-DOF, Inmunidad a Gimbal Lock y Fail-Safe")
    add_ieee_body(
        doc,
        "En reposo continuo de 60 s sin magnetómetro (EXP-02, 12,016 muestras), la deriva de yaw acumulada resultó "
        "de 0.021 °/min en el BNO085, 0.680 °/min en el BMI160 Lumbar y 0.977 °/min en Madgwick 6-DOF (todas < 3.0 °/min; "
        "véase Fig. 4A). En EXP-03 (4,852 muestras) se verificó un barrido continuo hasta 136.36° libre de Gimbal "
        "Lock, el aislamiento Fail-Safe durante 12.8 s de desconexión física del Nodo 2 con reconexión automática "
        "(Fig. 4B) y la captura de impacto tibial de 3.59 g (Fig. 4C). Asimismo, en el ensayo multi-patrón de 86.9 s "
        "(EXP-05, 17,387 muestras a 100.00 Hz) se registró linealidad con signo entre -83.87° y +157.34° con picos "
        "acelerométricos de 4.31 g, y sobre el cuerpo tras calibración remota (< 2 s, EXP-07, 3,865 muestras) se "
        "mantuvieron ángulos estables en rodilla (13.05° ± 0.40°) y tobillo (6.68° ± 0.49°) sin deriva."
    )
    add_ieee_fig(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_06_deriva_y_failsafe.png"),
        4,
        "Validación de confiabilidad: (A) deriva estática de yaw en 60 s (< 1.0 °/min), (B) barrido angular a 136.36° "
        "sin Gimbal Lock y aislamiento Fail-Safe del Nodo 2 (17.2–30.0 s), y (C) detección de impacto tibial de 3.59 g."
    )

    add_ieee_h2(doc, "C. Validación de Campo en Duela y Benchmarking Económico")
    add_ieee_body(
        doc,
        "El sistema se evaluó sin cables en el gimnasio de la Universidad Modelo con los cuatro módulos en batería "
        "enlazados por BLE 5.0 al iPhone (véase Fig. 5). En la vista de Laboratorio se confirmaron los 4/4 nodos "
        "activos (100/100/99/100 Hz a 34 paq/s BLE cada 30 ms). Se completó una carrera continua de 1.02 km en "
        "5:56 min (ritmo 5:51 /km, índice de técnica 57/100, respaldada con video continuo de 63.2 s) y una prueba "
        "de básquetbol con altura vertical medida de 46 cm en tres saltos (4). El funcionamiento continuo de "
        "encendido, calibración y enlace 4/4 se documentó en un video sin cortes de 49 s y se demostró ante jurado "
        "en Expotrónica 2026."
    )
    add_ieee_fig(
        doc,
        os.path.join(PC5_FIG, "fig_pc5_12_prueba_campo_gimnasio.png"),
        5,
        "Validación dinámica de campo en el gimnasio de la Universidad Modelo: fotogramas del video continuo (63.2 s) "
        "y métricas reales de la sesión de carrera (1.02 km) y salto vertical (46 cm) recibidas en iPhone por BLE 5.0."
    )
    add_ieee_body(
        doc,
        "La Tabla II y la Fig. 6 contrastan el desempeño económico y técnico de KNTX frente a soluciones comerciales y "
        "académicas. Con $2,340 MXN ejecutados (-68.6% respecto al presupuesto inicial de $7,451 MXN para 12 BNO085), "
        "el prototipo cuesta el 0.98% de Movella Xsens MVN Awinda (y 2.37% proyectado a 12 nodos híbridos)."
    )
    add_ieee_fig(
        doc,
        os.path.join(PC6_FIG, "fig_pc6_03_benchmarking_radar_costo.png"),
        6,
        "Benchmarking técnico-económico: (A) costo en escala logarítmica (MXN) frente a Xsens, Noraxon y Vicon; "
        "(B) perfil multidimensional (accesibilidad, portabilidad, inmunidad magnética, datos abiertos y frecuencia)."
    )

    t2_rows = [
        ("Vicon OMC (Lab)", "~$1,500,000", "100–1000", "No (Fijo)", "Propietario"),
        ("Noraxon Ultium",  "~$320,000",   "200–400",  "Parcial",   "Propietario"),
        ("Movella Xsens",   "~$240,000",   "60–800",   "Sí",        "Licencia"),
        ("Prototipo I2C",   "~$2,000",     "30–50",    "Limitada",  "Abierto"),
        ("KNTX (4 nodos)",  "$2,340",      "100/nodo", "Sí (PETG)", "CSV + iOS"),
    ]
    add_ieee_table(
        doc, "II", "Comparativa Técnico-Económica de KNTX frente al Estado del Arte",
        ["Sistema", "Costo (MXN)", "Frec. (Hz)", "Campo", "Datos"],
        t2_rows, [0.95, 0.72, 0.56, 0.56, 0.56]
    )

    # ========================================================================
    # IV. CONCLUSIONES Y TRABAJO FUTURO (DISTINTA AL ABSTRACT)
    # ========================================================================
    add_ieee_h1(doc, "IV. Conclusiones y Trabajo Futuro")
    add_ieee_body(
        doc,
        "La integración física y evaluación experimental de KNTX comprueban que la combinación de una arquitectura "
        "sensorial híbrida en SPI a 3 MHz (BNO085 + 3× BMI160), la proyección sagital inmune a deriva de yaw y la "
        "segregación estricta de tareas Dual-Core en un ESP32-S3 a 80 MHz superan los principales cuellos de botella "
        "que limitan a los dispositivos wearables de bajo costo. Las pruebas en banco, cuerpo y cancha verificaron "
        "estabilidad determinista de 100 Hz sin pérdida de paquetes, resiliencia ante desconexión de nodos y "
        "operación portátil real integrada con una aplicación nativa iOS, reduciendo en dos órdenes de magnitud el "
        "costo respecto a los sistemas comerciales vigentes.",
        indent=False
    )
    add_ieee_body(
        doc,
        "Como limitaciones actuales reconocidas hacia la puesta en marcha comercial (SAT), las placas preperforadas "
        "imponen un volumen exterior de ~82.5 cm³ por satélite (superior a la meta de 40 cm³ prevista para PCB SMD) "
        "y el modo SH-2 del BNO085 satura impactos severos en ±8 g. En consecuencia, el trabajo futuro inmediato "
        "contempla: (1) la migración a PCB SMD de 4 capas con regulador de ultra-bajo dropout y divisor resistivo de "
        "100 kΩ para telemetría real de batería; (2) el estudio de concordancia Bland-Altman (≤ ±5°) y repetibilidad "
        "ICC (> 0.85) con 8–10 corredores frente a referencia óptica Kinovea a 120 fps [15], [16]; (3) las pruebas "
        "instrumentales de osciloscopio, descarga térmica de 3 h y certificación IP54/lavado; y (4) la expansión "
        "bilateral a 12 nodos sobre el mismo protocolo ESP-NOW."
    )

    # ========================================================================
    # REFERENCIAS (FORMATO IEEE EXACTO EN ESTRICTO ORDEN DE APARICIÓN)
    # ========================================================================
    add_ieee_h1(doc, "Referencias")
    ieee_refs = [
        '[1] T. F. Novacheck, "The biomechanics of running," Gait & Posture, vol. 7, no. 1, pp. 77–95, 1998.',
        '[2] J. Calvo et al., "Epidemiología y prevención de lesiones musculares en la práctica deportiva," Rev. Med. Deporte, 2020.',
        '[3] C. E. Milner, R. Ferber, C. D. Pollard, J. Hamill, and I. S. Davis, "Biomechanical factors associated with tibial stress fracture in female runners," Med. Sci. Sports Exerc., vol. 38, no. 2, pp. 323–328, 2006.',
        '[4] H. P. Crowell and I. S. Davis, "Gait retraining to reduce lower extremity loading in runners," Clin. Biomech., vol. 26, no. 1, pp. 78–83, 2011.',
        '[5] L. Ceriola, L. Molinaro, J. Taborri, F. Patanè, and I. Mileti, "IMU- and vision-based measurement techniques for joint kinematics: A narrative review," Sensors, vol. 26, no. 16, p. 5063, 2026.',
        '[6] M. Iosa, P. Picerno, S. Paolucci, and G. Morone, "Wearable inertial sensors for human movement analysis," Expert Rev. Med. Devices, vol. 13, no. 7, pp. 641–659, 2016.',
        '[7] CEVA / Hillcrest Labs, "BNO080 / BNO085 / BNO086 9-axis SiP Data Sheet," Doc. 1000-3927 v1.16, 2020.',
        '[8] Bosch Sensortec, "BMI160: Small, low power inertial measurement unit — Data sheet," BST-BMI160-DS000-09, 2020.',
        '[9] Espressif Systems, "ESP32-C3 Series Datasheet, ESP32-S3-WROOM-1 Datasheet & ESP-NOW User Guide," Shanghai, 2023.',
        '[10] International Electrotechnical Commission, "Secondary cells and batteries — Safety requirements for portable sealed secondary lithium cells," Standard IEC 62133-2, 2017.',
        '[11] S. O. H. Madgwick, A. J. L. Harrison, and R. Vaidyanathan, "Estimation of IMU and MARG orientation using a gradient descent algorithm," in Proc. IEEE ICORR, Zurich, Switzerland, 2011, pp. 1–7.',
        '[12] T. Seel, J. Raisch, and T. Schauer, "IMU-based joint angle measurement for gait analysis," Sensors, vol. 14, no. 4, pp. 6891–6909, 2014.',
        '[13] A. Cereatti et al., "ISB recommendations on the definition, estimation, and reporting of joint kinematics in human motion analysis applications using wearable inertial measurement technology," J. Biomech., vol. 173, p. 112225, 2024.',
        '[14] R. Ø. Nielsen et al., "Excessive progression in weekly running distance and risk of running-related injuries," J. Orthop. Sports Phys. Ther., vol. 44, no. 10, pp. 739–747, 2014.',
        '[15] J. M. Bland and D. G. Altman, "Statistical methods for assessing agreement between two methods of clinical measurement," The Lancet, vol. 327, no. 8476, pp. 307–310, 1986.',
        '[16] T. K. Koo and M. Y. Li, "A guideline of selecting and reporting intraclass correlation coefficients for reliability research," J. Chiropr. Med., vol. 15, no. 2, pp. 155–163, 2016.',
    ]
    for ref in ieee_refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.22)
        p.paragraph_format.first_line_indent = Inches(-0.22)
        p.paragraph_format.line_spacing = 1.02
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.8)
        r = p.add_run(ref)
        r.font.name = "Times New Roman"; r.font.size = Pt(8.0); r.font.color.rgb = RGB_BLACK

    os.makedirs(os.path.dirname(OUT_DOCX), exist_ok=True)
    doc.save(OUT_DOCX)
    print("OK PC6-B IEEE DOCX generado:", OUT_DOCX)


if __name__ == "__main__":
    build_pc6b()
