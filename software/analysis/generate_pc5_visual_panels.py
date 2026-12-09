# -*- coding: utf-8 -*-
"""
Generador de Paneles Visuales y Fotográficos As-Built de FORMATO GRANDE para PC5 KNTX.
Identidad Visual Oficial: KNTX Dirección B · Laboratorio Editorial · Paleta Petróleo.
Diseñado para máxima legibilidad en PDF impreso y pantalla (ancho completo 7.35 in):
  - fig_pc5_10_hardware_asbuilt_real.png  (11.2 x 10.0 in — 4 fotos grandes de taller)
  - fig_pc5_11_app_ios_evidencia_real.png (11.2 x 12.6 in — 2 filas: 2 + 3 iPhones grandes)
  - fig_pc5_12_prueba_campo_gimnasio.png  (11.2 x 7.4 in  — 3 paneles grandes + cinta KPI)
  - fig_pc5_13_corte_mecanico_carcasa.png (11.2 x 7.2 in  — corte mecánico + planta grande)
"""

import os
import numpy as np
from PIL import Image, ImageOps
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib import font_manager

REPO = r"c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU"
OUT_DIR = os.path.join(REPO, "docs", "evidencias", "pc5_figuras")
HW_DIR = os.path.join(REPO, "docs", "evidencias", "hardware_pc5")
APP_DIR = os.path.join(REPO, "docs", "evidencias", "app-iphone")
FIELD_DIR = os.path.join(REPO, "docs", "evidencias", "campo_pc5")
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


def crop_cover(img_path, target_aspect, x_bias=0.5):
    im = Image.open(img_path)
    im = ImageOps.exif_transpose(im).convert("RGB")
    w, h = im.size
    cur = w / float(h)
    if cur > target_aspect:
        new_w = int(round(h * target_aspect))
        left = max(0, min(int(round((w - new_w) * x_bias)), w - new_w))
        im = im.crop((left, 0, left + new_w, h))
    else:
        new_h = int(round(w / target_aspect))
        top = (h - new_h) // 2
        im = im.crop((0, top, w, top + new_h))
    return np.asarray(im)


def draw_header(fig, kicker, title, subtitle, y_top=0.972, step=0.026, badge="KNTX · PC5 AS-BUILT"):
    fig.patch.set_facecolor(PAPEL)
    fig.add_artist(patches.Rectangle((0.022, y_top), 0.956, 0.007, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure))
    fig.text(0.022, y_top - step * 0.85, kicker, fontname=FONT_MONO, fontsize=8.8, fontweight="bold", color=PETROLEO)
    fig.text(0.978, y_top - step * 0.85, badge, fontname=FONT_MONO, fontsize=8.2, color=GRIS, ha="right")
    fig.text(0.022, y_top - step * 2.25, title, fontname=FONT_DISPLAY, fontsize=20.0, fontweight="bold", color=TINTA)
    fig.text(0.022, y_top - step * 3.20, subtitle, fontname=FONT_SANS, fontsize=9.2, color=GRIS)


# ============================================================================
# FIGURA 10: 4 MÓDULOS SOLDADOS REALES (FORMATO GRANDE DE PÁGINA COMPLETA)
# ============================================================================
def gen_fig10_hardware_real():
    fig_w, fig_h = 11.2, 10.0
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=300)
    draw_header(
        fig,
        "FIGURA 2.4 · INTEGRACIÓN FÍSICA AS-BUILT (FOTOGRAFÍAS REALES DE TALLER)",
        "LOS 4 MÓDULOS SOLDADOS Y PORTÁTILES EN BANDA ELÁSTICA VELCRO",
        "Placas consolidadas con ESP32-S3/C3, IMUs Bosch SPI 3 MHz, carga HW-373 (TP4056 + DW01A), LiPo 3.7 V 400 mAh e interruptor KCD1",
        y_top=0.975, step=0.024
    )

    items = [
        (os.path.join(HW_DIR, "00_nodo0_lumbar_gateway_s3.jpg"), "NODO 0 · LUMBAR (GATEWAY S3)",
         "ESP32-S3 DevKitC-1 · BMI160 FSPI 3 MHz · HW-373 · Banda 25 mm", PET_OSC),
        (os.path.join(HW_DIR, "01_nodo1_tibia_bno085.jpg"), "NODO 1 · TIBIA (IMPACTO 9-DOF)",
         "ESP32-C3 SuperMini · GY-BNO085 SPI+INT · LiPo 400 mAh · HW-373", PETROLEO),
        (os.path.join(HW_DIR, "02_nodo2_femur_bmi160.jpg"), "NODO 2 · FÉMUR (MUSLO LATERAL)",
         "ESP32-C3 SuperMini · Bosch BMI160 SPI · LiPo 400 mAh · Switch KCD1", TRAZO),
        (os.path.join(HW_DIR, "03_nodo3_pie_bmi160.jpg"), "NODO 3 · PIE (EMPEINE DERECHO)",
         "ESP32-C3 SuperMini · Bosch BMI160 SPI · LiPo 400 mAh · Switch KCD1", ARCILLA),
    ]

    card_w, card_h = 0.468, 0.395
    positions = [
        (0.022, 0.480),
        (0.510, 0.480),
        (0.022, 0.066),
        (0.510, 0.066),
    ]

    for (img_path, label, spec, accent), (cx, cy) in zip(items, positions):
        fig.add_artist(patches.FancyBboxPatch(
            (cx, cy), card_w, card_h,
            boxstyle="round,pad=0.002,rounding_size=0.008",
            facecolor=TARJETA, edgecolor=BORDE, linewidth=1.1,
            transform=fig.transFigure, zorder=1
        ))
        fig.add_artist(patches.Rectangle(
            (cx, cy + card_h - 0.034), card_w, 0.034,
            facecolor=accent, edgecolor="none", transform=fig.transFigure, zorder=2
        ))
        fig.text(cx + 0.012, cy + card_h - 0.017, label,
                 fontname=FONT_MONO, fontsize=9.0, fontweight="bold", color=WHITE, va="center", zorder=3)

        ax_w, ax_h = card_w - 0.018, card_h - 0.076
        ax = fig.add_axes([cx + 0.009, cy + 0.036, ax_w, ax_h], zorder=5)
        arr = crop_cover(img_path, (ax_w * fig_w) / (ax_h * fig_h))
        ax.imshow(arr)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor(BORDE)
            sp.set_linewidth(0.8)

        fig.text(cx + 0.012, cy + 0.017, spec,
                 fontname=FONT_SANS, fontsize=8.3, color=TINTA, va="center", zorder=3)

    fig.add_artist(patches.Rectangle((0.022, 0.016), 0.956, 0.034, facecolor=NIEBLA, edgecolor=TRAZO, linewidth=0.9, transform=fig.transFigure))
    fig.text(
        0.50, 0.033,
        "AUTONOMÍA PORTÁTIL: 4× LiPo 3.7 V 400 mAh (1.48 Wh) · 4× HW-373 (USB-C + corte DW01A) · Peso satélite ~42.3 g · ESP-NOW 15 dBm + BLE 5.0",
        fontname=FONT_MONO, fontsize=7.8, fontweight="bold", color=PET_OSC, ha="center", va="center"
    )

    out = os.path.join(OUT_DIR, "fig_pc5_10_hardware_asbuilt_real.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 11: APP NATIVA iOS KNTX EN iPHONE (2 FILAS GRANDES: 2 + 3 PANTALLAS)
# ============================================================================
def gen_fig11_app_ios_real():
    fig_w, fig_h = 11.2, 12.6
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=300)
    draw_header(
        fig,
        "FIGURA 2.6 · EVIDENCIA DE SOFTWARE AS-BUILT (CAPTURAS REALES EN iPHONE · SWIFTUI / COREBLUETOOTH)",
        "APLICACIÓN NATIVA iOS KNTX: TELEMETRÍA BLE 5.0 EN VIVO Y SESIONES REALES DE CAMPO",
        "Fila superior: pantalla de Laboratorio conectada 4/4 (~100 Hz) y consola cruda de 14 campos. Fila inferior: sesiones reales (1.02 km / 46 cm), Progreso y Moments",
        y_top=0.978, step=0.020
    )

    def draw_phone(x0, y0, w, h, img_path, badge, caption, badge_color):
        # Badge superior
        fig.add_artist(patches.FancyBboxPatch(
            (x0, y0 + h + 0.010), w, 0.024,
            boxstyle="round,pad=0.001,rounding_size=0.005",
            facecolor=badge_color, edgecolor="none", transform=fig.transFigure, zorder=2
        ))
        fig.text(x0 + w / 2, y0 + h + 0.022, badge,
                 fontname=FONT_MONO, fontsize=8.0, fontweight="bold", color=WHITE, ha="center", va="center", zorder=3)

        # Marco iPhone
        fig.add_artist(patches.FancyBboxPatch(
            (x0 + 0.004, y0), w - 0.008, h,
            boxstyle="round,pad=0.003,rounding_size=0.014",
            facecolor="#1A1D1F", edgecolor="#3A4044", linewidth=1.3,
            transform=fig.transFigure, zorder=1
        ))

        im = ImageOps.exif_transpose(Image.open(img_path)).convert("RGB")
        ax = fig.add_axes([x0 + 0.011, y0 + 0.008, w - 0.022, h - 0.016], zorder=5)
        ax.imshow(np.asarray(im), aspect="auto")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

        fig.text(x0 + w / 2, y0 - 0.020, caption,
                 fontname=FONT_SANS, fontsize=8.3, fontweight="bold", color=TINTA, ha="center", va="center", zorder=3)

    # FILA SUPERIOR: 2 teléfonos GRANDES + tarjeta técnica explicativa en medio/costado
    # Cada teléfono iPhone tiene relación aprox 9:19.5 (w/h ~ 0.46). En figura 11.2 x 12.6:
    # h_fig = 0.395 -> 4.98 in alto -> w_in = 2.32 in -> w_fig = 0.207
    top_h = 0.365
    top_y = 0.512
    top_w = 0.210

    draw_phone(
        0.042, top_y, top_w, top_h,
        os.path.join(APP_DIR, "01_labview_conectado_4nodos.jpg"),
        "A · LABVIEW BLE EN VIVO",
        "4/4 sensores · 100/99/99/99 Hz",
        PET_OSC
    )
    draw_phone(
        0.288, top_y, top_w, top_h,
        os.path.join(APP_DIR, "02_labview_paquetes_crudos.jpg"),
        "B · CONSOLA 14 CAMPOS",
        "Trama cada 30 ms · Máscara 15",
        PET_OSC
    )

    # Tarjeta técnica a la derecha de los 2 teléfonos de LabView
    tx, ty, tw, th = 0.534, top_y, 0.444, top_h + 0.034
    fig.add_artist(patches.FancyBboxPatch(
        (tx, ty), tw, th,
        boxstyle="round,pad=0.002,rounding_size=0.008",
        facecolor=TARJETA, edgecolor=BORDE, linewidth=1.1, transform=fig.transFigure, zorder=1
    ))
    fig.add_artist(patches.Rectangle((tx, ty + th - 0.030), tw, 0.030, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure, zorder=2))
    fig.text(tx + 0.015, ty + th - 0.015, "TELEMETRÍA VERIFICADA EN iPHONE REAL",
             fontname=FONT_MONO, fontsize=8.4, fontweight="bold", color=WHITE, va="center", zorder=3)

    bullets = [
        ("ENLACE COREBLUETOOTH BLE 5.0",
         "Conexión directa al periférico KNTX_Gateway_S3\n(UUIDs ...def0 / ...def1 / ...def2) con tasa real\nde 34 paq/s (periodo BLE exacto de 30 ms)."),
        ("4/4 NODOS SIMULTÁNEOS A ~100 Hz",
         "Lumbar: 100 Hz · Tibia: 100 Hz · Fémur: 99 Hz\nPie: 100 Hz. Máscara binaria 15 (0b1111) activa\ny estado Calibrado OK en postura neutral ('c')."),
        ("CINEMÁTICA Y TRAMA CRUDA AUDITABLE",
         "Despliegue simultáneo de Rodilla, Tobillo, Cadera,\nPelvis, Tibia, Pie, impacto tibial (g) y zancadas,\ncon grabación directa a .CSV (Grabadora.swift)."),
        ("DISEÑO DE MARCA KNTX (DIRECCIÓN B)",
         "Paleta oficial Petróleo (#0F4C5C), Papel (#F1EFEA)\ny Tinta (#111111). Compilado en Swift 6 (iOS 17+)\ncon xtool e instalado en iPhone real."),
    ]
    for i, (bt, bb) in enumerate(bullets):
        by = ty + th - 0.056 - i * 0.088
        fig.add_artist(patches.Rectangle((tx + 0.016, by - 0.054), 0.005, 0.068, facecolor=TRAZO if i % 2 == 0 else PETROLEO, transform=fig.transFigure, zorder=2))
        fig.text(tx + 0.030, by + 0.003, bt, fontname=FONT_MONO, fontsize=8.0, fontweight="bold", color=PET_OSC, zorder=3)
        fig.text(tx + 0.030, by - 0.046, bb, fontname=FONT_SANS, fontsize=8.0, color=TINTA, linespacing=1.24, zorder=3)

    # FILA INFERIOR: 3 teléfonos GRANDES con separación holgada respecto a fila superior
    bot_h = 0.355
    bot_y = 0.068
    bot_w = 0.205
    xs = [0.095, 0.398, 0.700]
    bot_items = [
        (os.path.join(APP_DIR, "03_inicio_sesiones_reales.jpg"), "C · INICIO (SESIONES)", "Carrera 1.02 km (5:56) · Básquet 46 cm"),
        (os.path.join(APP_DIR, "04_progreso_carga.jpg"),         "D · PROGRESO CLÍNICO",  "Carga semanal · Regla +30% (Nielsen)"),
        (os.path.join(APP_DIR, "05_moments_hitos.jpg"),          "E · MOMENTS (HITOS)",   "1.ª carrera con trazo · 3 saltos medidos"),
    ]
    for x0, (p, b, c) in zip(xs, bot_items):
        draw_phone(x0, bot_y, bot_w, bot_h, p, b, c, PETROLEO)

    # Barra inferior técnica
    fig.add_artist(patches.Rectangle((0.022, 0.012), 0.956, 0.026, facecolor=NIEBLA, edgecolor=TRAZO, linewidth=0.8, transform=fig.transFigure))
    fig.text(
        0.50, 0.025,
        "27 MÓDULOS SWIFTUI EN REPOSITORIO (software/ios_app/) · CAPTURAS SIN EDICIÓN TOMADAS DIRECTAMENTE EN iPHONE EL 8 DE DICIEMBRE DE 2026",
        fontname=FONT_MONO, fontsize=7.6, fontweight="bold", color=PET_OSC, ha="center", va="center"
    )

    out = os.path.join(OUT_DIR, "fig_pc5_11_app_ios_evidencia_real.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 12: PRUEBA DE CAMPO REAL EN GIMNASIO (FORMATO GRANDE)
# ============================================================================
def gen_fig12_campo_gimnasio():
    fig_w, fig_h = 11.2, 7.2
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=300)
    draw_header(
        fig,
        "FIGURA 3.5 · VALIDACIÓN DINÁMICA DE CAMPO (VIDEO CONTINUO 63.2 s · GIMNASIO UNIVERSIDAD MODELO)",
        "PRUEBA REAL DE CARRERA SIN CABLES EN DUELA CON TELEMETRÍA BLE EN iPHONE",
        "Corredor instrumentado con los 4 módulos KNTX en batería ejecutando sesión real de 1.02 km (5:56 min) y pruebas de salto vertical en cancha",
        y_top=0.970, step=0.028
    )

    frames = [
        (os.path.join(FIELD_DIR, "01_gimnasio_zancada_sagital.png"),   "t = 29 s · ZANCADA SAGITAL",
         "Apoyo/vuelo con BLE en iPhone en mano", 0.50),
        (os.path.join(FIELD_DIR, "02_gimnasio_estacion_monitoreo.png"), "t = 60 s · MONITOREO EN CANCHA",
         "Cancha Deportes Modelo con supervisión en vivo", 0.08),
        (os.path.join(FIELD_DIR, "03_gimnasio_cancha_modelo.png"),     "t = 62 s · CORRIDA CONTINUA",
         "Cancha completa sin pérdida de enlace", 0.55),
    ]

    margin_x = 0.022
    gap = 0.014
    card_w = (1.0 - 2 * margin_x - 2 * gap) / 3.0
    card_y = 0.165
    card_h = 0.675

    for idx, (fpath, hdr, desc, xb) in enumerate(frames):
        x0 = margin_x + idx * (card_w + gap)
        fig.add_artist(patches.FancyBboxPatch(
            (x0, card_y), card_w, card_h,
            boxstyle="round,pad=0.002,rounding_size=0.008",
            facecolor=TARJETA, edgecolor=BORDE, linewidth=1.1,
            transform=fig.transFigure, zorder=1
        ))
        fig.add_artist(patches.Rectangle(
            (x0, card_y + card_h - 0.042), card_w, 0.042,
            facecolor=PET_OSC if idx != 1 else PETROLEO, edgecolor="none",
            transform=fig.transFigure, zorder=2
        ))
        fig.text(x0 + 0.010, card_y + card_h - 0.021, hdr,
                 fontname=FONT_MONO, fontsize=8.0, fontweight="bold", color=WHITE, va="center", zorder=3)

        ax_w, ax_h = card_w - 0.016, card_h - 0.105
        ax = fig.add_axes([x0 + 0.008, card_y + 0.054, ax_w, ax_h], zorder=5)
        arr = crop_cover(fpath, (ax_w * fig_w) / (ax_h * fig_h), x_bias=xb)
        ax.imshow(arr)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor(BORDE)
            sp.set_linewidth(0.8)

        fig.text(x0 + card_w / 2, card_y + 0.027, desc,
                 fontname=FONT_SANS, fontsize=8.1, color=TINTA, ha="center", va="center", zorder=3)

    fig.add_artist(patches.FancyBboxPatch(
        (0.022, 0.024), 0.956, 0.115,
        boxstyle="round,pad=0.002,rounding_size=0.008",
        facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure
    ))
    kpis = [
        ("1.02 km", "DISTANCIA REAL"),
        ("5:51 /km", "RITMO MEDIO"),
        ("5:56 min", "DURACIÓN SESIÓN"),
        ("57 / 100", "ÍNDICE TÉCNICA"),
        ("46 cm", "SALTO BÁSQUET (3x)"),
        ("63.2 s", "VIDEO CONTINUO"),
    ]
    kw = 0.956 / len(kpis)
    for i, (val, lbl) in enumerate(kpis):
        kx = 0.022 + i * kw + kw / 2
        if i > 0:
            fig.add_artist(patches.Rectangle((0.022 + i * kw, 0.042), 0.0012, 0.078, facecolor=TRAZO, alpha=0.45, transform=fig.transFigure))
        fig.text(kx, 0.098, val, fontname=FONT_DISPLAY, fontsize=18.5, fontweight="bold", color=WHITE, ha="center", va="center")
        fig.text(kx, 0.050, lbl, fontname=FONT_MONO, fontsize=7.2, color=NIEBLA, ha="center", va="center")

    out = os.path.join(OUT_DIR, "fig_pc5_12_prueba_campo_gimnasio.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 13: CORTE TRANSVERSAL Y ARQUITECTURA MECÁNICA (FORMATO GRANDE)
# ============================================================================
def gen_fig13_corte_mecanico():
    fig = plt.figure(figsize=(11.2, 7.2), dpi=300)
    draw_header(
        fig,
        "FIGURA 2.3 · DISEÑO MECÁNICO DE ENSAMBLE Y SECCIÓN TRANSVERSAL (PETG FDM · SOLIDWORKS)",
        "ARQUITECTURA DE CARCASA EN DOS PIEZAS: CUNA ERGONÓMICA + TAPA ENVOLVENTE",
        "Ensamble vertical sin ranuras laterales abiertas: collarín para interruptor KCD1, acceso USB-C al ras, aislamiento de LiPo y paso oculto para banda de 25 mm",
        y_top=0.970, step=0.028
    )

    ax1 = fig.add_axes([0.028, 0.085, 0.51, 0.755])
    ax1.set_facecolor(TARJETA)
    ax1.set_xlim(0, 100)
    ax1.set_ylim(0, 74)
    ax1.set_xticks([]); ax1.set_yticks([])
    for sp in ax1.spines.values():
        sp.set_edgecolor(BORDE)
        sp.set_linewidth(1.1)

    ax1.text(3, 69.5, "A · SECCIÓN TRANSVERSAL DE ENSAMBLE (SATÉLITE 56.8 × 54.8 mm)", fontname=FONT_MONO, fontsize=8.4, fontweight="bold", color=PET_OSC)

    ax1.add_patch(patches.FancyBboxPatch((12, 10), 72, 11, boxstyle="round,pad=0.3,rounding_size=2.0", facecolor=PET_OSC, edgecolor=TINTA, lw=1.0))
    ax1.text(48, 15.5, "BASE CUNA PETG (pared 2.0 mm · ranuras banda 25 mm)", fontname=FONT_MONO, fontsize=7.4, fontweight="bold", color=WHITE, ha="center", va="center")

    ax1.add_patch(patches.Rectangle((15, 7.2), 66, 2.5, facecolor=TRAZO, edgecolor=PET_OSC, lw=0.7))
    ax1.text(48, 4.0, "Almohadilla EVA antideslizante (2 mm) + banda elástica Velcro", fontname=FONT_SANS, fontsize=7.8, color=GRIS, ha="center")

    ax1.add_patch(patches.FancyBboxPatch((17, 21.5), 62, 8.2, boxstyle="round,pad=0.2,rounding_size=1.0", facecolor="#C8D6D8", edgecolor=PETROLEO, lw=1.0))
    ax1.text(48, 25.6, "Batería LiPo 3.7 V 400 mAh (aislamiento silicón en fondo)", fontname=FONT_SANS, fontsize=7.8, fontweight="bold", color=PET_OSC, ha="center", va="center")

    ax1.add_patch(patches.Rectangle((15, 30.2), 66, 2.3, facecolor="#E6D6AE", edgecolor="#9B8654", lw=0.9))
    ax1.text(83, 31.3, "FR4", fontname=FONT_MONO, fontsize=7.2, fontweight="bold", color=OCRE, va="center")

    ax1.add_patch(patches.FancyBboxPatch((17, 32.8), 31, 9.5, boxstyle="round,pad=0.2,rounding_size=0.8", facecolor="#1F2D3A", edgecolor=TINTA, lw=0.8))
    ax1.text(32.5, 37.5, "ESP32-C3 + IMU\n(SPI 3 MHz)", fontname=FONT_MONO, fontsize=7.2, fontweight="bold", color=WHITE, ha="center", va="center")

    ax1.add_patch(patches.FancyBboxPatch((52, 32.8), 26, 9.5, boxstyle="round,pad=0.2,rounding_size=0.8", facecolor=PETROLEO, edgecolor=TINTA, lw=0.8))
    ax1.text(65, 37.5, "HW-373\n(TP4056/DW01A)", fontname=FONT_MONO, fontsize=7.0, fontweight="bold", color=WHITE, ha="center", va="center")

    ax1.add_patch(patches.Rectangle((78, 35.0), 5.5, 5.2, facecolor="#D6DFE2", edgecolor=TINTA, lw=0.9))
    ax1.text(85.5, 37.6, "USB-C\n(al ras)", fontname=FONT_MONO, fontsize=7.0, fontweight="bold", color=PET_OSC, va="center")

    ax1.add_patch(patches.Rectangle((26, 42.5), 14, 9.5, facecolor="#22252A", edgecolor=TINTA, lw=0.9))
    ax1.add_patch(patches.Polygon([[27, 52.0], [39, 52.0], [37.5, 55.2], [29.5, 53.5]], facecolor="#3B4248", edgecolor=TINTA, lw=0.8))
    ax1.text(33, 47.0, "KCD1", fontname=FONT_MONO, fontsize=7.2, fontweight="bold", color=WHITE, ha="center", va="center")

    ax1.add_patch(patches.FancyBboxPatch((12, 47.5), 11.5, 13.5, boxstyle="round,pad=0.2,rounding_size=1.5", facecolor="#263238", edgecolor=TINTA, lw=1.0))
    ax1.add_patch(patches.FancyBboxPatch((42.5, 47.5), 41.5, 13.5, boxstyle="round,pad=0.2,rounding_size=1.5", facecolor="#263238", edgecolor=TINTA, lw=1.0))
    ax1.text(63.2, 54.3, "TAPA SUPERIOR ENVOLVENTE\n(PETG 2.0 mm · baja verticalmente)", fontname=FONT_MONO, fontsize=7.4, fontweight="bold", color=WHITE, ha="center", va="center")

    ax1.annotate("", xy=(17.8, 43.2), xytext=(17.8, 46.8), arrowprops=dict(arrowstyle="->", color=ARCILLA, lw=1.8))
    ax1.annotate("", xy=(63.2, 43.2), xytext=(63.2, 46.8), arrowprops=dict(arrowstyle="->", color=ARCILLA, lw=1.8))

    ax1.annotate("Ventana KCD1\n21.6 × 15.6 mm", xy=(33, 56.0), xytext=(33, 64.0),
                 ha="center", va="center", fontname=FONT_MONO, fontsize=7.3, fontweight="bold", color=PET_OSC,
                 bbox=dict(boxstyle="round,pad=0.3", facecolor=NIEBLA, edgecolor=PETROLEO, lw=0.9),
                 arrowprops=dict(arrowstyle="->", color=PETROLEO, lw=1.1))

    ax1.annotate("", xy=(8.2, 10), xytext=(8.2, 61), arrowprops=dict(arrowstyle="<->", color=PETROLEO, lw=1.2))
    ax1.text(4.0, 35.5, "31.5 mm\n(ensamble)", fontname=FONT_MONO, fontsize=7.0, fontweight="bold", color=PETROLEO, ha="center", va="center", rotation=90)

    ax2 = fig.add_axes([0.556, 0.425, 0.420, 0.415])
    ax2.set_facecolor(TARJETA)
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 62)
    ax2.set_xticks([]); ax2.set_yticks([])
    for sp in ax2.spines.values():
        sp.set_edgecolor(BORDE)
        sp.set_linewidth(1.1)

    ax2.text(3.5, 56.5, "B · DISTRIBUCIÓN EN PLANTA (SATÉLITE / GATEWAY)", fontname=FONT_MONO, fontsize=8.0, fontweight="bold", color=PET_OSC)

    ax2.add_patch(patches.FancyBboxPatch((12, 12), 74, 38, boxstyle="round,pad=0.3,rounding_size=2.5", facecolor="#EFECE4", edgecolor=PET_OSC, lw=1.5))
    ax2.add_patch(patches.FancyBboxPatch((17, 20), 21, 16, boxstyle="round,pad=0.2,rounding_size=1.0", facecolor="#1F2933", edgecolor=TINTA, lw=0.9))
    ax2.text(27.5, 28, "KCD1\nI / O", fontname=FONT_MONO, fontsize=7.8, fontweight="bold", color=WHITE, ha="center", va="center")
    ax2.add_patch(patches.FancyBboxPatch((42, 16), 21, 30, boxstyle="round,pad=0.2,rounding_size=1.0", facecolor=PET_OSC, edgecolor=TINTA, lw=0.9))
    ax2.text(52.5, 31, "ESP32\n+\nIMU", fontname=FONT_MONO, fontsize=7.8, fontweight="bold", color=WHITE, ha="center", va="center")
    ax2.add_patch(patches.FancyBboxPatch((67, 22), 14, 18, boxstyle="round,pad=0.2,rounding_size=1.0", facecolor=PETROLEO, edgecolor=TINTA, lw=0.9))
    ax2.text(74, 31, "HW\n373", fontname=FONT_MONO, fontsize=7.4, fontweight="bold", color=WHITE, ha="center", va="center")
    ax2.add_patch(patches.Rectangle((81, 27), 5.5, 8, facecolor="#D6DFE2", edgecolor=TINTA, lw=0.9))
    ax2.text(92.5, 31, "USB-C", fontname=FONT_MONO, fontsize=7.2, fontweight="bold", color=PET_OSC, ha="center", va="center")

    for (hx, hy) in [(14.5, 14.5), (83.5, 14.5), (14.5, 47.5), (83.5, 47.5)]:
        ax2.add_patch(patches.Circle((hx, hy), 1.4, facecolor=ARCILLA, edgecolor=TINTA, lw=0.6))

    ax2.annotate("", xy=(12, 6.2), xytext=(86, 6.2), arrowprops=dict(arrowstyle="<->", color=PETROLEO, lw=1.1))
    ax2.text(49, 2.5, "56.8 mm Satélite  |  74.8 mm Gateway S3", fontname=FONT_MONO, fontsize=7.5, fontweight="bold", color=PET_OSC, ha="center")
    ax2.annotate("", xy=(6.5, 12), xytext=(6.5, 50), arrowprops=dict(arrowstyle="<->", color=PETROLEO, lw=1.1))
    ax2.text(3.6, 31, "54.8 / 56.3 mm", fontname=FONT_MONO, fontsize=7.0, fontweight="bold", color=PET_OSC, ha="center", va="center", rotation=90)

    specs_cards = [
        ("SUJECIÓN CORPORAL", "Muslo y tibia: banda elástica 25 mm con Velcro + EVA 2 mm.\nPie: paso directo en agujetas del tenis (cero holgura)."),
        ("SELLO Y PROTECCIÓN", "Collarín superior rodea el switch KCD1 casi al ras,\nreduciendo entrada de sudor y apagados accidentales."),
        ("MANUFACTURA PETG", "Impresión FDM pared 2.0 mm, relleno 20% giroide.\n4 barrenos M2 ocultos desde base; cero piezas sueltas."),
    ]
    sy, sh, sw = 0.085, 0.315, 0.420
    fig.add_artist(patches.FancyBboxPatch(
        (0.556, sy), sw, sh,
        boxstyle="round,pad=0.002,rounding_size=0.008",
        facecolor=TARJETA, edgecolor=BORDE, linewidth=1.1, transform=fig.transFigure
    ))
    fig.add_artist(patches.Rectangle((0.556, sy + sh - 0.042), sw, 0.042, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure))
    fig.text(0.570, sy + sh - 0.021, "C · ESPECIFICACIONES CONSTRUCTIVAS (METROLOGÍA STL)", fontname=FONT_MONO, fontsize=7.9, fontweight="bold", color=WHITE, va="center")

    for i, (st, sb) in enumerate(specs_cards):
        yy = sy + sh - 0.075 - i * 0.084
        fig.add_artist(patches.Rectangle((0.570, yy - 0.042), 0.0045, 0.058, facecolor=TRAZO if i != 1 else ARCILLA, transform=fig.transFigure))
        fig.text(0.582, yy + 0.005, st, fontname=FONT_MONO, fontsize=7.8, fontweight="bold", color=PET_OSC)
        fig.text(0.582, yy - 0.035, sb, fontname=FONT_SANS, fontsize=7.8, color=TINTA, linespacing=1.24)

    fig.text(
        0.50, 0.028,
        "ARCHIVOS CAD VERIFICABLES EN REPOSITORIO: hardware/carcasas/pc5/KNTX_{Gateway_S3,Satelite}_{Base,Tapa}.{SLDPRT,STL}",
        fontname=FONT_MONO, fontsize=7.8, fontweight="bold", color=PETROLEO, ha="center"
    )

    out = os.path.join(OUT_DIR, "fig_pc5_13_corte_mecanico_carcasa.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


if __name__ == "__main__":
    gen_fig10_hardware_real()
    gen_fig11_app_ios_real()
    gen_fig12_campo_gimnasio()
    gen_fig13_corte_mecanico()
    print("ALL 4 LARGE-FORMAT PANELS GENERATED.")
