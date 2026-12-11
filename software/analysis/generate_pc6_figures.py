# -*- coding: utf-8 -*-
"""
Generador de Recortes de Estudio (Sin Fondo) y Figuras Científicas Exclusivas para PC6 KNTX
(Memoria Técnica APA PC6-A y Artículo Científico IEEE PC6-B).
Paleta Oficial KNTX · Dirección B · Laboratorio Editorial (Petróleo #0F4C5C / Papel #F1EFEA).
"""

import os
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFilter, ImageEnhance
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib import font_manager

REPO = r"c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU"
RAW_DIR = os.path.join(REPO, "docs", "evidencias", "pc6_fotos_reales")
HW_DIR  = os.path.join(REPO, "docs", "evidencias", "hardware_pc5")
OUT_DIR = os.path.join(REPO, "docs", "evidencias", "pc6_figuras")
os.makedirs(OUT_DIR, exist_ok=True)

FONT_BUNDLE = r"C:\KNTX\KNTX\.build\debug\KNTX_KNTX.bundle\Fonts"
if os.path.isdir(FONT_BUNDLE):
    for fn in os.listdir(FONT_BUNDLE):
        if fn.lower().endswith((".ttf", ".otf")):
            try:
                font_manager.fontManager.addfont(os.path.join(FONT_BUNDLE, fn))
            except Exception:
                pass

FONT_DISPLAY = "Barlow Condensed" if any("Barlow Condensed" in f.name for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
FONT_MONO = "IBM Plex Mono" if any("IBM Plex Mono" in f.name for f in font_manager.fontManager.ttflist) else "DejaVu Sans Mono"
FONT_SANS = "Segoe UI" if any("Segoe UI" in f.name for f in font_manager.fontManager.ttflist) else "DejaVu Sans"

PETROLEO = "#0F4C5C"
PET_OSC  = "#0A3742"
TRAZO    = "#5E9C9A"
NIEBLA   = "#CFE1DC"
PAPEL    = "#F1EFEA"
TARJETA  = "#F8F7F3"
TINTA    = "#111111"
GRIS     = "#555555"
BORDE    = "#D9D5CC"
OCRE     = "#A87A12"
ARCILLA  = "#C4561E"
WHITE    = "#FFFFFF"


def find_perspective_coeffs(dst_pts, src_pts):
    """Calcula coeficientes de homografía para PIL.Image.transform(PERSPECTIVE)."""
    matrix = []
    for p1, p2 in zip(dst_pts, src_pts):
        matrix.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0]*p1[0], -p2[0]*p1[1]])
        matrix.append([0, 0, 0, p1[0], p1[1], 1, -p2[1]*p1[0], -p2[1]*p1[1]])
    A = np.array(matrix, dtype=np.float64)
    B = np.array(src_pts, dtype=np.float64).reshape(8)
    res = np.linalg.solve(A, B)
    return res.tolist()


def extract_clean_module(img_path, src_corners, out_w, out_h, radius=24, contrast=1.12, sharp=1.25):
    """
    Extrae el módulo PETG real rectificado en perspectiva (cero fondo, cero dedos),
    aplica esquina redondeada suave, realce de estudio y sombra flotante RGBA.
    """
    im = ImageOps.exif_transpose(Image.open(img_path)).convert("RGB")
    dst_corners = [(0, 0), (out_w, 0), (out_w, out_h), (0, out_h)]
    coeffs = find_perspective_coeffs(dst_corners, src_corners)
    warped = im.transform((out_w, out_h), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)

    # Realce suave de estudio (sin alterar veracidad física)
    warped = ImageEnhance.Contrast(warped).enhance(contrast)
    warped = ImageEnhance.Brightness(warped).enhance(1.04)
    warped = ImageEnhance.Sharpness(warped).enhance(sharp)

    # Máscara con esquinas redondeadas limpias (borde interno de 3 px para eliminar cualquier halo)
    mask = Image.new("L", (out_w, out_h), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.rounded_rectangle([3, 3, out_w - 4, out_h - 4], radius=radius, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.0))

    rgba = warped.convert("RGBA")
    rgba.putalpha(mask)

    # Lienzo con sombra de estudio suave
    pad = 48
    cw, ch = out_w + 2 * pad, out_h + 2 * pad
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))

    # Sombra difusa desplazada hacia abajo-derecha
    sh_mask = Image.new("L", (cw, ch), 0)
    sdraw = ImageDraw.Draw(sh_mask)
    sdraw.rounded_rectangle([pad + 6, pad + 14, pad + out_w + 6, pad + out_h + 14], radius=radius, fill=105)
    sh_mask = sh_mask.filter(ImageFilter.GaussianBlur(18))
    shadow = Image.new("RGBA", (cw, ch), (12, 24, 28, 0))
    shadow.putalpha(sh_mask)

    canvas = Image.alpha_composite(canvas, shadow)
    canvas.paste(rgba, (pad, pad), rgba)
    return canvas


def crop_cover(img_path, target_aspect, x_bias=0.5, y_bias=0.5):
    im = ImageOps.exif_transpose(Image.open(img_path)).convert("RGB")
    w, h = im.size
    cur = w / float(h)
    if cur > target_aspect:
        new_w = int(round(h * target_aspect))
        left = max(0, min(int(round((w - new_w) * x_bias)), w - new_w))
        im = im.crop((left, 0, left + new_w, h))
    else:
        new_h = int(round(w / target_aspect))
        top = max(0, min(int(round((h - new_h) * y_bias)), h - new_h))
        im = im.crop((0, top, w, top + new_h))
    return np.asarray(im)


def build_studio_cutouts():
    # 1. Gateway S3 PETG real (74.8 x 56.3 mm -> 748 x 563 px)
    gw = extract_clean_module(
        os.path.join(RAW_DIR, "04_gateway_s3_petg_kntx.jpg"),
        src_corners=[(106, 442), (373, 187), (586, 336), (341, 642)],
        out_w=748, out_h=563, radius=20
    )
    gw_path = os.path.join(OUT_DIR, "cutout_gateway_s3_petg.png")
    gw.save(gw_path)

    # 2. Satélite PETG #1 real (56.8 x 54.8 mm -> 568 x 548 px)
    sat1 = extract_clean_module(
        os.path.join(RAW_DIR, "01_satelite_petg_kntx_a.jpg"),
        src_corners=[(439, 254), (594, 469), (394, 616), (242, 396)],
        out_w=568, out_h=548, radius=20
    )
    sat1_path = os.path.join(OUT_DIR, "cutout_satelite_petg_1.png")
    sat1.save(sat1_path)

    # 3. Satélite PETG #2 con tornillos M2 real (56.8 x 54.8 mm -> 568 x 548 px)
    sat2 = extract_clean_module(
        os.path.join(RAW_DIR, "03_satelite_petg_kntx_tornillos.jpg"),
        src_corners=[(446, 598), (263, 442), (404, 282), (584, 434)],
        out_w=568, out_h=548, radius=20
    )
    sat2_path = os.path.join(OUT_DIR, "cutout_satelite_petg_2.png")
    sat2.save(sat2_path)
    print("OK cutouts:", gw_path, sat1_path, sat2_path)
    return gw, sat1, sat2


# ============================================================================
# FIGURA PORTADA HERO (SIN FONDO — COMPOSICIÓN EDITORIAL DE ESTUDIO)
# ============================================================================
def gen_cover_hero(gw_rgba, sat1_rgba, sat2_rgba):
    fig = plt.figure(figsize=(10.4, 4.1), dpi=300)
    fig.patch.set_facecolor(PAPEL)

    # Fondo editorial sutil con marco petróleo fino
    fig.add_artist(patches.FancyBboxPatch(
        (0.015, 0.03), 0.97, 0.94,
        boxstyle="round,pad=0.002,rounding_size=0.015",
        facecolor=TARJETA, edgecolor=BORDE, linewidth=1.2, transform=fig.transFigure, zorder=0
    ))
    fig.add_artist(patches.Rectangle((0.015, 0.942), 0.97, 0.028, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure, zorder=1))
    fig.text(0.035, 0.956, "PROTOTIPO FÍSICO AS-BUILT · ENVOLVENTES PETG IMPRESAS EN 3D (FOTOGRAFÍA REAL SIN FONDO)",
             fontname=FONT_MONO, fontsize=7.6, fontweight="bold", color=WHITE, va="center", zorder=2)
    fig.text(0.965, 0.956, "KNTX · REV 3.0", fontname=FONT_MONO, fontsize=7.4, color=NIEBLA, ha="right", va="center", zorder=2)

    # Colocar los 3 módulos reales recortados en estudio: Gateway (izq), Satélite 1 (centro), Satélite 2 M2 (der)
    ax1 = fig.add_axes([0.04, 0.16, 0.36, 0.72], zorder=5)
    ax1.imshow(np.asarray(gw_rgba)); ax1.axis("off")

    ax2 = fig.add_axes([0.41, 0.17, 0.27, 0.70], zorder=5)
    ax2.imshow(np.asarray(sat1_rgba)); ax2.axis("off")

    ax3 = fig.add_axes([0.69, 0.17, 0.27, 0.70], zorder=5)
    ax3.imshow(np.asarray(sat2_rgba)); ax3.axis("off")

    # Etiquetas limpias debajo de cada módulo
    labels = [
        (0.22, "GATEWAY LUMBAR (N0 · ESP32-S3)", "74.8 × 56.3 mm · BMI160 SPI + BLE 5.0"),
        (0.545, "SATÉLITE TIBIA / FÉMUR (ESP32-C3)", "56.8 × 54.8 mm · Switch KCD1 + PETG"),
        (0.825, "SATÉLITE PIE (CIERRE M2)", "56.8 × 54.8 mm · ~42.3 g · LiPo 400 mAh"),
    ]
    for cx, t1, t2 in labels:
        fig.text(cx, 0.125, t1, fontname=FONT_MONO, fontsize=7.6, fontweight="bold", color=PET_OSC, ha="center", va="center")
        fig.text(cx, 0.072, t2, fontname=FONT_SANS, fontsize=7.4, color=GRIS, ha="center", va="center")

    out = os.path.join(OUT_DIR, "fig_pc6_00_portada_hero.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA PC6-01: PROTOTIPO EXTERIOR (PETG SIN FONDO) VS INTERIOR (SOLDADO)
# ============================================================================
def gen_fig_ext_int(gw_rgba, sat2_rgba):
    fig_w, fig_h = 11.2, 8.6
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=300)
    fig.patch.set_facecolor(PAPEL)
    fig.add_artist(patches.Rectangle((0.022, 0.968), 0.956, 0.008, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure))
    fig.text(0.022, 0.942, "EVIDENCIA AS-BUILT · INTEGRACIÓN EXTERIOR (PETG 3D) E INTERIOR (ELECTRÓNICA SOLDADA)",
             fontname=FONT_MONO, fontsize=8.4, fontweight="bold", color=PETROLEO)
    fig.text(0.978, 0.942, "KNTX · PC6 MEMORIA TÉCNICA", fontname=FONT_MONO, fontsize=8.0, color=GRIS, ha="right")
    fig.text(0.022, 0.896, "CONSOLIDACIÓN FÍSICA DE LOS MÓDULOS EN CARCASA PETG Y PLACA SOLDADA",
             fontname=FONT_DISPLAY, fontsize=19.0, fontweight="bold", color=TINTA)
    fig.text(0.022, 0.866, "Izquierda: módulos finales encapsulados en PETG negro mate (recorte de estudio sin fondo). Derecha: electrónica interna soldada sin protoboards",
             fontname=FONT_SANS, fontsize=9.0, color=GRIS)

    cards = [
        ("A · GATEWAY LUMBAR S3 (PETG IMPRESO)", "74.8 × 56.3 × 29.0 mm · Grabado KNTX + KCD1 sellado", PET_OSC, (0.022, 0.465), "rgba", gw_rgba),
        ("B · ELECTRÓNICA INTERNA GATEWAY S3", "ESP32-S3 DevKitC-1 · BMI160 FSPI · HW-373 · Banda 25 mm", PETROLEO, (0.510, 0.465), "photo", os.path.join(HW_DIR, "00_nodo0_lumbar_gateway_s3.jpg")),
        ("C · SATÉLITE COMPACTO (PETG + TORNILLOS M2)", "56.8 × 54.8 × 26.5 mm · Masa ~42.3 g · Cierre 4× M2", TRAZO, (0.022, 0.062), "rgba", sat2_rgba),
        ("D · ELECTRÓNICA INTERNA SATÉLITE TIBIA", "ESP32-C3 SuperMini · GY-BNO085 SPI · LiPo 400 mAh · HW-373", ARCILLA, (0.510, 0.062), "photo", os.path.join(HW_DIR, "01_nodo1_tibia_bno085.jpg")),
    ]
    cw, ch = 0.468, 0.378
    for hdr, sub, col, (cx, cy), kind, data in cards:
        fig.add_artist(patches.FancyBboxPatch(
            (cx, cy), cw, ch, boxstyle="round,pad=0.002,rounding_size=0.008",
            facecolor=TARJETA, edgecolor=BORDE, linewidth=1.1, transform=fig.transFigure, zorder=1
        ))
        fig.add_artist(patches.Rectangle((cx, cy + ch - 0.036), cw, 0.036, facecolor=col, edgecolor="none", transform=fig.transFigure, zorder=2))
        fig.text(cx + 0.012, cy + ch - 0.018, hdr, fontname=FONT_MONO, fontsize=8.4, fontweight="bold", color=WHITE, va="center", zorder=3)

        ax_w, ax_h = cw - 0.020, ch - 0.082
        ax = fig.add_axes([cx + 0.010, cy + 0.038, ax_w, ax_h], zorder=5)
        if kind == "rgba":
            ax.set_facecolor(TARJETA)
            ax.imshow(np.asarray(data))
            ax.axis("off")
        else:
            arr = crop_cover(data, (ax_w * fig_w) / (ax_h * fig_h))
            ax.imshow(arr)
            ax.set_xticks([]); ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_edgecolor(BORDE); sp.set_linewidth(0.8)

        fig.text(cx + 0.012, cy + 0.018, sub, fontname=FONT_SANS, fontsize=8.0, color=TINTA, va="center", zorder=3)

    fig.add_artist(patches.Rectangle((0.022, 0.014), 0.956, 0.032, facecolor=NIEBLA, edgecolor=TRAZO, linewidth=0.8, transform=fig.transFigure))
    fig.text(0.50, 0.030, "CANDADO 2 Y 3 CUMPLIDOS: PROTOTIPO 100% SOLDADO Y ENCAPSULADO EN PETG (FOTOGRAFÍAS REALES SIN ELEMENTOS SINTÉTICOS)",
             fontname=FONT_MONO, fontsize=7.6, fontweight="bold", color=PET_OSC, ha="center", va="center")

    out = os.path.join(OUT_DIR, "fig_pc6_01_carcasas_petg_reales_estudio.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA PC6-02: DIVULGACIÓN Y DEMOSTRACIÓN EN EXPOTRÓNICA 2026
# ============================================================================
def gen_fig_expotronica():
    fig_w, fig_h = 11.2, 6.8
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=300)
    fig.patch.set_facecolor(PAPEL)
    fig.add_artist(patches.Rectangle((0.022, 0.965), 0.956, 0.008, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure))
    fig.text(0.022, 0.935, "DIVULGACIÓN Y ETAPA OPERAR (CDIO) · ESCUELA DE INGENIERÍA, UNIVERSIDAD MODELO",
             fontname=FONT_MONO, fontsize=8.4, fontweight="bold", color=PETROLEO)
    fig.text(0.978, 0.935, "EXPOTRÓNICA 2026", fontname=FONT_MONO, fontsize=8.0, color=GRIS, ha="right")
    fig.text(0.022, 0.884, "PRESENTACIÓN Y DEMOSTRACIÓN EN VIVO DE KNTX EN EXPOTRÓNICA 2026",
             fontname=FONT_DISPLAY, fontsize=19.0, fontweight="bold", color=TINTA)
    fig.text(0.022, 0.850, "Exposición ante jurado académico y comunidad universitaria demostrando los módulos PETG colocados en extremidad inferior y enlace BLE en vivo",
             fontname=FONT_SANS, fontsize=9.0, color=GRIS)

    # Panel Izquierdo: foto real en escenario ajustada limpiamente al marco
    ax_img = fig.add_axes([0.022, 0.055, 0.520, 0.765], zorder=5)
    im = ImageOps.exif_transpose(Image.open(os.path.join(RAW_DIR, "00_expotronica_2026_escenario.jpg"))).convert("RGB")
    w, h = im.size
    im_crop = im.crop((0, int(h * 0.14), w, int(h * 0.86)))
    im_crop = ImageEnhance.Contrast(im_crop).enhance(1.06)
    ax_img.imshow(np.asarray(im_crop))
    ax_img.set_xticks([]); ax_img.set_yticks([])
    for sp in ax_img.spines.values():
        sp.set_edgecolor(PET_OSC); sp.set_linewidth(1.4)

    cw, ch = im_crop.size
    ax_img.annotate(
        "Módulo KNTX PETG\ncolocado en vivo",
        xy=(cw * 0.435, ch * 0.785), xytext=(cw * 0.10, ch * 0.87),
        color=WHITE, fontname=FONT_MONO, fontsize=7.6, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", facecolor=PET_OSC, edgecolor=TRAZO, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=NIEBLA, lw=1.6)
    )

    # Panel Derecho: ficha ejecutiva ocupando exactamente el espacio contiguo
    rx, ry, rw, rh = 0.560, 0.055, 0.418, 0.765
    fig.add_artist(patches.FancyBboxPatch(
        (rx, ry), rw, rh, boxstyle="round,pad=0.002,rounding_size=0.010",
        facecolor=TARJETA, edgecolor=BORDE, linewidth=1.1, transform=fig.transFigure, zorder=1
    ))
    fig.add_artist(patches.Rectangle((rx, ry + rh - 0.055), rw, 0.055, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure, zorder=2))
    fig.text(rx + 0.018, ry + rh - 0.0275, "FICHA DE VALIDACIÓN Y DIVULGACIÓN",
             fontname=FONT_MONO, fontsize=8.4, fontweight="bold", color=WHITE, va="center", zorder=3)

    items = [
        ("FORO INSTITUCIONAL", "Expotrónica 2026 — Escuela de Ingeniería,\nUniversidad Modelo (Campus Mérida, Yucatán)."),
        ("DEMOSTRACIÓN EN VIVO", "Operación autónoma en batería de los módulos\nencapsulados en PETG sobre pierna derecha,\nmostrando telemetría en tiempo real al jurado."),
        ("RETROALIMENTACIÓN CLAVE", "Validación positiva de ergonomía portátil, cero\ncables corporales, rapidez de montaje (< 2 min)\ny lectura intuitiva orientada al deportista."),
        ("IMPACTO EN FASE III (PC6)", "Acredita la etapa Operar (O) del marco CDIO\ny respalda el cierre de Seminario IMK, Memoria\nTécnica APA (PC6-A) y Artículo IEEE (PC6-B)."),
    ]
    for i, (t, b) in enumerate(items):
        yy = ry + rh - 0.115 - i * 0.165
        fig.add_artist(patches.Rectangle((rx + 0.018, yy - 0.092), 0.005, 0.108, facecolor=TRAZO if i % 2 == 0 else PETROLEO, transform=fig.transFigure, zorder=2))
        fig.text(rx + 0.032, yy + 0.004, t, fontname=FONT_MONO, fontsize=8.2, fontweight="bold", color=PET_OSC, zorder=3)
        fig.text(rx + 0.032, yy - 0.082, b, fontname=FONT_SANS, fontsize=8.3, color=TINTA, linespacing=1.28, zorder=3)

    out = os.path.join(OUT_DIR, "fig_pc6_02_expotronica_2026.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA PC6-03: BENCHMARKING COMPETITIVO Y BRECHA DE COSTO (PC6-A Y PC6-B)
# ============================================================================
def gen_fig_benchmarking():
    fig = plt.figure(figsize=(11.2, 5.4), dpi=300)
    fig.patch.set_facecolor(PAPEL)
    fig.add_artist(patches.Rectangle((0.022, 0.962), 0.956, 0.008, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure))
    fig.text(0.022, 0.928, "BENCHMARKING TÉCNICO-ECONÓMICO · POSICIONAMIENTO DE KNTX FRENTE AL ESTADO DEL ARTE",
             fontname=FONT_MONO, fontsize=8.4, fontweight="bold", color=PETROLEO)
    fig.text(0.978, 0.928, "PC6-A / PC6-B IEEE", fontname=FONT_MONO, fontsize=8.0, color=GRIS, ha="right")
    fig.text(0.022, 0.870, "RELACIÓN COSTO-CAPACIDAD: KNTX (< 1% DEL ESTÁNDAR COMERCIAL) A 100 Hz SIN CABLES",
             fontname=FONT_DISPLAY, fontsize=18.5, fontweight="bold", color=TINTA)

    # Panel Izquierdo: Escala logarítmica de costo (MXN)
    ax1 = fig.add_axes([0.138, 0.14, 0.375, 0.67])
    ax1.set_facecolor(TARJETA)
    systems = ["KNTX PC5\n(4 nodos)", "KNTX Proy.\n(12 nodos)", "Movella Xsens\nMVN Awinda", "Noraxon\nUltium Motion", "Laboratorio\nÓptico Vicon"]
    costs = [2340, 5680, 240000, 320000, 1500000]
    colors = [PET_OSC, TRAZO, ARCILLA, "#9E6A4B", "#6D7A82"]
    bars = ax1.barh(systems, costs, color=colors, edgecolor=TINTA, linewidth=0.7, height=0.58)
    ax1.set_xscale("log")
    ax1.set_xlim(1000, 18000000)
    ax1.invert_yaxis()
    ax1.grid(axis="x", linestyle="--", alpha=0.45, color=BORDE)
    ax1.set_xlabel("Costo estimado de adquisición (MXN, escala logarítmica)", fontname=FONT_SANS, fontsize=8.2, color=TINTA)
    ax1.set_title("A) Comparativa de Costo (Escala Logarítmica)", fontname=FONT_MONO, fontsize=8.5, fontweight="bold", color=PET_OSC, loc="left", pad=8)
    ax1.tick_params(labelsize=7.9, colors=TINTA)
    for sp in ["top", "right"]:
        ax1.spines[sp].set_visible(False)
    for bar, val in zip(bars, costs):
        lbl = f"${val:,.0f} MXN"
        ax1.text(val * 1.18, bar.get_y() + bar.get_height()/2, lbl,
                 va="center", ha="left", fontname=FONT_MONO, fontsize=7.4, fontweight="bold", color=TINTA)

    # Panel Derecho: Matriz visual de capacidades técnicas (puntuación 0–5 por criterio)
    ax2 = fig.add_axes([0.578, 0.14, 0.398, 0.67])
    ax2.set_facecolor(TARJETA)
    criteria = ["Accesibilidad\neconómica", "Portabilidad\nen campo", "Inmunidad\nmagnética", "Datos abiertos\n(.CSV / código)", "Frecuencia\n≥ 100 Hz"]
    x = np.arange(len(criteria))
    w = 0.25
    s_kntx  = [5.0, 4.7, 5.0, 5.0, 4.8]
    s_xsens = [1.0, 3.8, 3.5, 2.5, 5.0]
    s_acad  = [4.5, 2.2, 2.5, 4.2, 2.8]

    ax2.bar(x - w, s_kntx,  w, label="KNTX As-Built (Híbrido SPI)", color=PET_OSC, edgecolor=TINTA, lw=0.6)
    ax2.bar(x,     s_xsens, w, label="Movella Xsens (Comercial)",   color=ARCILLA, edgecolor=TINTA, lw=0.6)
    ax2.bar(x + w, s_acad,  w, label="Prototipo I2C MPU6050",       color="#9EB4B8", edgecolor=TINTA, lw=0.6)
    ax2.set_ylim(0, 6.45)
    ax2.set_yticks([0, 1, 2, 3, 4, 5])
    ax2.set_xticks(x)
    ax2.set_xticklabels(criteria, fontname=FONT_SANS, fontsize=7.3, color=TINTA)
    ax2.set_ylabel("Desempeño relativo (0–5)", fontname=FONT_SANS, fontsize=8.2, color=TINTA)
    ax2.set_title("B) Perfil Técnico Multidimensional", fontname=FONT_MONO, fontsize=8.5, fontweight="bold", color=PET_OSC, loc="left", pad=8)
    ax2.grid(axis="y", linestyle="--", alpha=0.45, color=BORDE)
    ax2.legend(loc="upper center", ncol=2, fontsize=6.9, frameon=True, facecolor=WHITE, edgecolor=BORDE, bbox_to_anchor=(0.5, 0.99))
    for sp in ["top", "right"]:
        ax2.spines[sp].set_visible(False)

    out = os.path.join(OUT_DIR, "fig_pc6_03_benchmarking_radar_costo.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


if __name__ == "__main__":
    gw, sat1, sat2 = build_studio_cutouts()
    gen_cover_hero(gw, sat1, sat2)
    gen_fig_ext_int(gw, sat2)
    gen_fig_expotronica()
    gen_fig_benchmarking()
    print("ALL PC6 STUDIO CUTOUTS AND FIGURES GENERATED.")
