#!/usr/bin/env python3
"""
Genera 2 láminas técnicas de alta resolución para el diseño mecánico y montaje corporal PC5:
  1. guia_montaje_anatomico_4nodos.png  -> Ubicación anatómica y orientación exacta de ejes (X, Y, Z) de los 4 sensores.
  2. diseno_modulo_agarre_carcasa.png   -> Distribución interna del módulo (ESP32-C3 + IMU + HW-373 + LiPo + Switch)
                                           y los 2 sistemas de agarre (Correa Velcro Muslo/Tibia + Clip Agujetas Pie).
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Polygon, FancyArrowPatch, Rectangle, Wedge

OUT_DIR = r"c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU\docs\evidencias"
ART_DIR = r"C:\Users\yaely\.gemini\antigravity\brain\98a1cc97-11e7-4065-9b93-7f3e41d1753e"
os.makedirs(OUT_DIR, exist_ok=True)


def draw_rounded_box(ax, x, y, w, h, r=0.18, fc="#1e293b", ec="#38bdf8", lw=2.0, alpha=1.0, z=3):
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, alpha=alpha, zorder=z
    )
    ax.add_patch(p)
    return p


def draw_arrow(ax, x1, y1, x2, y2, color="#38bdf8", lw=2.2, style="-|>", z=6):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle=style, mutation_scale=14,
        linewidth=lw, color=color, zorder=z
    )
    ax.add_patch(arr)


# ============================================================================
# LÁMINA 1: MONTAJE ANATÓMICO Y ORIENTACIÓN DE EJES (BMI160 & BNO085)
# ============================================================================
def build_sheet_1():
    fig = plt.figure(figsize=(14, 10.5), dpi=200, facecolor="#0b1120")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.90], facecolor="#0b1120")
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 10.5)
    ax.axis("off")

    # Título superior
    fig.text(
        0.5, 0.965,
        "KNTX (PC5) — GUÍA DE MONTAJE CORPORAL Y ORIENTACIÓN DE EJES (BMI160 / BNO085)",
        ha="center", va="top", color="#f8fafc", fontsize=15, fontweight="bold"
    )
    fig.text(
        0.5, 0.935,
        "Pierna Derecha + Lumbar  |  Regla clave: Tapa de la carcasa (+Z del chip) siempre mira hacia AFUERA de la piel",
        ha="center", va="top", color="#94a3b8", fontsize=10.5
    )

    # ---- PANEL IZQUIERDO: SILUETA ANATÓMICA DEL CORREDOR (VISTA LATERAL DERECHA) ----
    draw_rounded_box(ax, 0.3, 0.4, 6.2, 9.7, r=0.25, fc="#111827", ec="#334155", lw=1.6, z=1)
    ax.text(3.4, 9.75, "VISTA LATERAL DERECHA DEL DEPORTISTA", ha="center", va="center",
            color="#38bdf8", fontsize=11.5, fontweight="bold", zorder=5)
    ax.text(3.4, 9.40, "(El corredor mira hacia la DERECHA  -->)", ha="center", va="center",
            color="#94a3b8", fontsize=9.5, zorder=5)

    # Piso de caminadora
    ax.plot([0.8, 6.0], [1.05, 1.05], color="#475569", lw=2.5, zorder=2)
    ax.text(3.4, 0.72, "Banda de Caminadora / Suelo de Referencia", ha="center", color="#64748b", fontsize=9)

    # Coordenadas anatómicas (Torso/Pelvis -> Cadera -> Rodilla -> Tobillo -> Pie)
    lum_top = (2.85, 8.35)
    hip     = (3.10, 6.65)
    knee    = (3.45, 4.15)
    ankle   = (3.15, 1.65)
    heel    = (2.68, 1.18)
    toe     = (4.42, 1.18)

    # Contornos musculares suaves (polígonos estilizados)
    torso_poly = Polygon([
        (2.35, 8.55), (3.45, 8.55), (3.68, 6.55), (2.55, 6.55)
    ], closed=True, facecolor="#1e293b", edgecolor="#64748b", lw=1.8, zorder=2)
    thigh_poly = Polygon([
        (2.62, 6.65), (3.65, 6.65), (3.82, 4.15), (3.08, 4.15)
    ], closed=True, facecolor="#1e293b", edgecolor="#64748b", lw=1.8, zorder=2)
    shank_poly = Polygon([
        (3.10, 4.15), (3.78, 4.15), (3.42, 1.65), (2.90, 1.65)
    ], closed=True, facecolor="#1e293b", edgecolor="#64748b", lw=1.8, zorder=2)
    shoe_poly = Polygon([
        (2.85, 1.72), (2.60, 1.12), (4.50, 1.12), (4.42, 1.42), (3.48, 1.75)
    ], closed=True, facecolor="#1e3a5f", edgecolor="#93c5fd", lw=1.8, zorder=3)

    for poly in (torso_poly, thigh_poly, shank_poly, shoe_poly):
        ax.add_patch(poly)

    # Huesos internos (línea guía clara)
    ax.plot([lum_top[0], hip[0]], [lum_top[1], hip[1]], color="#cbd5e1", lw=5, alpha=0.35, zorder=2)
    ax.plot([hip[0], knee[0]],    [hip[1], knee[1]],    color="#cbd5e1", lw=6, alpha=0.40, zorder=2)
    ax.plot([knee[0], ankle[0]],  [knee[1], ankle[1]],  color="#cbd5e1", lw=5, alpha=0.40, zorder=2)

    # Articulaciones
    for jx, jy, jlbl in [(hip[0], hip[1], "Cadera"), (knee[0], knee[1], "Rodilla"), (ankle[0], ankle[1], "Tobillo")]:
        ax.add_patch(Circle((jx, jy), 0.13, facecolor="#38bdf8", edgecolor="white", lw=1.2, zorder=4))
        ax.text(jx + 0.48, jy, jlbl, color="#cbd5e1", fontsize=9, va="center", zorder=5)

    # Bandas elásticas de sujeción (Velcro negro/azul)
    # Cinturón Lumbar
    ax.add_patch(Rectangle((2.46, 7.12), 1.18, 0.30, facecolor="#0f172a", edgecolor="#475569", lw=1.2, zorder=3))
    # Correa Muslo
    ax.add_patch(Rectangle((2.82, 5.15), 0.94, 0.26, facecolor="#0f172a", edgecolor="#475569", lw=1.2, zorder=3))
    # Correa Tibia distal
    ax.add_patch(Rectangle((2.93, 2.38), 0.60, 0.24, facecolor="#0f172a", edgecolor="#475569", lw=1.2, zorder=3))

    # PODS KNTX sobre el cuerpo + vectores de ejes
    # Nodo 0: Lumbar (espalda baja posterior)
    draw_rounded_box(ax, 2.24, 7.02, 0.30, 0.50, r=0.06, fc="#0284c7", ec="#ffffff", lw=1.5, z=5)
    ax.text(1.38, 7.72, "NODO 0\nLumbar L4-L5", ha="center", va="center",
            color="#7dd3fc", fontsize=9, fontweight="bold", zorder=6)
    draw_arrow(ax, 2.22, 7.27, 1.58, 7.27, color="#f43f5e", lw=2.0)
    ax.text(1.48, 7.02, "+Z (atrás)", color="#fda4af", fontsize=8, ha="center")

    # Nodo 2: Fémur (cara lateral externa muslo -> +Z sale hacia nosotros / derecha del corredor!)
    draw_rounded_box(ax, 3.16, 5.05, 0.34, 0.48, r=0.06, fc="#2563eb", ec="#ffffff", lw=1.6, z=6)
    ax.add_patch(Circle((3.33, 5.29), 0.08, facecolor="#f43f5e", edgecolor="white", lw=1.2, zorder=7))
    ax.add_patch(Circle((3.33, 5.29), 0.025, facecolor="white", zorder=8))
    ax.text(4.85, 5.32, "NODO 2 — FÉMUR (BMI160)\nCara lateral externa muslo\n(+Z sale hacia AFUERA = Eje Rodilla)",
            ha="center", va="center", color="#93c5fd", fontsize=8.8, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc="#0f172a", ec="#2563eb", lw=1.2), zorder=6)
    draw_arrow(ax, 3.33, 5.55, 3.33, 6.08, color="#4ade80", lw=2.0)
    ax.text(3.12, 5.95, "+X", color="#4ade80", fontsize=8.5, fontweight="bold")

    # Nodo 1: Tibia (cara lateral distal tibia -> +Z sale hacia nosotros / afuera!)
    draw_rounded_box(ax, 3.07, 2.28, 0.32, 0.46, r=0.06, fc="#059669", ec="#ffffff", lw=1.6, z=6)
    ax.add_patch(Circle((3.23, 2.51), 0.08, facecolor="#f43f5e", edgecolor="white", lw=1.2, zorder=7))
    ax.add_patch(Circle((3.23, 2.51), 0.025, facecolor="white", zorder=8))
    ax.text(4.92, 2.58, "NODO 1 — TIBIA (BNO085)\n4–5 cm arriba del tobillo externo\n(+Z sale hacia AFUERA = Eje Rodilla)",
            ha="center", va="center", color="#6ee7b7", fontsize=8.8, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc="#0f172a", ec="#10b981", lw=1.2), zorder=6)
    draw_arrow(ax, 3.23, 2.76, 3.23, 3.28, color="#4ade80", lw=2.0)
    ax.text(3.02, 3.16, "+X", color="#4ade80", fontsize=8.5, fontweight="bold")

    # Nodo 3: Pie (opción recomendada lateral talón/empeine o empeine)
    draw_rounded_box(ax, 3.62, 1.48, 0.42, 0.24, r=0.05, fc="#7c3aed", ec="#ffffff", lw=1.5, z=6)
    ax.text(4.95, 1.56, "NODO 3 — PIE (BMI160)\nSobre empeine (agujetas) o lateral tenis",
            ha="center", va="center", color="#d8b4fe", fontsize=8.6, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.28", fc="#0f172a", ec="#8b5cf6", lw=1.2), zorder=6)

    # Leyenda del símbolo ⊙ (+Z saliendo de la página)
    ax.text(1.65, 1.65, "Símbolo  ⊙  rojo:\nEje +Z saliendo de la\ntapa hacia afuera\n(Eje de flexión EJE Z)",
            ha="center", va="center", color="#fda4af", fontsize=8.3,
            bbox=dict(boxstyle="round,pad=0.3", fc="#1e1b2e", ec="#f43f5e", lw=1.0), zorder=6)

    # ---- PANEL DERECHO ARRIBA: ORIENTACIÓN EXACTA DE LAS PLACAS MORADAS ----
    draw_rounded_box(ax, 6.8, 5.35, 6.9, 4.75, r=0.25, fc="#111827", ec="#334155", lw=1.6, z=1)
    ax.text(10.25, 9.75, "EJES REALES IMPRESOS EN TUS PLACAS MORADAS", ha="center", va="center",
            color="#fbbf24", fontsize=11.5, fontweight="bold", zorder=5)
    ax.text(10.25, 9.42, "(Vistas mirando el chip de frente — esta cara debe mirar hacia la TAPA de tu caja)",
            ha="center", va="center", color="#94a3b8", fontsize=9, zorder=5)

    # Tarjeta GY-BMI160
    draw_rounded_box(ax, 7.15, 5.65, 2.95, 3.45, r=0.15, fc="#3b0764", ec="#c084fc", lw=2.0, z=3)
    ax.text(8.62, 8.82, "GY-BMI160 (Morado)", ha="center", color="#f3e8ff", fontsize=10.5, fontweight="bold", zorder=5)
    ax.text(8.62, 8.53, "Fémur · Pie · Lumbar", ha="center", color="#d8b4fe", fontsize=8.8, zorder=5)
    # Chip central
    ax.add_patch(Rectangle((8.32, 7.15), 0.60, 0.55, facecolor="#0f172a", edgecolor="#94a3b8", lw=1.3, zorder=4))
    ax.text(8.62, 7.42, "BMI\n160", ha="center", va="center", color="white", fontsize=7.5, fontweight="bold", zorder=5)
    # 2 barrenos abajo
    ax.add_patch(Circle((7.55, 6.02), 0.16, facecolor="#111827", edgecolor="#e9d5ff", lw=1.5, zorder=4))
    ax.add_patch(Circle((9.70, 6.02), 0.16, facecolor="#111827", edgecolor="#e9d5ff", lw=1.5, zorder=4))
    ax.text(8.62, 5.98, "2 agujeros abajo", ha="center", color="#e9d5ff", fontsize=8, zorder=5)
    # Pines derecha (7 pines)
    for py in np.linspace(6.45, 8.20, 7):
        ax.add_patch(Circle((9.92, py), 0.06, facecolor="#fbbf24", zorder=5))
    ax.text(9.68, 8.28, "VIN..CS", ha="right", color="#fde68a", fontsize=7.5, zorder=5)
    # Flechas X, Y, Z exactas del PCB GY-BMI160
    draw_arrow(ax, 7.82, 6.55, 7.82, 7.35, color="#4ade80", lw=2.3)
    ax.text(7.78, 7.50, "+X (Arriba)", ha="center", color="#4ade80", fontsize=8.2, fontweight="bold", zorder=6)
    draw_arrow(ax, 7.82, 6.55, 7.25, 6.55, color="#38bdf8", lw=2.3)
    ax.text(7.50, 6.32, "+Y (Izq)", ha="center", color="#38bdf8", fontsize=8.2, fontweight="bold", zorder=6)
    ax.add_patch(Circle((7.82, 6.55), 0.10, facecolor="#f43f5e", edgecolor="white", lw=1.2, zorder=7))
    ax.text(8.58, 6.50, "⊙ +Z (Sale)", color="#fda4af", fontsize=8.5, fontweight="bold", zorder=6)

    # Tarjeta GY-BNO08X
    draw_rounded_box(ax, 10.45, 5.65, 2.95, 3.45, r=0.15, fc="#4a044e", ec="#f472b6", lw=2.0, z=3)
    ax.text(11.92, 8.82, "GY-BNO08X (Morado)", ha="center", color="#fce7f3", fontsize=10.5, fontweight="bold", zorder=5)
    ax.text(11.92, 8.53, "Nodo 1 — Tibia", ha="center", color="#fbcfe8", fontsize=8.8, zorder=5)
    ax.add_patch(Rectangle((11.55, 7.15), 0.75, 0.58, facecolor="#0f172a", edgecolor="#94a3b8", lw=1.3, zorder=4))
    ax.text(11.92, 7.44, "BNO\n085", ha="center", va="center", color="white", fontsize=7.5, fontweight="bold", zorder=5)
    # 2 barrenos arriba
    ax.add_patch(Circle((10.80, 8.20), 0.15, facecolor="#111827", edgecolor="#fbcfe8", lw=1.5, zorder=4))
    ax.add_patch(Circle((13.05, 8.20), 0.15, facecolor="#111827", edgecolor="#fbcfe8", lw=1.5, zorder=4))
    # Fila de 10 pines abajo
    for px in np.linspace(10.72, 13.12, 10):
        ax.add_patch(Circle((px, 5.95), 0.055, facecolor="#fbbf24", zorder=5))
    ax.text(11.92, 6.18, "Fila pines: VCC GND SCL SDA ADD CS..", ha="center", color="#fde68a", fontsize=7.2, zorder=5)
    # Flechas de ejes
    draw_arrow(ax, 11.15, 6.70, 11.15, 7.45, color="#4ade80", lw=2.3)
    ax.text(11.15, 7.58, "+X", ha="center", color="#4ade80", fontsize=8.5, fontweight="bold", zorder=6)
    draw_arrow(ax, 11.15, 6.70, 10.58, 6.70, color="#38bdf8", lw=2.3)
    ax.text(10.78, 6.46, "+Y", ha="center", color="#38bdf8", fontsize=8.5, fontweight="bold", zorder=6)
    ax.add_patch(Circle((11.15, 6.70), 0.10, facecolor="#f43f5e", edgecolor="white", lw=1.2, zorder=7))
    ax.text(11.88, 6.66, "⊙ +Z (Sale = +1g)", color="#fda4af", fontsize=8.5, fontweight="bold", zorder=6)

    # ---- PANEL DERECHO ABAJO: TABLA PRÁCTICA DE MONTAJE PARA DISEÑAR LA CAJA ----
    draw_rounded_box(ax, 6.8, 0.4, 6.9, 4.70, r=0.25, fc="#111827", ec="#334155", lw=1.6, z=1)
    ax.text(10.25, 4.75, "RESUMEN DE ORIENTACIÓN AL COLOCAR CADA MÓDULO", ha="center", va="center",
            color="#38bdf8", fontsize=11.2, fontweight="bold", zorder=5)

    rows = [
        ("NODO 2\nFémur", "Costado EXTERNO\ndel muslo derecho", "Base pegada a pierna\nTapa (+Z) hacia AFUERA", "Correa elástica Velcro\n25–30 mm + goma EVA", "#2563eb"),
        ("NODO 1\nTibia", "Costado EXTERNO\n4 cm arriba tobillo", "Base pegada a pierna\nTapa (+Z) hacia AFUERA", "Misma correa Velcro\n25 mm (zona ósea firme)", "#059669"),
        ("NODO 3\nPie", "Costado externo tenis\nO sobre el empeine*", "Lateral: +Z afuera (directo)\nEmpeine: +X hacia derecha*", "Clip en agujetas o\nVelcro al talón lateral", "#7c3aed"),
        ("NODO 0\nLumbar", "Espalda baja central\n(vértebras L4–L5)", "Base contra espalda\n+Y arriba, +X derecha", "Cinturón elástico tipo\ncangurera deportiva", "#0284c7"),
    ]

    y_top = 4.10
    for idx, (col1, col2, col3, col4, col_c) in enumerate(rows):
        yy = y_top - idx * 0.90
        draw_rounded_box(ax, 7.02, yy - 0.34, 6.46, 0.74, r=0.10, fc="#1e293b", ec=col_c, lw=1.4, z=2)
        ax.text(7.52, yy + 0.03, col1, ha="center", va="center", color="white", fontsize=8.8, fontweight="bold", zorder=5)
        ax.text(8.88, yy + 0.03, col2, ha="center", va="center", color="#cbd5e1", fontsize=8.2, zorder=5)
        ax.text(10.68, yy + 0.03, col3, ha="center", va="center", color="#bae6fd", fontsize=8.2, fontweight="bold", zorder=5)
        ax.text(12.48, yy + 0.03, col4, ha="center", va="center", color="#a7f3d0", fontsize=8.1, zorder=5)

    ax.text(
        10.25, 0.66,
        "*Nota: Al presionar 'TARAR 0°' con el deportista de pie quieto 2 s,\nel sistema compensa automáticamente cualquier inclinación inicial de montaje.",
        ha="center", va="center", color="#fde68a", fontsize=7.8, zorder=5
    )

    for folder in (OUT_DIR, ART_DIR):
        fig.savefig(os.path.join(folder, "guia_montaje_anatomico_4nodos.png"), dpi=200)
    plt.close(fig)


# ============================================================================
# LÁMINA 2: DISEÑO MECÁNICO DEL MÓDULO (ACOMODO INTERNO + AGARRE VELCRO / TENIS)
# ============================================================================
def build_sheet_2():
    fig = plt.figure(figsize=(14, 9.8), dpi=200, facecolor="#0b1120")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.89], facecolor="#0b1120")
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9.8)
    ax.axis("off")

    fig.text(
        0.5, 0.962,
        "KNTX (PC5) — DISEÑO INTERNO DEL MÓDULO SATÉLITE Y SISTEMA DE AGARRE (< 40 cm³, < 50 g)",
        ha="center", va="top", color="#f8fafc", fontsize=14.8, fontweight="bold"
    )
    fig.text(
        0.5, 0.930,
        "Un solo diseño de carcasa PETG sirve para los 3 Nodos Satélite (Tibia, Fémur y Pie)",
        ha="center", va="top", color="#94a3b8", fontsize=10.5
    )

    # ---- PANEL 1 (IZQUIERDA): VISTA SUPERIOR ABIERTA (ACOMODO INTERNO RECOMENDADO) ----
    draw_rounded_box(ax, 0.35, 0.45, 6.45, 8.75, r=0.25, fc="#111827", ec="#334155", lw=1.6, z=1)
    ax.text(3.58, 8.85, "1. ACOMODO INTERNO RECOMENDADO (VISTA EN PLANTA)", ha="center",
            color="#38bdf8", fontsize=11.2, fontweight="bold", zorder=5)
    ax.text(3.58, 8.50, "Medidas externas sugeridas: 48 × 36 × 21 mm = 36.3 cm³ (< 40 cm³ RP-05)",
            ha="center", color="#a7f3d0", fontsize=9.2, fontweight="bold", zorder=5)

    # Orejas pasacintas izquierda y derecha
    draw_rounded_box(ax, 0.82, 3.35, 0.58, 2.55, r=0.10, fc="#334155", ec="#94a3b8", lw=1.6, z=2)
    ax.add_patch(Rectangle((0.97, 3.55), 0.24, 2.15, facecolor="#0b1120", edgecolor="#38bdf8", lw=1.2, zorder=3))
    ax.text(0.92, 2.95, "Ranura\n26×3.5 mm", ha="center", color="#93c5fd", fontsize=7.8, zorder=5)

    draw_rounded_box(ax, 5.75, 3.35, 0.58, 2.55, r=0.10, fc="#334155", ec="#94a3b8", lw=1.6, z=2)
    ax.add_patch(Rectangle((5.94, 3.55), 0.24, 2.15, facecolor="#0b1120", edgecolor="#38bdf8", lw=1.2, zorder=3))
    ax.text(6.22, 2.95, "Ranura\n26×3.5 mm", ha="center", color="#93c5fd", fontsize=7.8, zorder=5)

    # Cuerpo principal de la carcasa PETG
    draw_rounded_box(ax, 1.42, 1.95, 4.30, 5.10, r=0.22, fc="#1e293b", ec="#38bdf8", lw=2.4, z=2)
    # Labio perimetral IP54
    draw_rounded_box(ax, 1.56, 2.09, 4.02, 4.82, r=0.16, fc="#0f172a", ec="#475569", lw=1.2, z=3)

    # Ventana superior para puerto de carga HW-373 y Switch ON/OFF (borde superior -> no entra sudor)
    ax.add_patch(Rectangle((2.15, 6.90), 0.95, 0.24, facecolor="#fbbf24", edgecolor="white", lw=1.2, zorder=6))
    ax.text(2.62, 7.36, "Puerto USB-C Carga\n(del HW-373)", ha="center", color="#fde68a", fontsize=8.3, fontweight="bold")

    ax.add_patch(Rectangle((4.10, 6.90), 0.78, 0.24, facecolor="#f43f5e", edgecolor="white", lw=1.2, zorder=6))
    ax.text(4.49, 7.36, "Switch\nON / OFF", ha="center", color="#fda4af", fontsize=8.3, fontweight="bold")

    # Módulo HW-373 adentro arriba-izquierda
    draw_rounded_box(ax, 1.78, 5.15, 1.72, 1.55, r=0.08, fc="#1d4ed8", ec="#93c5fd", lw=1.4, z=4)
    ax.text(2.64, 5.92, "HW-373\n(TP4056 + DW01A)\nCarga + Protección", ha="center", va="center",
            color="white", fontsize=8, fontweight="bold", zorder=5)

    # ESP32-C3 SuperMini arriba-derecha
    draw_rounded_box(ax, 3.72, 4.65, 1.62, 2.05, r=0.08, fc="#111827", ec="#cbd5e1", lw=1.4, z=4)
    ax.text(4.53, 5.68, "ESP32-C3\nSuperMini\n(Antena libre\nsin cobre debajo)", ha="center", va="center",
            color="#e2e8f0", fontsize=7.8, fontweight="bold", zorder=5)

    # Sensor IMU (BMI160 / BNO085) FIRME EN EL CENTRO-INFERIOR (atornillado/pegado rígido al piso!)
    draw_rounded_box(ax, 2.05, 2.35, 2.95, 1.95, r=0.08, fc="#581c87", ec="#e879f9", lw=2.0, z=4)
    ax.text(3.52, 3.42, "SENSOR IMU PLANO AL FONDO\n(GY-BMI160 o GY-BNO085)", ha="center", va="center",
            color="#fae8ff", fontsize=8.5, fontweight="bold", zorder=5)
    ax.text(3.52, 2.75, "Chip mirando hacia la TAPA (+Z afuera)\n¡Fijar rígido sin juego mecánico!", ha="center", va="center",
            color="#f5d0fe", fontsize=7.8, zorder=5)

    # Nota de apilado en 2 pisos
    ax.text(
        3.58, 1.15,
        "TRUCO COMPACTO (2 NIVELES):\n• Piso inferior (pegado a la base): Batería LiPo plana 3.7V (400–500 mAh) con cinta doble cara.\n• Piso superior (separador 3 mm): Placa perforada con ESP32-C3 + IMU rígido + HW-373.",
        ha="center", va="center", color="#cbd5e1", fontsize=8.5,
        bbox=dict(boxstyle="round,pad=0.38", fc="#1e293b", ec="#475569", lw=1.2), zorder=5
    )

    # ---- PANEL 2 (DERECHA ARRIBA): CORTE TRANSVERSAL + CORREA EN PIERNA ----
    draw_rounded_box(ax, 7.10, 4.95, 6.55, 4.25, r=0.25, fc="#111827", ec="#334155", lw=1.6, z=1)
    ax.text(10.38, 8.85, "2. CORTE LATERAL DEL AGARRE EN MUSLO Y TIBIA", ha="center",
            color="#4ade80", fontsize=11.2, fontweight="bold", zorder=5)

    # Sección de pierna curva abajo
    w_leg = Wedge((10.38, 3.85), 2.55, 52, 128, width=0.55, facecolor="#334155", edgecolor="#64748b", lw=1.5, zorder=2)
    ax.add_patch(w_leg)
    ax.text(10.38, 5.42, "Superficie de Muslo / Tibia", ha="center", color="#cbd5e1", fontsize=8.8, zorder=5)

    # Almohadilla antideslizante EVA 2 mm
    ax.add_patch(Rectangle((9.15, 6.32), 2.46, 0.20, facecolor="#f59e0b", edgecolor="#fde68a", lw=1.0, zorder=4))
    ax.text(12.68, 7.18, "Base Goma EVA 2 mm\n(Antideslizante sudor)", ha="center", va="center",
            color="#fde68a", fontsize=8, zorder=5)
    draw_arrow(ax, 12.10, 6.92, 11.66, 6.45, color="#fbbf24", lw=1.5)

    # Base carcasa con ligera curvatura cóncava + Tapa con labio IP54
    draw_rounded_box(ax, 9.05, 6.54, 2.66, 0.92, r=0.08, fc="#1e293b", ec="#38bdf8", lw=2.0, z=4)
    ax.text(10.38, 6.82, "LiPo (abajo) + PCB/IMU (arriba)", ha="center", color="#bae6fd", fontsize=8, fontweight="bold", zorder=5)
    draw_rounded_box(ax, 9.05, 7.48, 2.66, 0.30, r=0.06, fc="#0284c7", ec="#e0f2fe", lw=1.5, z=5)
    ax.text(10.38, 7.63, "Tapa Superior (Labio IP54 + 4 tornillos M2)", ha="center", color="white", fontsize=7.6, fontweight="bold", zorder=6)

    # Flecha +Z hacia arriba/afuera
    draw_arrow(ax, 10.38, 7.82, 10.38, 8.48, color="#f43f5e", lw=2.4)
    ax.text(11.35, 8.22, "+Z sale de la tapa\n(Eje de flexión)", ha="center", color="#fda4af", fontsize=8.3, fontweight="bold")

    # Bandas elásticas saliendo de las orejas laterales abrazando la pierna
    ax.plot([9.02, 8.15, 7.95], [6.72, 6.25, 5.55], color="#38bdf8", lw=4.0, zorder=3)
    ax.plot([11.74, 12.60, 12.80], [6.72, 6.25, 5.55], color="#38bdf8", lw=4.0, zorder=3)
    ax.text(8.05, 7.20, "Banda elástica\nVelcro 25 mm", ha="center", color="#7dd3fc", fontsize=8.3, fontweight="bold")

    # ---- PANEL 3 (DERECHA ABAJO): AGARRE EN TENIS PARA NODO 3 (PIE) ----
    draw_rounded_box(ax, 7.10, 0.45, 6.55, 4.25, r=0.25, fc="#111827", ec="#334155", lw=1.6, z=1)
    ax.text(10.38, 4.35, "3. SUJECIÓN EN CALZADO PARA NODO 3 (PIE) — CERO REBOTE", ha="center",
            color="#c084fc", fontsize=11.2, fontweight="bold", zorder=5)

    # Dibujo vista superior del empeine del tenis con agujetas pasando por las MISMAS orejas!
    draw_rounded_box(ax, 7.55, 1.05, 2.55, 2.75, r=0.45, fc="#1e293b", ec="#64748b", lw=2.0, z=2)
    ax.text(8.82, 3.52, "Punta del Tenis ↑", ha="center", color="#94a3b8", fontsize=8.2, zorder=4)
    # Agujetas cruzadas
    for ly in (1.55, 2.05, 2.55, 3.05):
        ax.plot([8.20, 9.45], [ly, ly + 0.18], color="#e2e8f0", lw=2.0, zorder=3)
        ax.plot([8.20, 9.45], [ly + 0.18, ly], color="#94a3b8", lw=1.6, zorder=3)

    # Misma carcasa montada sobre las agujetas!
    draw_rounded_box(ax, 8.22, 1.80, 1.20, 1.05, r=0.10, fc="#581c87", ec="#e879f9", lw=2.0, z=5)
    ax.text(8.82, 2.32, "MISMA\nCARCASA\nNodo 3", ha="center", va="center", color="white", fontsize=7.8, fontweight="bold", zorder=6)

    # Explicación clara a la derecha
    ax.text(
        11.85, 2.38,
        "¡NO necesitas otra carcasa!\n\n"
        "• Las MISMAS 2 ranuras laterales\n"
        "  donde entra el Velcro sirven\n"
        "  para pasar las AGUJETAS del\n"
        "  tenis por encima y apretar.\n\n"
        "• Si lo pones en el COSTADO\n"
        "  externo del tenis (con clip o\n"
        "  Velcro), comparte el mismo\n"
        "  EJE Z directo que Tibia/Fémur.\n"
        "• Si lo pones sobre el EMPEINE,\n"
        "  orienta el +X del BMI160 hacia\n"
        "  la derecha del pie.",
        ha="center", va="center", color="#e2e8f0", fontsize=8.3,
        bbox=dict(boxstyle="round,pad=0.38", fc="#1e1b2e", ec="#a855f7", lw=1.2), zorder=5
    )

    for folder in (OUT_DIR, ART_DIR):
        fig.savefig(os.path.join(folder, "diseno_modulo_agarre_carcasa.png"), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    build_sheet_1()
    build_sheet_2()
    print("Laminas generadas exitosamente.")
