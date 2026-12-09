#!/usr/bin/env python3
"""
generate_pc5_figures.py
Genera todas las figuras científicas, diagramas As-Built y gráficas de gestión
para el Reporte Técnico PC5 del Proyecto KNTX usando estrictamente:
  - Identidad visual oficial KNTX (Dirección B · Laboratorio Editorial · Paleta Petróleo)
  - Datos experimentales 100% reales (.CSV de docs/evidencias/) y renders reales SolidWorks (.PNG/.STL)
  - Tipografías oficiales Barlow Condensed e IBM Plex Mono (licencia OFL)
"""

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib import font_manager
from PIL import Image

REPO_ROOT = r"c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU"
EVID_DIR = os.path.join(REPO_ROOT, "docs", "evidencias")
OUT_DIR = os.path.join(EVID_DIR, "pc5_figuras")
FONT_DIR = r"C:\KNTX\KNTX\.build\debug\KNTX_KNTX.bundle\Fonts"
os.makedirs(OUT_DIR, exist_ok=True)

# Registrar tipografías oficiales de la marca KNTX si existen
if os.path.isdir(FONT_DIR):
    for fn in os.listdir(FONT_DIR):
        if fn.lower().endswith(".ttf"):
            font_manager.fontManager.addfont(os.path.join(FONT_DIR, fn))

# Paleta Oficial KNTX (Theme.swift — Dirección B · Laboratorio Editorial)
KX_PAPEL      = "#F1EFEA"
KX_TARJETA    = "#F8F7F3"
KX_TINTA      = "#111111"
KX_GRIS       = "#555555"
KX_GRIS_CLARO = "#D9D5CC"
KX_PETROLEO   = "#0F4C5C"
KX_PET_OSC    = "#0A3742"
KX_TRAZO      = "#5E9C9A"
KX_TRAZO_FOTO = "#8FD0C8"
KX_NIEBLA     = "#CFE1DC"
KX_OCRE       = "#A87A12"
KX_ARCILLA    = "#C4561E"
KX_ROJO       = "#A3241B"

plt.rcParams.update({
    "figure.facecolor": KX_PAPEL,
    "axes.facecolor": KX_TARJETA,
    "axes.edgecolor": KX_GRIS_CLARO,
    "axes.labelcolor": KX_TINTA,
    "axes.titlecolor": KX_PET_OSC,
    "xtick.color": KX_GRIS,
    "ytick.color": KX_GRIS,
    "text.color": KX_TINTA,
    "grid.color": KX_GRIS_CLARO,
    "grid.linestyle": "--",
    "grid.linewidth": 0.65,
    "grid.alpha": 0.85,
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "axes.spines.top": False,
    "axes.spines.right": False,
})

FONT_TITLE = {"fontname": "Barlow Condensed", "fontweight": "bold"} if any(
    f.name == "Barlow Condensed" for f in font_manager.fontManager.ttflist
) else {"fontweight": "bold"}

FONT_MONO = {"fontname": "IBM Plex Mono"} if any(
    f.name == "IBM Plex Mono" for f in font_manager.fontManager.ttflist
) else {"fontfamily": "monospace"}


def style_axes(ax, title="", xlabel="", ylabel=""):
    ax.set_facecolor(KX_TARJETA)
    ax.grid(True, which="major", linestyle="--", linewidth=0.6, color=KX_GRIS_CLARO, alpha=0.9)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(KX_GRIS)
        ax.spines[sp].set_linewidth(0.9)
    if title:
        ax.set_title(title, loc="left", fontsize=12.5, color=KX_PET_OSC, pad=9, **FONT_TITLE)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9.2, color=KX_GRIS, labelpad=5)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9.2, color=KX_GRIS, labelpad=5)
    ax.tick_params(labelsize=8.5, colors=KX_GRIS)


def add_kntx_header(fig, kicker, title, subtitle=""):
    fig.patch.set_facecolor(KX_PAPEL)
    # Franja superior fina color Petróleo
    line = patches.Rectangle((0.03, 0.965), 0.94, 0.008, transform=fig.transFigure,
                             facecolor=KX_PETROLEO, edgecolor="none")
    fig.patches.append(line)
    fig.text(0.03, 0.935, kicker.upper(), fontsize=8.5, color=KX_PETROLEO, fontweight="bold", **FONT_MONO)
    fig.text(0.97, 0.935, "KNTX · PC5 AS-BUILT", fontsize=8.2, color=KX_GRIS, ha="right", **FONT_MONO)
    fig.text(0.03, 0.892, title, fontsize=17.5, color=KX_TINTA, **FONT_TITLE)
    if subtitle:
        fig.text(0.03, 0.860, subtitle, fontsize=9.2, color=KX_GRIS)


def quat_to_yaw_deg(w, x, y, z):
    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    return np.degrees(np.unwrap(np.arctan2(siny_cosp, cosy_cosp)))


# ============================================================================
# FIGURA 1: ARQUITECTURA INTEGRAL AS-BUILT PC5 (4 NODOS + DUAL-CORE + iOS BLE)
# ============================================================================
def make_fig01_arquitectura():
    fig, ax = plt.subplots(figsize=(11.5, 6.6), dpi=300)
    add_kntx_header(
        fig,
        "FIGURA 2.1 · ARQUITECTURA INTEGRAL AS-BUILT",
        "SISTEMA WEARABLE KNTX (4 NODOS SPI 3 MHz · ESP-NOW · DUAL-CORE S3 · BLE 5.0 iOS)",
        "Arquitectura híbrida consolidada en PC5: 3 satélites ESP32-C3 + Gateway Dual-Core ESP32-S3 (80 MHz) + App nativa SwiftUI"
    )
    ax.set_position([0.02, 0.04, 0.96, 0.79])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 66)
    ax.axis("off")
    ax.set_facecolor(KX_PAPEL)

    def box(x, y, w, h, title, lines, fc=KX_TARJETA, ec=KX_PETROLEO, hdr_c=KX_PETROLEO, lw=1.3, title_c="#FFFFFF"):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.1",
                           facecolor=fc, edgecolor=ec, linewidth=lw)
        ax.add_patch(p)
        hdr_h = 3.9
        hp = FancyBboxPatch((x, y + h - hdr_h), w, hdr_h, boxstyle="round,pad=0.3,rounding_size=0.9",
                            facecolor=hdr_c, edgecolor=ec, linewidth=0.8)
        ax.add_patch(hp)
        ax.text(x + 1.0, y + h - hdr_h / 2 - 0.05, title, fontsize=8.5, color=title_c,
                va="center", ha="left", fontweight="bold", **FONT_MONO)
        avail = h - hdr_h - 1.4
        step = min(2.45, avail / max(len(lines), 1))
        yy = y + h - hdr_h - 1.15
        for ln in lines:
            ax.text(x + 1.0, yy, ln, fontsize=7.6, color=KX_TINTA, va="top", ha="left")
            yy -= step

    # Columna 1: 3 Satélites
    box(1.5, 44.5, 27.5, 18.0, "NODO 1 · TIBIA (DER.)", [
        "MCU: ESP32-C3 SuperMini (RISC-V)",
        "IMU: Bosch BNO085 · SPI 3 MHz",
        "Pines: SCK4 MISO5 MOSI6 CS7 INT2",
        "Fusión: SH-2 6-DOF (sin mag) 100 Hz",
        "Energía: LiPo 3.7V + HW-373 (DW01A)"
    ], hdr_c=KX_PET_OSC)

    box(1.5, 23.0, 27.5, 18.0, "NODO 2 · FÉMUR (DER.)", [
        "MCU: ESP32-C3 SuperMini (RISC-V)",
        "IMU: Bosch BMI160 · SPI 3 MHz",
        "Pines: SCK4 MISO5 MOSI6 CS7",
        "Fusión: Madgwick adaptativo 100 Hz",
        "Auto-recuperación SPI + 15 dBm TX"
    ], hdr_c=KX_PETROLEO)

    box(1.5, 1.5, 27.5, 18.0, "NODO 3 · PIE (EMPEINE)", [
        "MCU: ESP32-C3 SuperMini (RISC-V)",
        "IMU: Bosch BMI160 · SPI 3 MHz",
        "Pines: SCK4 MISO5 MOSI6 CS7",
        "Fusión: Madgwick adaptativo 100 Hz",
        "Calibración remota en cuerpo ('c')"
    ], hdr_c=KX_TRAZO, title_c="#FFFFFF")

    # Columna 2: Gateway ESP32-S3 Dual-Core (contenedor grande)
    gw_outer = FancyBboxPatch((36.5, 2.0), 34.0, 60.5, boxstyle="round,pad=0.4,rounding_size=1.4",
                              facecolor="#E8EFECE0", edgecolor=KX_PET_OSC, linewidth=1.8)
    ax.add_patch(gw_outer)
    gw_hdr = FancyBboxPatch((36.5, 57.2), 34.0, 5.3, boxstyle="round,pad=0.4,rounding_size=1.0",
                            facecolor=KX_PET_OSC, edgecolor=KX_PET_OSC, linewidth=1.0)
    ax.add_patch(gw_hdr)
    ax.text(53.5, 59.85, "NODO 0 · GATEWAY LUMBAR ESP32-S3 (80 MHz)", fontsize=9.0,
            color="#FFFFFF", ha="center", va="center", fontweight="bold", **FONT_MONO)

    # Core 0
    box(38.2, 37.0, 30.6, 17.8, "NÚCLEO 0 · RADIO Y BLE (BTC)", [
        "• ESP-NOW Ch.1 (MAC E0:72:A1:F4:EB:D8)",
        "• g_rxQueue (1,000 slots · 0 overflows)",
        "• taskSyncBroadcast SNTP cada 1,000 ms",
        "• Detector pasos unilateral 100 Hz (720/520 ms)",
        "• taskBleTxAndWatchdog (+3 dBm, 25 Hz)"
    ], fc=KX_TARJETA, ec=KX_PETROLEO, hdr_c=KX_PETROLEO)

    # Core 1
    box(38.2, 16.5, 30.6, 17.5, "NÚCLEO 1 · IMU Y CINEMÁTICA 100 Hz", [
        "• Bosch BMI160 Lumbar (FSPI 3 MHz: 106 µs)",
        "• Failsafe con signo int32_t (500 ms)",
        "• Cinemática Seel 2014 (inmune a deriva yaw)",
        "• Ángulos: Rodilla, Tobillo, Cadera, Pelvis",
        "• Mailbox xQueueOverwrite(1) → Núcleo 0"
    ], fc=KX_TARJETA, ec=KX_TRAZO, hdr_c=KX_TRAZO)

    # Energía / USB Gateway
    box(38.2, 3.5, 30.6, 10.6, "ENERGÍA Y DIAGNÓSTICO", [
        "• LiPo 3.7 V + HW-373 (DW01A/FS8205A) + Switch",
        "• USB CH343 921,600 bps (CSV RF-08 12 cols)"
    ], fc=KX_PAPEL, ec=KX_GRIS, hdr_c=KX_GRIS)

    # Columna 3: App iOS KNTX + Herramientas Lab
    box(76.5, 29.0, 22.0, 33.5, "APP NATIVA iOS KNTX", [
        "SwiftUI · CoreBluetooth BLE 5.0",
        "Servicio ...def0 | TX ...def1 | RX ...def2",
        "• EnVivoView: pierna animada,",
        "  cadencia SPM, pisadas, GPS",
        "• Coach de voz + DolorView",
        "• RevelarTrazoView (ciclo 40 pts)",
        "• Grabadora.swift → CSV en iPhone",
        "• LabView: Hz, ángulos, comandos",
        "  remotos ('c', 'f', 't', '0')"
    ], fc=KX_TARJETA, ec=KX_PET_OSC, hdr_c=KX_PET_OSC)

    box(76.5, 3.5, 22.0, 21.5, "SUITE ANÁLISIS Y PRUEBAS", [
        "• kntx_athlete_app.py (SSE 50 FPS)",
        "  USB COM4 / BLE 5.0 (auto-handoff)",
        "• kntx_biomechanics_analysis.py",
        "  Grood & Suntay, Spline 101 pts,",
        "  Bland-Altman, ICC y deriva yaw"
    ], fc=KX_TARJETA, ec=KX_TRAZO, hdr_c=KX_TRAZO)

    # Flechas ESP-NOW (Satélites -> Core 0)
    for y_src in (53.5, 32.0, 10.5):
        arr = FancyArrowPatch((29.4, y_src), (36.3, 46.0),
                              connectionstyle="arc3,rad=0.05",
                              arrowstyle="-|>,head_width=4,head_length=6",
                              color=KX_PETROLEO, linewidth=1.6)
        ax.add_patch(arr)
    ax.text(32.8, 56.5, "ESP-NOW\n36 B · 100 Hz\n15 dBm", fontsize=7.4, color=KX_PET_OSC,
            ha="center", va="center", fontweight="bold", **FONT_MONO,
            bbox=dict(boxstyle="round,pad=0.25", fc=KX_NIEBLA, ec=KX_PETROLEO, lw=0.8))

    # Flecha interna Core 0 <-> Core 1
    arr_c = FancyArrowPatch((53.5, 36.8), (53.5, 34.2), arrowstyle="<|-|>,head_width=3.5,head_length=5",
                            color=KX_ARCILLA, linewidth=1.4)
    ax.add_patch(arr_c)

    # Flecha BLE 5.0 (Core 0 -> App iOS)
    arr_ble = FancyArrowPatch((70.8, 46.5), (76.2, 46.5),
                              arrowstyle="<|-|>,head_width=4,head_length=6",
                              color=KX_PET_OSC, linewidth=1.9)
    ax.add_patch(arr_ble)
    ax.text(73.5, 51.8, "BLE 5.0\n14 campos\n25 Hz", fontsize=7.2, color=KX_PET_OSC,
            ha="center", va="center", fontweight="bold", **FONT_MONO,
            bbox=dict(boxstyle="round,pad=0.2", fc=KX_NIEBLA, ec=KX_PET_OSC, lw=0.8))

    # Flecha USB/BLE -> Suite Python
    arr_py = FancyArrowPatch((70.8, 12.5), (76.2, 14.5),
                             arrowstyle="-|>,head_width=4,head_length=6",
                             color=KX_TRAZO, linewidth=1.6, linestyle="--")
    ax.add_patch(arr_py)
    ax.text(73.5, 8.2, "USB / BLE\n921.6k", fontsize=7.0, color=KX_GRIS,
            ha="center", va="center", **FONT_MONO)

    out = os.path.join(OUT_DIR, "fig_pc5_01_arquitectura_asbuilt.png")
    fig.savefig(out, dpi=300, facecolor=KX_PAPEL)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 2: PANEL CAD SOLIDWORKS AS-BUILT (4 RENDERS REALES + METROLOGÍA STL)
# ============================================================================
def make_fig02_cad_panel():
    fig = plt.figure(figsize=(11.2, 6.8), dpi=300)
    add_kntx_header(
        fig,
        "FIGURA 2.2 · DISEÑO MECÁNICO AS-BUILT (SOLIDWORKS PC5)",
        "CARCASAS PARAMÉTRICAS EN PETG: GATEWAY LUMBAR S3 Y SATÉLITES ESP32-C3",
        "Renders isométricos reales exportados desde SolidWorks (.SLDPRT / .STL) con ranuras para banda elástica, acceso USB-C y grabado KNTX"
    )

    items = [
        ("sw_gateway_base_iso.png", "A) BASE GATEWAY LUMBAR (ESP32-S3)",
         "74.80 × 56.30 × 12.50 mm  |  Vol. material: 19.15 cm³  |  Ranura pasacinta 25 mm"),
        ("sw_gateway_tapa_iso.png", "B) TAPA GATEWAY LUMBAR (GRABADO KNTX)",
         "74.80 × 56.30 × 16.50 mm  |  Ventana switch + puerto USB-C HW-373 + encaje perimetral"),
        ("sw_satelite_base_iso.png", "C) BASE SATÉLITE COMPACTO (ESP32-C3)",
         "56.80 × 54.80 × 13.00 mm  |  Vol. material: 15.06 cm³  |  Alojamiento LiPo 400 mAh"),
        ("sw_satelite_tapa_iso.png", "D) TAPA SATÉLITE (GRABADO KNTX + USB-C)",
         "56.80 × 54.80 × 18.50 mm  |  Abertura switch ON/OFF + carga USB-C + cierre tipo labio"),
    ]

    positions = [
        [0.03, 0.485, 0.455, 0.315],
        [0.515, 0.485, 0.455, 0.315],
        [0.03, 0.060, 0.455, 0.315],
        [0.515, 0.060, 0.455, 0.315],
    ]

    for (fname, title, meta), pos in zip(items, positions):
        ax = fig.add_axes(pos)
        ax.set_facecolor("#FFFFFF")
        img = Image.open(os.path.join(EVID_DIR, fname)).convert("RGB")
        # Recorte inteligente de bordes blancos excesivos de SolidWorks
        arr = np.asarray(img)
        mask = (arr < 245).any(axis=2)
        if mask.any():
            ys, xs = np.where(mask)
            pad = 45
            y0 = max(0, ys.min() - pad)
            y1 = min(arr.shape[0], ys.max() + pad)
            x0 = max(0, xs.min() - pad)
            x1 = min(arr.shape[1], xs.max() + pad)
            img = img.crop((x0, y0, x1, y1))
        ax.imshow(img)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color(KX_PETROLEO)
            sp.set_linewidth(1.1)
        ax.set_title(title, loc="left", fontsize=9.8, color=KX_PET_OSC, pad=5, **FONT_MONO)
        ax.set_xlabel(meta, fontsize=7.8, color=KX_GRIS, labelpad=4)

    out = os.path.join(OUT_DIR, "fig_pc5_02_cad_solidworks_panel.png")
    fig.savefig(out, dpi=300, facecolor=KX_PAPEL)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 3: GUÍA ANATÓMICA AS-BUILT EN ESTILO EDITORIAL KNTX (PAPEL/PETRÓLEO)
# ============================================================================
def make_fig03_montaje_anatomico():
    fig, ax = plt.subplots(figsize=(11.2, 6.2), dpi=300)
    add_kntx_header(
        fig,
        "FIGURA 2.5 · COLOCACIÓN ANATÓMICA Y MARCOS DE REFERENCIA (ISB / SEEL 2014)",
        "DISTRIBUCIÓN DE LOS 4 MÓDULOS EN PIERNA DERECHA + ESPALDA BAJA (L4–L5)",
        "Proyección sagital inmune a deriva de yaw mediante vector gravedad en postura neutral ('c') y ejes de bisagra calibrados"
    )
    ax.set_position([0.02, 0.04, 0.96, 0.79])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 62)
    ax.axis("off")
    ax.set_facecolor(KX_PAPEL)

    # Panel izquierdo: silueta biomecánica limpia
    left_bg = FancyBboxPatch((1.5, 2.0), 38.0, 57.5, boxstyle="round,pad=0.35,rounding_size=1.2",
                             facecolor=KX_TARJETA, edgecolor=KX_GRIS_CLARO, linewidth=1.1)
    ax.add_patch(left_bg)
    ax.text(20.5, 56.8, "VISTA SAGITAL DERECHA (DIRECCIÓN →)", fontsize=8.8,
            color=KX_PET_OSC, ha="center", fontweight="bold", **FONT_MONO)

    # Línea de suelo
    ax.plot([6, 35], [6.5, 6.5], color=KX_TINTA, lw=1.4)
    ax.text(20.5, 4.0, "PLANO DE CONTACTO (CAMINADORA)", fontsize=7.3, color=KX_GRIS, ha="center", **FONT_MONO)

    # Segmentos anatómicos estilizados
    # Tronco/Pelvis (20,52) -> (20,38)
    ax.plot([19, 19], [38, 52], color=KX_GRIS, lw=10, solid_capstyle="round", alpha=0.35)
    # Fémur (19,38) -> (21,23)
    ax.plot([19, 21], [38, 23], color=KX_PETROLEO, lw=9, solid_capstyle="round", alpha=0.35)
    # Tibia (21,23) -> (19.5,9.5)
    ax.plot([21, 19.5], [23, 9.5], color=KX_TRAZO, lw=8, solid_capstyle="round", alpha=0.45)
    # Pie (19.5,9.5) -> (28.5,7.2)
    ax.plot([19.5, 28.5], [9.5, 7.2], color=KX_PET_OSC, lw=7, solid_capstyle="round", alpha=0.45)

    # Articulaciones
    for (jx, jy, jlbl) in [(19, 38, "Cadera"), (21, 23, "Rodilla"), (19.5, 9.5, "Tobillo")]:
        ax.scatter([jx], [jy], s=85, facecolor=KX_PAPEL, edgecolor=KX_PET_OSC, linewidth=2.0, zorder=5)
        ax.text(jx - 3.2, jy, jlbl, fontsize=8.0, color=KX_GRIS, ha="right", va="center", fontweight="bold")

    # Módulos KNTX sobre la pierna
    mods = [
        (16.2, 43.0, "N0", KX_PET_OSC),
        (20.0, 30.5, "N2", KX_PETROLEO),
        (20.3, 15.5, "N1", KX_TRAZO),
        (24.5, 8.6,  "N3", KX_ARCILLA),
    ]
    for (mx, my, mlbl, mc) in mods:
        r = FancyBboxPatch((mx - 1.9, my - 1.6), 3.8, 3.2, boxstyle="round,pad=0.2,rounding_size=0.5",
                           facecolor=mc, edgecolor="#FFFFFF", linewidth=1.2, zorder=6)
        ax.add_patch(r)
        ax.text(mx, my, mlbl, fontsize=7.8, color="#FFFFFF", ha="center", va="center", fontweight="bold", **FONT_MONO, zorder=7)

    # Panel derecho: tarjetas técnicas de cada módulo y ejes Seel 2014
    cards = [
        ("NODO 0 · LUMBAR (L4–L5)", "ESP32-S3 + Bosch BMI160 (FSPI 3 MHz)",
         "Ubicación: espalda baja central sobre cinturón elástico (25 mm).",
         "Eje bisagra uHinge = [0, 0, -1]  |  Mide inclinación pélvica (Pelvis_Deg).", KX_PET_OSC),
        ("NODO 2 · FÉMUR DERECHO", "ESP32-C3 + Bosch BMI160 (SPI 3 MHz)",
         "Ubicación: cara lateral externa del muslo medio con banda Velcro + goma EVA.",
         "Eje bisagra uHinge = [0, 0, -1]  |  Cadera (Hip_Deg) y segmento proximal rodilla.", KX_PETROLEO),
        ("NODO 1 · TIBIA DERECHA (IMPACTO)", "ESP32-C3 + Bosch BNO085 (SPI 3 MHz + INT)",
         "Ubicación: cara lateral externa, 4–5 cm arriba del maléolo externo (zona ósea).",
         "Eje bisagra uHinge = [0, 0, -1]  |  Rodilla = ang_Femur - ang_Tibia; impacto > 3.0 g.", KX_TRAZO),
        ("NODO 3 · PIE DERECHO (EMPEINE)", "ESP32-C3 + Bosch BMI160 (SPI 3 MHz)",
         "Ubicación: plano sobre el empeine / agujetas del tenis (fijación firme sin holgura).",
         "Eje bisagra uHinge = [-1, 0, 0]  |  Tobillo = ang_Pie - ang_Tibia (dorsiflexion +).", KX_ARCILLA),
    ]

    cy = 46.8
    for title, hw, loc, axis_txt, col in cards:
        cbg = FancyBboxPatch((42.0, cy), 56.0, 12.2, boxstyle="round,pad=0.3,rounding_size=1.0",
                             facecolor=KX_TARJETA, edgecolor=KX_GRIS_CLARO, linewidth=1.0)
        ax.add_patch(cbg)
        bar = patches.Rectangle((42.0, cy), 1.2, 12.2, facecolor=col, edgecolor="none")
        ax.add_patch(bar)
        ax.text(44.5, cy + 9.8, title, fontsize=9.2, color=col, fontweight="bold", **FONT_MONO)
        ax.text(96.8, cy + 9.8, hw, fontsize=8.0, color=KX_GRIS, ha="right", **FONT_MONO)
        ax.text(44.5, cy + 6.0, loc, fontsize=8.4, color=KX_TINTA)
        ax.text(44.5, cy + 2.4, axis_txt, fontsize=8.0, color=KX_GRIS, **FONT_MONO)
        cy -= 14.6

    out = os.path.join(OUT_DIR, "fig_pc5_03_montaje_anatomico_kntx.png")
    fig.savefig(out, dpi=300, facecolor=KX_PAPEL)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 4: VALIDACIÓN REAL 4 NODOS SIMULTÁNEOS EN BANCO (kntx_4nodos_banco_pc5.csv)
# ============================================================================
def make_fig04_4nodos_banco():
    df = pd.read_csv(os.path.join(EVID_DIR, "kntx_4nodos_banco_pc5.csv"))
    t0 = df["Timestamp_ms"].min()
    df["t_s"] = (df["Timestamp_ms"] - t0) / 1000.0
    df["amag"] = np.sqrt(df["Accel_X"]**2 + df["Accel_Y"]**2 + df["Accel_Z"]**2)

    fig = plt.figure(figsize=(11.2, 6.4), dpi=300)
    add_kntx_header(
        fig,
        "FIGURA 3.1 · VALIDACIÓN MULTI-NODO EN BANCO (PV-01 / PV-03)",
        "4 NODOS SIMULTÁNEOS A 100 Hz EFECTIVOS (399.95 Hz AGREGADOS · JITTER P95 = 0.00 ms)",
        "Datos reales de kntx_4nodos_banco_pc5.csv (3,200 muestras en 8.001 s · 800 muestras exactas por nodo · 0 overflows)"
    )

    gs = fig.add_gridspec(2, 2, left=0.075, right=0.965, top=0.81, bottom=0.10, hspace=0.38, wspace=0.26)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, 0])
    ax4 = fig.add_subplot(gs[1, 1])

    labels = ["N0 Lumbar\n(BMI160)", "N1 Tibia\n(BNO085)", "N2 Fémur\n(BMI160)", "N3 Pie\n(BMI160)"]
    colors = [KX_PET_OSC, KX_PETROLEO, KX_TRAZO, KX_ARCILLA]

    hz_vals = []
    jit_p95 = []
    for nid in [0, 1, 2, 3]:
        s = df[df["Node_ID"] == nid].sort_values("Timestamp_ms")
        dt = np.diff(s["Timestamp_ms"].values)
        dt_v = dt[(dt > 0) & (dt < 100)]
        hz_vals.append(1000.0 / np.mean(dt_v))
        jit_p95.append(np.percentile(np.abs(dt_v - 10.0), 95))

    # A) Frecuencia efectiva por nodo
    bars = ax1.bar(labels, hz_vals, color=colors, width=0.55, edgecolor=KX_TINTA, linewidth=0.6)
    ax1.axhline(100.0, color=KX_ROJO, linestyle="--", lw=1.1, label="Meta RP-01: 100 Hz")
    ax1.set_ylim(95.0, 102.0)
    style_axes(ax1, "A) Frecuencia Efectiva Sostenida por Nodo", "", "Frecuencia (Hz)")
    for b, v in zip(bars, hz_vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.18, f"{v:.2f} Hz", ha="center", va="bottom",
                 fontsize=8.2, fontweight="bold", color=KX_TINTA, **FONT_MONO)
    ax1.legend(loc="lower right", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=8)

    # B) Norma de aceleración por nodo (verificación gravedad 1.00 g)
    for nid, lbl, col in zip([0, 1, 2, 3], ["N0 Lumbar", "N1 Tibia", "N2 Fémur", "N3 Pie"], colors):
        s = df[df["Node_ID"] == nid].sort_values("t_s")
        ax2.plot(s["t_s"], s["amag"], label=f"{lbl} ({s['amag'].mean():.2f} g)", color=col, lw=1.15, alpha=0.92)
    ax2.axhline(1.0, color=KX_GRIS, linestyle=":", lw=0.9)
    ax2.set_ylim(0.90, 1.12)
    style_axes(ax2, "B) Norma de Aceleración en Reposo (|a| ≈ 1.00 g)", "Tiempo (s)", "Aceleración (g)")
    ax2.legend(loc="upper right", ncol=2, frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=7.6)

    # C) Distribución de periodo inter-muestra dt (ms)
    all_dt = []
    for nid in [0, 1, 2, 3]:
        s = df[df["Node_ID"] == nid].sort_values("Timestamp_ms")
        dt = np.diff(s["Timestamp_ms"].values)
        all_dt.extend(dt[(dt > 0) & (dt < 30)])
    bins = np.arange(7.5, 13.0, 0.5)
    ax3.hist(all_dt, bins=bins, color=KX_PETROLEO, edgecolor=KX_PAPEL, alpha=0.9)
    ax3.axvline(10.0, color=KX_ARCILLA, linestyle="--", lw=1.3, label="Periodo nominal = 10.0 ms")
    style_axes(ax3, "C) Histograma de Periodo Inter-Muestra (4 Nodos)", "Δt entre muestras consecutivas (ms)", "Conteo de paquetes")
    ax3.text(0.97, 0.78, f"Mediana = {np.median(all_dt):.2f} ms\nJitter P95 = {np.percentile(np.abs(np.array(all_dt)-10.0),95):.2f} ms\nUmbral RP-01 < 5.0 ms",
             transform=ax3.transAxes, ha="right", va="top", fontsize=7.9, **FONT_MONO,
             bbox=dict(boxstyle="round,pad=0.3", fc=KX_NIEBLA, ec=KX_PETROLEO, lw=0.8))
    ax3.legend(loc="upper left", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=7.8)

    # D) Estabilidad angular de rodilla en banco
    s1 = df[df["Node_ID"] == 1].sort_values("t_s")
    ax4.plot(s1["t_s"], s1["Knee_Deg"], color=KX_PET_OSC, lw=1.25, label="Rodilla sagital (Knee_Deg)")
    ax4.axhline(0.0, color=KX_TRAZO, linestyle="--", lw=1.0)
    ax4.set_ylim(-0.5, 0.5)
    style_axes(ax4, "D) Estabilidad de Ángulo de Rodilla en Banco", "Tiempo (s)", "Ángulo de Rodilla (°)")
    ax4.text(0.97, 0.84, f"Media = {s1['Knee_Deg'].mean():.3f}°\nDE (SD) = {s1['Knee_Deg'].std():.3f}°\nRango = [{s1['Knee_Deg'].min():.2f}°, {s1['Knee_Deg'].max():.2f}°]",
             transform=ax4.transAxes, ha="right", va="top", fontsize=8.0, **FONT_MONO,
             bbox=dict(boxstyle="round,pad=0.3", fc=KX_NIEBLA, ec=KX_PET_OSC, lw=0.8))
    ax4.legend(loc="lower right", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=8)

    out = os.path.join(OUT_DIR, "fig_pc5_04_validacion_4nodos_banco.png")
    fig.savefig(out, dpi=300, facecolor=KX_PAPEL)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 5: VALIDACIÓN REAL 4 NODOS CALIBRADOS EN CUERPO (kntx_4nodos_calibrado_cuerpo_pc5.csv)
# ============================================================================
def make_fig05_4nodos_cuerpo():
    df = pd.read_csv(os.path.join(EVID_DIR, "kntx_4nodos_calibrado_cuerpo_pc5.csv"))
    t0 = df["Timestamp_ms"].min()
    df["t_s"] = (df["Timestamp_ms"] - t0) / 1000.0
    df["amag"] = np.sqrt(df["Accel_X"]**2 + df["Accel_Y"]**2 + df["Accel_Z"]**2)

    fig = plt.figure(figsize=(11.2, 5.8), dpi=300)
    add_kntx_header(
        fig,
        "FIGURA 3.2 · VALIDACIÓN INTEGRADA EN CUERPO (4 NODOS CALIBRADOS)",
        "CINEMÁTICA SAGITAL DE RODILLA Y TOBILLO CON CALIBRACIÓN REMOTA ('c') Y SEEL 2014",
        "Datos reales de kntx_4nodos_calibrado_cuerpo_pc5.csv (3,865 muestras en 10.62 s · Calib_Status = 3 en los 4 segmentos)"
    )

    gs = fig.add_gridspec(1, 2, left=0.075, right=0.965, top=0.80, bottom=0.13, wspace=0.25)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])

    s1 = df[df["Node_ID"] == 1].sort_values("t_s")
    ax1.plot(s1["t_s"], s1["Knee_Deg"], color=KX_PET_OSC, lw=1.6,
             label=f"Rodilla (Fémur-Tibia): {s1['Knee_Deg'].mean():.2f}° ± {s1['Knee_Deg'].std():.2f}°")
    ax1.plot(s1["t_s"], s1["Ankle_Deg"], color=KX_ARCILLA, lw=1.6,
             label=f"Tobillo (Pie-Tibia): {s1['Ankle_Deg'].mean():.2f}° ± {s1['Ankle_Deg'].std():.2f}°")
    ax1.fill_between(s1["t_s"], s1["Knee_Deg"].mean() - s1["Knee_Deg"].std(),
                     s1["Knee_Deg"].mean() + s1["Knee_Deg"].std(), color=KX_NIEBLA, alpha=0.55)
    ax1.set_ylim(0, 20)
    style_axes(ax1, "A) Estabilidad Articular Post-Calibración en Bipedestación", "Tiempo (s)", "Ángulo Sagital (°)")
    ax1.legend(loc="upper right", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=8.2)
    ax1.text(0.03, 0.10, "Cero deriva por yaw durante toda la ventana\n(proyección sobre vector gravedad Seel 2014)",
             transform=ax1.transAxes, fontsize=7.8, color=KX_PET_OSC, **FONT_MONO,
             bbox=dict(boxstyle="round,pad=0.3", fc=KX_NIEBLA, ec=KX_PETROLEO, lw=0.7))

    colors = [KX_PET_OSC, KX_PETROLEO, KX_TRAZO, KX_ARCILLA]
    names = ["N0 Lumbar", "N1 Tibia", "N2 Fémur", "N3 Pie"]
    for nid, nm, col in zip([0, 1, 2, 3], names, colors):
        s = df[df["Node_ID"] == nid].sort_values("t_s")
        ax2.plot(s["t_s"], s["amag"], color=col, lw=1.1, alpha=0.9,
                 label=f"{nm} (n={len(s)}, {s['amag'].mean():.2f} g)")
    ax2.set_ylim(0.80, 1.25)
    style_axes(ax2, "B) Aceleración Simultánea en los 4 Segmentos en Cuerpo", "Tiempo (s)", "Norma de Aceleración |a| (g)")
    ax2.legend(loc="upper right", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=7.8)

    out = os.path.join(OUT_DIR, "fig_pc5_05_validacion_4nodos_cuerpo.png")
    fig.savefig(out, dpi=300, facecolor=KX_PAPEL)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 6: DERIVA YAW 60 s (PV-06) + SIN GIMBAL LOCK / FAIL-SAFE (PV-07 / RF-05)
# ============================================================================
def make_fig06_deriva_failsafe():
    df_r = pd.read_csv(os.path.join(EVID_DIR, "pv01_pv03_pv06_reposo_60s.csv"))
    df_f = pd.read_csv(os.path.join(EVID_DIR, "pv07_gimballock_failsafe_oficial.csv"))

    fig = plt.figure(figsize=(11.2, 6.2), dpi=300)
    add_kntx_header(
        fig,
        "FIGURA 3.3 · ESTABILIDAD DE ORIENTACIÓN (PV-06), GIMBAL LOCK Y FAIL-SAFE (PV-07 / RF-05)",
        "DERIVA YAW 6-DOF < 1.0 °/min, BARRIDO CONTINUO 136.4°, IMPACTO > 3.0 g Y AISLAMIENTO FAIL-SAFE",
        "Datos reales de pv01_pv03_pv06_reposo_60s.csv (12,016 muestras) y pv07_gimballock_failsafe_oficial.csv (4,852 muestras)"
    )

    gs = fig.add_gridspec(2, 2, left=0.075, right=0.965, top=0.80, bottom=0.10, hspace=0.38, wspace=0.25)
    ax1 = fig.add_subplot(gs[:, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, 1])

    # Panel A: Deriva yaw 60s
    for nid, lbl, col in [(1, "Nodo 1 · BNO085 (6-DOF)", KX_PET_OSC), (2, "Nodo 2 · Madgwick 6-DOF", KX_TRAZO)]:
        s = df_r[df_r["Node_ID"] == nid].sort_values("Timestamp_ms")
        t_s = (s["Timestamp_ms"].values - s["Timestamp_ms"].values[0]) / 1000.0
        yaw = quat_to_yaw_deg(s["Quat_W"].values, s["Quat_X"].values, s["Quat_Y"].values, s["Quat_Z"].values)
        yaw -= yaw[0]
        slope = abs(np.polyfit(t_s / 60.0, yaw, 1)[0])
        ax1.plot(t_s, np.abs(yaw), color=col, lw=1.7, label=f"{lbl}: {slope:.3f} °/min")
    t_line = np.linspace(0, 60, 100)
    ax1.plot(t_line, 3.0 * (t_line / 60.0), color=KX_ROJO, linestyle="--", lw=1.3, label="Límite RP-03 sin mag (3.0 °/min)")
    ax1.plot(t_line, 1.0 * (t_line / 60.0), color=KX_OCRE, linestyle=":", lw=1.2, label="Referencia RP-03 con mag (1.0 °/min)")
    style_axes(ax1, "A) Deriva Acumulada de Yaw en 60 s (PV-06)", "Tiempo en reposo (s)", "Deriva absoluta |ΔYaw| (°)")
    ax1.set_ylim(-0.05, 3.3)
    ax1.legend(loc="upper left", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=8.0)

    # Panel B: Barrido continuo sin Gimbal Lock + Fail-Safe
    t0f = df_f["Timestamp_ms"].min()
    s1 = df_f[df_f["Node_ID"] == 1].sort_values("Timestamp_ms")
    s2 = df_f[df_f["Node_ID"] == 2].sort_values("Timestamp_ms")
    t1 = (s1["Timestamp_ms"].values - t0f) / 1000.0
    t2 = (s2["Timestamp_ms"].values - t0f) / 1000.0
    dt2 = np.diff(t2)
    gaps = np.where(dt2 > 0.5)[0]
    t_drop = t2[gaps[0]] if len(gaps) else t2[-1]
    t_rec  = t2[gaps[0] + 1] if len(gaps) else t1[-1]

    ax2.plot(t1, s1["Knee_Deg"].values, color=KX_PET_OSC, lw=1.45, label="Ángulo relativo rodilla (sin Gimbal Lock)")
    ax2.axvline(t_drop, color=KX_ROJO, linestyle="--", lw=1.25, label=f"Desconexión N2 (t={t_drop:.1f} s) → reconexión ({t_rec:.1f} s)")
    ax2.axvspan(t_drop, t_rec, color=KX_ARCILLA, alpha=0.16, label="Failsafe activo (N1 y BLE continuos)")
    ax2.axhline(90.0, color=KX_GRIS, linestyle=":", lw=0.9)
    style_axes(ax2, "B) Barrido > 90° (136.4°) y Aislamiento Fail-Safe", "", "Ángulo de Rodilla (°)")
    ax2.legend(loc="upper right", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=7.4)

    # Panel C: Impacto tibial > 3.0 g (RF-05)
    amag1 = np.sqrt(s1["Accel_X"]**2 + s1["Accel_Y"]**2 + s1["Accel_Z"]**2)
    ax3.plot(t1, amag1, color=KX_PETROLEO, lw=1.2, label="Aceleración tibial |a| (Nodo 1)")
    ax3.axhline(3.0, color=KX_ROJO, linestyle="--", lw=1.2, label="Umbral foot-strike RF-05 (3.0 g)")
    pk_idx = int(np.argmax(amag1.values))
    ax3.scatter([t1[pk_idx]], [amag1.values[pk_idx]], color=KX_ARCILLA, s=55, zorder=6)
    ax3.annotate(f"Pico {amag1.values[pk_idx]:.2f} g", xy=(t1[pk_idx], amag1.values[pk_idx]),
                 xytext=(t1[pk_idx] + 2.2, amag1.values[pk_idx] - 0.35),
                 arrowprops=dict(arrowstyle="->", color=KX_ARCILLA, lw=1.1),
                 fontsize=8.0, fontweight="bold", color=KX_ARCILLA, **FONT_MONO)
    style_axes(ax3, "C) Detección de Impacto Tibial > 3.0 g (RF-05)", "Tiempo (s)", "Aceleración (g)")
    ax3.legend(loc="upper right", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=7.6)

    out = os.path.join(OUT_DIR, "fig_pc5_06_deriva_y_failsafe.png")
    fig.savefig(out, dpi=300, facecolor=KX_PAPEL)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 7: BARRIDO DINÁMICO CON SIGNO (kntx_live_20261124_115539.csv)
# ============================================================================
def make_fig07_dinamico_signo():
    df = pd.read_csv(os.path.join(EVID_DIR, "kntx_live_20261124_115539.csv"))
    t0 = df["Timestamp_ms"].min()
    s1 = df[df["Node_ID"] == 1].sort_values("Timestamp_ms")
    s2 = df[df["Node_ID"] == 2].sort_values("Timestamp_ms")
    t1 = (s1["Timestamp_ms"].values - t0) / 1000.0
    t2 = (s2["Timestamp_ms"].values - t0) / 1000.0
    a2 = np.sqrt(s2["Accel_X"]**2 + s2["Accel_Y"]**2 + s2["Accel_Z"]**2)

    fig = plt.figure(figsize=(11.2, 5.8), dpi=300)
    add_kntx_header(
        fig,
        "FIGURA 3.4 · ENSAYO DINÁMICO MULTI-PATRÓN DE 86.9 s (17,387 MUESTRAS)",
        "DESCOMPOSICIÓN ANGULAR CON SIGNO (-83.9° A +157.3°), RETORNO A 0.0° Y PICOS DE 4.31 g",
        "Datos reales de kntx_live_20261124_115539.csv (100.00 Hz sostenidos · 100% paquetes · sin saltos de cuadrante)"
    )

    gs = fig.add_gridspec(2, 1, left=0.075, right=0.965, top=0.80, bottom=0.11, hspace=0.34, height_ratios=[1.35, 1.0])
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1], sharex=ax1)

    ax1.plot(t1, s1["Knee_Deg"].values, color=KX_PET_OSC, lw=1.35, label="Flexión/Extensión con signo (°)")
    ax1.axhline(0.0, color=KX_GRIS, linestyle="--", lw=0.9)
    ax1.fill_between(t1, 0, s1["Knee_Deg"].values, where=(s1["Knee_Deg"].values >= 0), color=KX_TRAZO, alpha=0.20)
    ax1.fill_between(t1, 0, s1["Knee_Deg"].values, where=(s1["Knee_Deg"].values < 0), color=KX_ARCILLA, alpha=0.18)
    style_axes(ax1, "A) Trayectoria Angular Continua en Flexión (+) y Extensión (-) sin Gimbal Lock", "", "Ángulo Articular (°)")
    ax1.set_ylim(-105, 180)
    ax1.legend(loc="upper right", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=8.2)
    ax1.text(0.015, 0.85, f"Rango real: {s1['Knee_Deg'].min():.2f}° a +{s1['Knee_Deg'].max():.2f}°  |  100.00 Hz  |  0 pérdidas",
             transform=ax1.transAxes, fontsize=8.0, color=KX_PET_OSC, **FONT_MONO,
             bbox=dict(boxstyle="round,pad=0.25", fc=KX_NIEBLA, ec=KX_PETROLEO, lw=0.7))

    ax2.plot(t2, a2.values, color=KX_PETROLEO, lw=1.15, label="Norma de aceleración dinámica |a| (g)")
    ax2.axhline(3.0, color=KX_ROJO, linestyle="--", lw=1.1, label="Umbral impacto > 3.0 g (RF-05)")
    style_axes(ax2, "B) Respuesta Acelerométrica Simultánea (Picos hasta 4.31 g)", "Tiempo transcurrido (s)", "Aceleración (g)")
    ax2.set_ylim(0.3, 4.8)
    ax2.legend(loc="upper right", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=8.0)

    out = os.path.join(OUT_DIR, "fig_pc5_07_dinamico_signo_twist.png")
    fig.savefig(out, dpi=300, facecolor=KX_PAPEL)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 8: CIERRE FINANCIERO REAL VS. PRESUPUESTO PC2 (SECCIÓN 5.1)
# ============================================================================
def make_fig08_presupuesto():
    fig = plt.figure(figsize=(11.0, 5.2), dpi=300)
    add_kntx_header(
        fig,
        "FIGURA 5.1 · CIERRE PRESUPUESTAL (PC2 VS. GASTO REAL EJECUTADO PC5)",
        "OPTIMIZACIÓN DEL 68.6% MEDIANTE ARQUITECTURA HÍBRIDA (BNO085 + 3× BMI160)",
        "Comparativa en MXN: presupuesto PC2 (12 nodos BNO085) vs. ejecución real Semestre 1 (4 nodos completos + carcasas + bandas)"
    )

    gs = fig.add_gridspec(1, 2, left=0.08, right=0.96, top=0.78, bottom=0.15, wspace=0.30, width_ratios=[1.45, 1.0])
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1])

    cats = ["Sensores\nIMU", "MCUs\nESP32", "Baterías +\nHW-373", "Carcasas PETG,\nPCBs y Bandas"]
    pc2_est = [4560, 1061, 588, 1242]  # PC2 Tabla 6 (4560 BNO085, 708+353 MCUs, 588 LiPo, 1242 contingencia)
    pc5_real = [880, 560, 440, 460]    # Ejecución estimada/real 4 nodos: 1 BNO085 ($460) + 3 BMI160 ($420); 1 S3 ($260) + 3 C3 ($300); 4 LiPo+HW373 ($440); PETG+FR4+Velcro ($460)

    x = np.arange(len(cats))
    w = 0.36
    b1 = ax1.bar(x - w/2, pc2_est, width=w, color=KX_NIEBLA, edgecolor=KX_PETROLEO, lw=1.0, label="Estimado PC2 (12 nodos, $7,451)")
    b2 = ax1.bar(x + w/2, pc5_real, width=w, color=KX_PETROLEO, edgecolor=KX_PET_OSC, lw=1.0, label="Ejecutado PC5 (4 nodos, $2,340*)")

    for bars, col in [(b1, KX_GRIS), (b2, KX_PET_OSC)]:
        for b in bars:
            h = b.get_height()
            ax1.text(b.get_x() + b.get_width()/2, h + 90, f"${h:,.0f}", ha="center", va="bottom",
                     fontsize=7.8, fontweight="bold", color=col, **FONT_MONO)

    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=8.3)
    ax1.set_ylim(0, 5300)
    style_axes(ax1, "A) Desglose por Partida (MXN)", "", "Costo (MXN)")
    ax1.legend(loc="upper right", frameon=True, facecolor=KX_PAPEL, edgecolor=KX_GRIS_CLARO, fontsize=8.0)

    # Panel B: Comparativa escala logarítmica vs comercial
    comps = ["KNTX PC5\n(4 nodos)", "KNTX Proy.\n(12 nodos)", "Movella Xsens\n(Comercial)"]
    vals = [2340, 5680, 240000]
    cols_b = [KX_PETROLEO, KX_TRAZO, KX_ARCILLA]
    bars2 = ax2.bar(comps, vals, color=cols_b, width=0.52, edgecolor=KX_TINTA, lw=0.7)
    ax2.set_yscale("log")
    ax2.set_ylim(500, 900000)
    for b, v in zip(bars2, vals):
        ax2.text(b.get_x() + b.get_width()/2, v * 1.25, f"${v:,.0f}", ha="center", va="bottom",
                 fontsize=8.2, fontweight="bold", color=KX_TINTA, **FONT_MONO)
    style_axes(ax2, "B) Referencia Comercial (Escala Log.)", "", "Costo Total (MXN)")
    ax2.text(0.50, 0.86, "KNTX PC5 = 0.98% del\ncosto de Xsens Awinda", transform=ax2.transAxes,
             ha="center", va="top", fontsize=8.0, color=KX_PET_OSC, **FONT_MONO,
             bbox=dict(boxstyle="round,pad=0.25", fc=KX_NIEBLA, ec=KX_PETROLEO, lw=0.8))

    fig.text(0.03, 0.02, "*Nota: Cifras de gasto ejecutado PC5 sujetas a verificación final contra notas/comprobantes de compra del equipo en Tabla 5.1.",
             fontsize=7.4, color=KX_GRIS, style="italic")

    out = os.path.join(OUT_DIR, "fig_pc5_08_presupuesto.png")
    fig.savefig(out, dpi=300, facecolor=KX_PAPEL)
    plt.close(fig)
    print("OK:", out)


# ============================================================================
# FIGURA 9: DIAGRAMA DE GANTT FINAL DE CIERRE DE FASE II (SECCIÓN 5.2)
# ============================================================================
def make_fig09_gantt():
    fig, ax = plt.subplots(figsize=(11.2, 5.4), dpi=300)
    add_kntx_header(
        fig,
        "FIGURA 5.2 · CIERRE DEL CRONOGRAMA — DIAGRAMA DE GANTT (FASE II)",
        "SEGUIMIENTO PLANIFICADO VS. EJECUTADO (OCTUBRE – DICIEMBRE 2026)",
        "Cierre de implementación As-Built (PC5) y transición ordenada hacia Fase III (PC6 Memoria APA + Artículo IEEE)"
    )
    ax.set_position([0.33, 0.13, 0.635, 0.67])

    # Días desde 1 Oct 2026 (día 0 = 1 oct, día 31 = 1 nov, día 61 = 1 dic, día 68 = 8 dic)
    tasks = [
        ("1. Definición PC2 y arquitectura SPI/ESP-NOW",    0, 12, 100, "Ambos"),
        ("2. Firmware satélite BNO085 SPI 3 MHz (PC3/4)",   6, 18, 100, "Yael"),
        ("3. Gateway FreeRTOS Dual-Core + CSV 921.6k",     16, 20, 100, "Yael"),
        ("4. Pruebas PC4 (48,670 muestras) + Video PC4",   36, 19, 100, "Ambos"),
        ("5. Migración 3× Bosch BMI160 SPI 3 MHz",         55,  5, 100, "Yael"),
        ("6. Soldadura 4 módulos + LiPo/HW-373 + Switch",  58,  6, 100, "Ambos"),
        ("7. Carcasas SolidWorks PETG + Bandas elásticas", 59,  7, 100, "Jorge"),
        ("8. Firmware v3.1 (Seel 2014 + BLE Core 0) + iOS",61,  7, 100, "Ambos"),
        ("9. Validación PC5, Cierre GitHub y Paso a PC6",  65,  5,  90, "Ambos"),
    ]

    y_pos = np.arange(len(tasks))[::-1]
    for y, (name, start, dur, pct, resp) in zip(y_pos, tasks):
        # Barra base
        ax.barh(y, dur, left=start, height=0.58, color=KX_NIEBLA, edgecolor=KX_PETROLEO, lw=0.8)
        # Barra avance
        col = KX_PET_OSC if pct == 100 else KX_ARCILLA
        ax.barh(y, dur * (pct / 100.0), left=start, height=0.58, color=col, edgecolor="none", alpha=0.92)
        if start + dur >= 58:
            ax.text(start - 0.8, y, f"{pct}% ({resp})", va="center", ha="right",
                    fontsize=7.6, color=KX_TINTA, fontweight="bold", **FONT_MONO)
        else:
            ax.text(start + dur + 0.8, y, f"{pct}% ({resp})", va="center", ha="left",
                    fontsize=7.6, color=KX_TINTA, fontweight="bold", **FONT_MONO)

    ax.set_yticks(y_pos)
    ax.set_yticklabels([t[0] for t in tasks], fontsize=8.4, color=KX_TINTA)
    xticks = [0, 14, 31, 45, 54, 61, 68]
    xlbls  = ["1 Oct", "15 Oct", "1 Nov", "15 Nov", "24 Nov\n(PC4)", "1 Dic", "8 Dic\n(PC5)"]
    ax.set_xticks(xticks)
    ax.set_xticklabels(xlbls, fontsize=8.2)
    ax.set_xlim(-1, 74)

    # Hitos verticales
    ax.axvline(54, color=KX_TRAZO, linestyle="--", lw=1.0)
    ax.axvline(68, color=KX_ARCILLA, linestyle="--", lw=1.2)
    ax.text(68.4, len(tasks) - 0.35, "Cierre PC5", fontsize=7.8, color=KX_ARCILLA, fontweight="bold", **FONT_MONO)

    style_axes(ax, "", "Línea de Tiempo — Semestre AD26 (Octubre–Diciembre 2026)", "")
    ax.grid(True, axis="x", linestyle="--", color=KX_GRIS_CLARO)
    ax.grid(False, axis="y")

    out = os.path.join(OUT_DIR, "fig_pc5_09_gantt_final.png")
    fig.savefig(out, dpi=300, facecolor=KX_PAPEL)
    plt.close(fig)
    print("OK:", out)


if __name__ == "__main__":
    make_fig01_arquitectura()
    make_fig02_cad_panel()
    make_fig03_montaje_anatomico()
    make_fig04_4nodos_banco()
    make_fig05_4nodos_cuerpo()
    make_fig06_deriva_failsafe()
    make_fig07_dinamico_signo()
    make_fig08_presupuesto()
    make_fig09_gantt()
    print("\nTodas las 9 figuras KNTX PC5 generadas correctamente en:", OUT_DIR)
