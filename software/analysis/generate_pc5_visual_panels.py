# -*- coding: utf-8 -*-
"""
Generador de Paneles Visuales y Fotográficos As-Built para Reporte PC5 KNTX.
Identidad Visual Oficial: KNTX Dirección B · Laboratorio Editorial · Paleta Petróleo.
Genera 4 figuras nuevas de 300 DPI a partir de evidencia real:
  - fig_pc5_10_hardware_asbuilt_real.png
  - fig_pc5_11_app_ios_evidencia_real.png
  - fig_pc5_12_prueba_campo_gimnasio.png
  - fig_pc5_13_corte_mecanico_carcasa.png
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

# Cargar fuentes oficiales KNTX si existen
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

# Paleta Oficial KNTX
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
    """Carga imagen respetando EXIF y hace recorte exacto al aspect ratio."""
    im = Image.open(img_path)
    im = ImageOps.exif_transpose(im).convert("RGB")
    w, h = im.size
    cur = w / float(h)
    if cur > target_aspect:
        new_w = int(round(h * target_aspect))
        left = int(round((w - new_w) * x_bias))
        left = max(0, min(left, w - new_w))
        im = im.crop((left, 0, left + new_w, h))
    else:
        new_h = int(round(w / target_aspect))
        top = (h - new_h) // 2
        im = im.crop((0, top, w, top + new_h))
    return np.asarray(im)


def draw_header(fig, kicker, title, subtitle, badge="KNTX · PC5 AS-BUILT"):
    fig.patch.set_facecolor(PAPEL)
    # Línea superior petróleo
    fig.add_artist(patches.Rectangle((0.025, 0.962), 0.95, 0.008, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure))
    fig.text(0.025, 0.935, kicker, fontname=FONT_MONO, fontsize=8.2, fontweight="bold", color=PETROLEO)
    fig.text(0.975, 0.935, badge, fontname=FONT_MONO, fontsize=7.8, color=GRIS, ha="right")
    fig.text(0.025, 0.892, title, fontname=FONT_DISPLAY, fontsize=18.5, fontweight="bold", color=TINTA)
    fig.text(0.025, 0.864, subtitle, fontname=FONT_SANS, fontsize=8.8, color=GRIS)


# ============================================================================
# FIGURA 10: EVIDENCIA FOTOGRÁFICA REAL DE LOS 4 MÓDULOS SOLDADOS AS-BUILT
# ============================================================================
def gen_fig10_hardware_real():
    fig = plt.figure(figsize=(11.2, 8.2), dpi=300)
    draw_header(
        fig,
        "FIGURA 2.4 · INTEGRACIÓN FÍSICA AS-BUILT (FOTOGRAFÍAS REALES DE TALLER)",
        "LOS 4 MÓDULOS SOLDADOS Y PORTÁTILES EN BANDA ELÁSTICA VELCRO",
        "Placas prototipo consolidadas con ESP32-S3/C3, IMUs Bosch en SPI 3 MHz, carga HW-373 (TP4056 + DW01A), LiPo 3.7 V 400 mAh e interruptor físico"
    )

    items = [
        (
            os.path.join(HW_DIR, "00_nodo0_lumbar_gateway_s3.jpg"),
            "NODO 0 · LUMBAR (GATEWAY S3)",
            "ESP32-S3 DevKitC-1 · BMI160 FSPI 3 MHz · HW-373 · Banda 25 mm",
            PET_OSC,
        ),
        (
            os.path.join(HW_DIR, "01_nodo1_tibia_bno085.jpg"),
            "NODO 1 · TIBIA (IMPACTO 9-DOF)",
            "ESP32-C3 SuperMini · GY-BNO085 SPI+INT · LiPo 400 mAh · HW-373",
            PETROLEO,
        ),
        (
            os.path.join(HW_DIR, "02_nodo2_femur_bmi160.jpg"),
            "NODO 2 · FÉMUR (MUSLO LATERAL)",
            "ESP32-C3 SuperMini · Bosch BMI160 SPI · LiPo 400 mAh · Switch KCD1",
            TRAZO,
        ),
        (
            os.path.join(HW_DIR, "03_nodo3_pie_bmi160.jpg"),
            "NODO 3 · PIE (EMPEINE DERECHO)",
            "ESP32-C3 SuperMini · Bosch BMI160 SPI · LiPo 400 mAh · Switch KCD1",
            ARCILLA,
        ),
    ]

    # Posiciones [left, bottom, width, height] para 2x2 tarjetas
    card_w, card_h = 0.462, 0.365
    positions = [
        (0.025, 0.465),
        (0.513, 0.465),
        (0.025, 0.072),
        (0.513, 0.072),
    ]

    for (img_path, label, spec, accent), (cx, cy) in zip(items, positions):
        # Tarjeta contenedora
        card = patches.FancyBboxPatch(
            (cx, cy), card_w, card_h,
            boxstyle="round,pad=0.002,rounding_size=0.008",
            facecolor=TARJETA, edgecolor=BORDE, linewidth=1.1,
            transform=fig.transFigure, zorder=1
        )
        fig.add_artist(card)
        # Barra de acento superior de la tarjeta
        fig.add_artist(patches.Rectangle(
            (cx, cy + card_h - 0.036), card_w, 0.036,
            facecolor=accent, edgecolor="none", transform=fig.transFigure, zorder=2
        ))
        fig.text(cx + 0.012, cy + card_h - 0.023, label,
                 fontname=FONT_MONO, fontsize=8.4, fontweight="bold", color=WHITE, va="center", zorder=3)

        # Imagen recortada al aspect ratio exacto del recuadro físico en pulgadas
        ax_w, ax_h = card_w - 0.020, card_h - 0.090
        ax = fig.add_axes([cx + 0.010, cy + 0.044, ax_w, ax_h], zorder=5)
        arr = crop_cover(img_path, (ax_w * 11.2) / (ax_h * 8.2))
        ax.imshow(arr)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor(BORDE)
            sp.set_linewidth(0.8)

        # Pie de especificaciones
        fig.text(cx + 0.012, cy + 0.019, spec,
                 fontname=FONT_SANS, fontsize=7.6, color=TINTA, va="center", zorder=3)

    # Barra inferior de resumen técnico
    fig.add_artist(patches.Rectangle((0.025, 0.018), 0.95, 0.036, facecolor=NIEBLA, edgecolor=TRAZO, linewidth=0.8, transform=fig.transFigure))
    fig.text(
        0.50, 0.036,
        "SISTEMA AUTÓNOMO EN BATERÍA: 4× LiPo 3.7 V 400 mAh (1.48 Wh) · 4× HW-373 (carga USB-C + corte DW01A) · Peso satélite ~42.3 g · Enlace ESP-NOW 15 dBm + BLE 5.0",
        fontname=FONT_MONO, fontsize=7.2, fontweight="bold", color=PET_OSC, ha="center", va="center"
    )

    out = os.path.join(OUT_DIR, "fig_pc5_10_hardware_asbuilt_real.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 11: EVIDENCIA REAL DE LA APP NATIVA iOS KNTX EN iPHONE (5 PANTALLAS)
# ============================================================================
def gen_fig11_app_ios_real():
    fig = plt.figure(figsize=(11.6, 5.9), dpi=300)
    draw_header(
        fig,
        "FIGURA 2.6 · EVIDENCIA DE SOFTWARE AS-BUILT (CAPTURAS REALES EN iPHONE · SWIFTUI / COREBLUETOOTH)",
        "APLICACIÓN NATIVA iOS KNTX: TELEMETRÍA BLE 5.0 EN VIVO Y SESIONES DE CAMPO",
        "Interfaz Dirección B (Paleta Petróleo) conectada a KNTX_Gateway_S3 con 4/4 sensores activos (~100 Hz) y sesiones reales de carrera (1.02 km) y básquet (46 cm)"
    )

    screens = [
        (os.path.join(APP_DIR, "01_labview_conectado_4nodos.jpg"), "A · LABVIEW BLE", "4/4 nodos (100/99/99/99 Hz)\n34 paq/s · Calibrado OK"),
        (os.path.join(APP_DIR, "02_labview_paquetes_crudos.jpg"),  "B · TRAMA 14 CAMPOS", "Consola CSV BLE cada 30 ms\nMáscara 15 (4/4) · 13 zanc."),
        (os.path.join(APP_DIR, "03_inicio_sesiones_reales.jpg"),   "C · INICIO (SESIONES)", "Carrera 1.02 km (5:51 /km)\nBásquet 46 cm · 3 saltos"),
        (os.path.join(APP_DIR, "04_progreso_carga.jpg"),           "D · PROGRESO CLÍNICO", "Carga semanal + regla >30%\n(Nielsen 2014) · Técnica"),
        (os.path.join(APP_DIR, "05_moments_hitos.jpg"),            "E · MOMENTS (HITOS)", "Hitos de sesión: 1.ª carrera\ncon trazo y 1.ª reta básquet"),
    ]

    n = len(screens)
    margin_x = 0.028
    gap = 0.017
    col_w = (1.0 - 2 * margin_x - (n - 1) * gap) / n
    bezel_bottom = 0.138
    bezel_h = 0.655

    for idx, (path, badge, caption) in enumerate(screens):
        x0 = margin_x + idx * (col_w + gap)
        # Badge superior
        fig.add_artist(patches.FancyBboxPatch(
            (x0, bezel_bottom + bezel_h + 0.015), col_w, 0.034,
            boxstyle="round,pad=0.001,rounding_size=0.006",
            facecolor=PET_OSC if idx < 2 else PETROLEO, edgecolor="none",
            transform=fig.transFigure, zorder=2
        ))
        fig.text(x0 + col_w / 2, bezel_bottom + bezel_h + 0.032, badge,
                 fontname=FONT_MONO, fontsize=6.9, fontweight="bold", color=WHITE, ha="center", va="center", zorder=3)

        # Marco minimalista estilo iPhone
        bezel = patches.FancyBboxPatch(
            (x0 + 0.004, bezel_bottom), col_w - 0.008, bezel_h,
            boxstyle="round,pad=0.003,rounding_size=0.018",
            facecolor="#1A1D1F", edgecolor="#3A4044", linewidth=1.2,
            transform=fig.transFigure, zorder=1
        )
        fig.add_artist(bezel)

        # Pantalla interna respetando relación vertical de iPhone
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        ax = fig.add_axes([x0 + 0.010, bezel_bottom + 0.011, col_w - 0.020, bezel_h - 0.022], zorder=5)
        ax.imshow(np.asarray(im), aspect="auto")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

        # Pie descriptivo debajo del dispositivo
        fig.text(x0 + col_w / 2, 0.088, caption,
                 fontname=FONT_SANS, fontsize=7.2, color=TINTA, ha="center", va="center", linespacing=1.25, zorder=3)

    # Franja inferior técnica
    fig.add_artist(patches.Rectangle((0.028, 0.016), 0.944, 0.028, facecolor=NIEBLA, edgecolor=TRAZO, linewidth=0.7, transform=fig.transFigure))
    fig.text(
        0.50, 0.030,
        "COMPILADO CON XTOOL (SWIFT 6 / iOS 17+) · INSTALADO EN iPHONE REAL · SERVICIO BLE ...def0 / NOTIFY ...def1 / CMD ...def2 · GRABACIÓN CSV EN SEGUNDO PLANO",
        fontname=FONT_MONO, fontsize=6.8, fontweight="bold", color=PET_OSC, ha="center", va="center"
    )

    out = os.path.join(OUT_DIR, "fig_pc5_11_app_ios_evidencia_real.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 12: PRUEBA DE CAMPO REAL EN GIMNASIO UNIVERSIDAD MODELO
# ============================================================================
def gen_fig12_campo_gimnasio():
    fig = plt.figure(figsize=(11.2, 5.6), dpi=300)
    draw_header(
        fig,
        "FIGURA 3.5 · VALIDACIÓN DINÁMICA DE CAMPO (VIDEO CONTINUO 63.2 s · GIMNASIO UNIVERSIDAD MODELO)",
        "PRUEBA REAL DE CARRERA SIN CABLES EN DUELA CON TELEMETRÍA BLE EN iPHONE",
        "Corredor instrumentado con los 4 módulos KNTX en batería ejecutando sesión real de 1.02 km (5:56 min) y pruebas de salto vertical en cancha"
    )

    frames = [
        (
            os.path.join(FIELD_DIR, "01_gimnasio_zancada_sagital.png"),
            "t = 29 s · ZANCADA SAGITAL EN VIVO",
            "Fase de apoyo/vuelo con recepción BLE en iPhone en mano"
        ),
        (
            os.path.join(FIELD_DIR, "02_gimnasio_estacion_monitoreo.png"),
            "t = 60 s · ESTACIÓN DE MONITOREO",
            "Cancha Deportes Modelo con supervisión simultánea en campo"
        ),
        (
            os.path.join(FIELD_DIR, "03_gimnasio_cancha_modelo.png"),
            "t = 62 s · CORRIDA CONTINUA SIN CORTES",
            "Desplazamiento libre en cancha completa sin pérdida de enlace"
        ),
    ]

    margin_x = 0.025
    gap = 0.016
    card_w = (1.0 - 2 * margin_x - 2 * gap) / 3.0
    card_y = 0.165
    card_h = 0.655

    for idx, (fpath, hdr, desc) in enumerate(frames):
        x0 = margin_x + idx * (card_w + gap)
        fig.add_artist(patches.FancyBboxPatch(
            (x0, card_y), card_w, card_h,
            boxstyle="round,pad=0.002,rounding_size=0.008",
            facecolor=TARJETA, edgecolor=BORDE, linewidth=1.0,
            transform=fig.transFigure, zorder=1
        ))
        fig.add_artist(patches.Rectangle(
            (x0, card_y + card_h - 0.045), card_w, 0.045,
            facecolor=PET_OSC if idx != 1 else PETROLEO, edgecolor="none",
            transform=fig.transFigure, zorder=2
        ))
        fig.text(x0 + 0.010, card_y + card_h - 0.0225, hdr,
                 fontname=FONT_MONO, fontsize=7.4, fontweight="bold", color=WHITE, va="center", zorder=3)

        ax_w, ax_h = card_w - 0.016, card_h - 0.128
        ax = fig.add_axes([x0 + 0.008, card_y + 0.072, ax_w, ax_h], zorder=5)
        xb = 0.08 if idx == 1 else (0.55 if idx == 2 else 0.50)
        arr = crop_cover(fpath, (ax_w * 11.2) / (ax_h * 5.6), x_bias=xb)
        ax.imshow(arr)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor(BORDE)
            sp.set_linewidth(0.7)

        fig.text(x0 + card_w / 2, card_y + 0.036, desc,
                 fontname=FONT_SANS, fontsize=7.4, color=TINTA, ha="center", va="center", zorder=3)

    # Cinta inferior KPIs reales registrados en la sesión del 8 de diciembre
    fig.add_artist(patches.FancyBboxPatch(
        (0.025, 0.028), 0.95, 0.112,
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
    kw = 0.95 / len(kpis)
    for i, (val, lbl) in enumerate(kpis):
        kx = 0.025 + i * kw + kw / 2
        if i > 0:
            fig.add_artist(patches.Rectangle((0.025 + i * kw, 0.046), 0.0012, 0.076, facecolor=TRAZO, alpha=0.45, transform=fig.transFigure))
        fig.text(kx, 0.098, val, fontname=FONT_DISPLAY, fontsize=16.5, fontweight="bold", color=WHITE, ha="center", va="center")
        fig.text(kx, 0.052, lbl, fontname=FONT_MONO, fontsize=6.6, color=NIEBLA, ha="center", va="center")

    out = os.path.join(OUT_DIR, "fig_pc5_12_prueba_campo_gimnasio.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 13: CORTE TRANSVERSAL Y ARQUITECTURA MECÁNICA FORMAL DE CARCASA PETG
# ============================================================================
def gen_fig13_corte_mecanico():
    fig = plt.figure(figsize=(11.2, 6.2), dpi=300)
    draw_header(
        fig,
        "FIGURA 2.3 · DISEÑO MECÁNICO DE ENSAMBLE Y SECCIÓN TRANSVERSAL (PETG FDM · SOLIDWORKS)",
        "ARQUITECTURA DE CARCASA EN DOS PIEZAS: CUNA ERGONÓMICA + TAPA ENVOLVENTE",
        "Ensamble vertical sin ranuras laterales abiertas: collarín para interruptor KCD1, acceso USB-C al ras, aislamiento de LiPo y paso oculto para banda de 25 mm"
    )

    # Panel Izquierdo: Corte Transversal (Sección A-A)
    ax1 = fig.add_axes([0.035, 0.10, 0.50, 0.72])
    ax1.set_facecolor(TARJETA)
    ax1.set_xlim(0, 100)
    ax1.set_ylim(0, 74)
    ax1.set_xticks([]); ax1.set_yticks([])
    for sp in ax1.spines.values():
        sp.set_edgecolor(BORDE)
        sp.set_linewidth(1.1)

    ax1.text(3, 69.5, "A · SECCIÓN TRANSVERSAL DE ENSAMBLE (SATÉLITE 56.8 × 54.8 mm)", fontname=FONT_MONO, fontsize=7.8, fontweight="bold", color=PET_OSC)

    # Base ergonómica inferior (PETG)
    ax1.add_patch(patches.FancyBboxPatch((12, 10), 72, 11, boxstyle="round,pad=0.3,rounding_size=2.0", facecolor=PET_OSC, edgecolor=TINTA, lw=1.0))
    ax1.text(48, 15.5, "BASE CUNA PETG (pared 2.0 mm · ranuras banda 25 mm)", fontname=FONT_MONO, fontsize=6.8, fontweight="bold", color=WHITE, ha="center", va="center")

    # Almohadilla EVA inferior (contacto piel)
    ax1.add_patch(patches.Rectangle((15, 7.2), 66, 2.5, facecolor=TRAZO, edgecolor=PET_OSC, lw=0.7))
    ax1.text(48, 4.2, "Almohadilla EVA antideslizante (2 mm) + banda elástica Velcro", fontname=FONT_SANS, fontsize=7.0, color=GRIS, ha="center")

    # Batería LiPo + silicón aislante
    ax1.add_patch(patches.FancyBboxPatch((17, 21.5), 62, 8.2, boxstyle="round,pad=0.2,rounding_size=1.0", facecolor="#C8D6D8", edgecolor=PETROLEO, lw=1.0))
    ax1.text(48, 25.6, "Batería LiPo 3.7 V 400 mAh (aislamiento silicón en fondo)", fontname=FONT_SANS, fontsize=7.1, fontweight="bold", color=PET_OSC, ha="center", va="center")

    # Placa FR4 soldada
    ax1.add_patch(patches.Rectangle((15, 30.2), 66, 2.3, facecolor="#E6D6AE", edgecolor="#9B8654", lw=0.9))
    ax1.text(83, 31.3, "FR4", fontname=FONT_MONO, fontsize=6.6, fontweight="bold", color=OCRE, va="center")

    # Componentes sobre FR4: ESP32-C3 + IMU (izq) y HW-373 + USB-C (der)
    ax1.add_patch(patches.FancyBboxPatch((17, 32.8), 31, 9.5, boxstyle="round,pad=0.2,rounding_size=0.8", facecolor="#1F2D3A", edgecolor=TINTA, lw=0.8))
    ax1.text(32.5, 37.5, "ESP32-C3 + IMU\n(SPI 3 MHz)", fontname=FONT_MONO, fontsize=6.6, fontweight="bold", color=WHITE, ha="center", va="center")

    ax1.add_patch(patches.FancyBboxPatch((52, 32.8), 26, 9.5, boxstyle="round,pad=0.2,rounding_size=0.8", facecolor=PETROLEO, edgecolor=TINTA, lw=0.8))
    ax1.text(65, 37.5, "HW-373\n(TP4056/DW01A)", fontname=FONT_MONO, fontsize=6.4, fontweight="bold", color=WHITE, ha="center", va="center")

    # Puerto USB-C al ras derecho
    ax1.add_patch(patches.Rectangle((78, 35.0), 5.5, 5.2, facecolor="#D6DFE2", edgecolor=TINTA, lw=0.9))
    ax1.text(85.5, 37.6, "USB-C\n(al ras)", fontname=FONT_MONO, fontsize=6.4, fontweight="bold", color=PET_OSC, va="center")

    # Switch KCD1 sobresaliendo hacia ventana superior
    ax1.add_patch(patches.Rectangle((26, 42.5), 14, 9.5, facecolor="#22252A", edgecolor=TINTA, lw=0.9))
    ax1.add_patch(patches.Polygon([[27, 52.0], [39, 52.0], [37.5, 55.2], [29.5, 53.5]], facecolor="#3B4248", edgecolor=TINTA, lw=0.8))
    ax1.text(33, 47.0, "KCD1", fontname=FONT_MONO, fontsize=6.5, fontweight="bold", color=WHITE, ha="center", va="center")

    # Tapa superior envolvente (descenso vertical en 2 bloques rodeando ventana KCD1)
    ax1.add_patch(patches.FancyBboxPatch((12, 47.5), 11.5, 13.5, boxstyle="round,pad=0.2,rounding_size=1.5", facecolor="#263238", edgecolor=TINTA, lw=1.0))
    ax1.add_patch(patches.FancyBboxPatch((42.5, 47.5), 41.5, 13.5, boxstyle="round,pad=0.2,rounding_size=1.5", facecolor="#263238", edgecolor=TINTA, lw=1.0))
    ax1.text(63.2, 54.3, "TAPA SUPERIOR ENVOLVENTE\n(PETG 2.0 mm · baja verticalmente)", fontname=FONT_MONO, fontsize=6.8, fontweight="bold", color=WHITE, ha="center", va="center")

    # Flechas de inserción vertical
    ax1.annotate("", xy=(17.8, 43.2), xytext=(17.8, 46.8), arrowprops=dict(arrowstyle="->", color=ARCILLA, lw=1.5))
    ax1.annotate("", xy=(63.2, 43.2), xytext=(63.2, 46.8), arrowprops=dict(arrowstyle="->", color=ARCILLA, lw=1.5))

    # Cota ventana KCD1
    ax1.annotate("Ventana KCD1\n21.6 × 15.6 mm", xy=(33, 56.0), xytext=(33, 64.0),
                 ha="center", va="center", fontname=FONT_MONO, fontsize=6.6, fontweight="bold", color=PET_OSC,
                 bbox=dict(boxstyle="round,pad=0.3", facecolor=NIEBLA, edgecolor=PETROLEO, lw=0.8),
                 arrowprops=dict(arrowstyle="->", color=PETROLEO, lw=1.0))

    # Cota altura total izquierda
    ax1.annotate("", xy=(8.2, 10), xytext=(8.2, 61), arrowprops=dict(arrowstyle="<->", color=PETROLEO, lw=1.1))
    ax1.text(4.2, 35.5, "31.5 mm\n(ensamble)", fontname=FONT_MONO, fontsize=6.4, fontweight="bold", color=PETROLEO, ha="center", va="center", rotation=90)

    # Panel Derecho: Vista en Planta + Matriz de Especificaciones Mecánicas
    ax2 = fig.add_axes([0.555, 0.42, 0.415, 0.40])
    ax2.set_facecolor(TARJETA)
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 62)
    ax2.set_xticks([]); ax2.set_yticks([])
    for sp in ax2.spines.values():
        sp.set_edgecolor(BORDE)
        sp.set_linewidth(1.1)

    ax2.text(3.5, 56.5, "B · DISTRIBUCIÓN EN PLANTA (SATÉLITE / GATEWAY)", fontname=FONT_MONO, fontsize=7.6, fontweight="bold", color=PET_OSC)

    # Contorno exterior carcasa
    ax2.add_patch(patches.FancyBboxPatch((12, 12), 74, 38, boxstyle="round,pad=0.3,rounding_size=2.5", facecolor="#EFECE4", edgecolor=PET_OSC, lw=1.4))
    # Bloque switch KCD1
    ax2.add_patch(patches.FancyBboxPatch((17, 20), 21, 16, boxstyle="round,pad=0.2,rounding_size=1.0", facecolor="#1F2933", edgecolor=TINTA, lw=0.9))
    ax2.text(27.5, 28, "KCD1\nI / O", fontname=FONT_MONO, fontsize=7.2, fontweight="bold", color=WHITE, ha="center", va="center")
    # Bloque MCU + IMU
    ax2.add_patch(patches.FancyBboxPatch((42, 16), 21, 30, boxstyle="round,pad=0.2,rounding_size=1.0", facecolor=PET_OSC, edgecolor=TINTA, lw=0.9))
    ax2.text(52.5, 31, "ESP32\n+\nIMU", fontname=FONT_MONO, fontsize=7.2, fontweight="bold", color=WHITE, ha="center", va="center")
    # Bloque HW-373 + USB-C
    ax2.add_patch(patches.FancyBboxPatch((67, 22), 14, 18, boxstyle="round,pad=0.2,rounding_size=1.0", facecolor=PETROLEO, edgecolor=TINTA, lw=0.9))
    ax2.text(74, 31, "HW\n373", fontname=FONT_MONO, fontsize=6.8, fontweight="bold", color=WHITE, ha="center", va="center")
    ax2.add_patch(patches.Rectangle((81, 27), 5.5, 8, facecolor="#D6DFE2", edgecolor=TINTA, lw=0.9))
    ax2.text(92, 31, "USB-C", fontname=FONT_MONO, fontsize=6.6, fontweight="bold", color=PET_OSC, ha="center", va="center")

    # 4 orificios M2 en esquinas
    for (hx, hy) in [(14.5, 14.5), (83.5, 14.5), (14.5, 47.5), (83.5, 47.5)]:
        ax2.add_patch(patches.Circle((hx, hy), 1.3, facecolor=ARCILLA, edgecolor=TINTA, lw=0.6))

    # Cotas exteriores
    ax2.annotate("", xy=(12, 6.2), xytext=(86, 6.2), arrowprops=dict(arrowstyle="<->", color=PETROLEO, lw=1.0))
    ax2.text(49, 2.8, "56.8 mm Satélite  |  74.8 mm Gateway S3", fontname=FONT_MONO, fontsize=6.9, fontweight="bold", color=PET_OSC, ha="center")
    ax2.annotate("", xy=(6.5, 12), xytext=(6.5, 50), arrowprops=dict(arrowstyle="<->", color=PETROLEO, lw=1.0))
    ax2.text(3.8, 31, "54.8 / 56.3 mm", fontname=FONT_MONO, fontsize=6.4, fontweight="bold", color=PET_OSC, ha="center", va="center", rotation=90)

    # Panel Derecho Inferior: 3 Tarjetas de Ingeniería Mecánica
    specs_cards = [
        ("SUJECIÓN CORPORAL", "Muslo y tibia: banda elástica 25 mm con Velcro + EVA 2 mm.\nPie: paso directo en agujetas del tenis (cero holgura)."),
        ("SELLO Y PROTECCIÓN", "Collarín superior rodea el switch KCD1 casi al ras,\nreduciendo entrada de sudor y apagados accidentales."),
        ("MANUFACTURA PETG", "Impresión FDM pared 2.0 mm, relleno 20% giroide.\n4 barrenos M2 ocultos desde base; cero piezas sueltas."),
    ]
    sy = 0.10
    sh = 0.295
    sw = 0.415
    fig.add_artist(patches.FancyBboxPatch(
        (0.555, sy), sw, sh,
        boxstyle="round,pad=0.002,rounding_size=0.008",
        facecolor=TARJETA, edgecolor=BORDE, linewidth=1.1, transform=fig.transFigure
    ))
    fig.add_artist(patches.Rectangle((0.555, sy + sh - 0.042), sw, 0.042, facecolor=PET_OSC, edgecolor="none", transform=fig.transFigure))
    fig.text(0.568, sy + sh - 0.021, "C · ESPECIFICACIONES CONSTRUCTIVAS (METROLOGÍA STL)", fontname=FONT_MONO, fontsize=7.4, fontweight="bold", color=WHITE, va="center")

    for i, (st, sb) in enumerate(specs_cards):
        yy = sy + sh - 0.072 - i * 0.080
        fig.add_artist(patches.Rectangle((0.568, yy - 0.040), 0.004, 0.056, facecolor=TRAZO if i != 1 else ARCILLA, transform=fig.transFigure))
        fig.text(0.579, yy + 0.006, st, fontname=FONT_MONO, fontsize=7.2, fontweight="bold", color=PET_OSC)
        fig.text(0.579, yy - 0.032, sb, fontname=FONT_SANS, fontsize=7.1, color=TINTA, linespacing=1.22)

    # Pie general
    fig.text(
        0.50, 0.032,
        "ARCHIVOS CAD VERIFICABLES EN REPOSITORIO: hardware/carcasas/pc5/KNTX_{Gateway_S3,Satelite}_{Base,Tapa}.{SLDPRT,STL}",
        fontname=FONT_MONO, fontsize=7.2, fontweight="bold", color=PETROLEO, ha="center"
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
    print("ALL 4 VISUAL PANELS GENERATED.")
