#!/usr/bin/env python3
"""
Genera la Lámina 3: Boceto industrial a escala real (mm) del Gateway Central Lumbar (ESP32-S3),
basado en la placa real de 70.0 × 51.5 mm (16 mm sin switch, 21 mm hasta antes de cejas del KCD1).
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon, FancyArrowPatch, Wedge

OUT_DIR = r"c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU\docs\evidencias"
ART_DIR = r"C:\Users\yaely\.gemini\antigravity\brain\98a1cc97-11e7-4065-9b93-7f3e41d1753e"
os.makedirs(OUT_DIR, exist_ok=True)

PAPEL      = "#F1EFEA"
PAPEL_CARD = "#FAF9F6"
TINTA      = "#111111"
TINTA_MID  = "#22252A"
PETROLEO   = "#0F4C5C"
PETROLEO_D = "#0A3742"
TRAZO      = "#5E9C9A"
NIEBLA     = "#CFE1DC"
GRIS_SUB   = "#5C6066"
BORDE      = "#D6D3CB"
ARCILLA    = "#C4561E"


def rbox(ax, x, y, w, h, r=0.18, fc=PAPEL_CARD, ec=BORDE, lw=1.4, alpha=1.0, z=2):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, alpha=alpha, zorder=z
    ))


def dim_arrow(ax, x1, y1, x2, y2, label, text_dx=0, text_dy=0, color=PETROLEO_D, fontsize=8.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<->",
                                 mutation_scale=10, linewidth=1.3, color=color, zorder=8))
    mx, my = (x1 + x2) / 2.0 + text_dx, (y1 + y2) / 2.0 + text_dy
    ax.text(mx, my, label, ha="center", va="center", color=color, fontsize=fontsize,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.15", fc=PAPEL_CARD, ec="none", alpha=0.92), zorder=9)


def render_3d_gateway(ax3d):
    """Render 3D polar continuo del Gateway Lumbar (75 x 56.5 x 24 mm) en Edición Sigilo + Petróleo."""
    n_r, n_t = 36, 160
    r = np.linspace(0.0, 1.0, n_r)
    theta = np.linspace(0.0, 2.0 * np.pi, n_t)
    R, TH = np.meshgrid(r, theta)
    ct, st = np.cos(TH), np.sin(TH)
    r_sup = (np.abs(ct) ** 5 + np.abs(st) ** 5) ** (-1.0 / 5.0)

    # Largo X = 75 mm (±37.5), Ancho Y = 56.5 mm (±28.25)
    X = 37.5 * R * r_sup * ct
    Y = 28.25 * R * r_sup * st

    # Pendiente ergonómica: más alta del lado del switch KCD1 (X < 0, 24.5 mm), desciende suave hacia HW-373/antena (X > 0, 19.5 mm)
    u_norm = X / 37.5
    slope = 22.0 - 2.3 * u_norm
    t_bevel = np.clip((R - 0.82) / 0.18, 0.0, 1.0)
    bevel_h = 3.0 * (1.0 - np.sqrt(1.0 - t_bevel ** 2))
    Z_top = slope - bevel_h

    xb, yb = X[:, -1], Y[:, -1]
    z_top_rim = Z_top[:, -1]
    z_seam = 9.5 * np.ones_like(xb)
    # Curvatura lumbar sutil a lo largo de X
    z_bot_curve = 1.8 * (xb / 37.5) ** 2

    ls = LightSource(azdeg=315, altdeg=50)
    Xb = np.vstack([xb, xb])
    Yb = np.vstack([yb, yb])

    ax3d.plot_surface(Xb, Yb, np.vstack([z_bot_curve, z_seam]),
                      color="#101214", shade=True, lightsource=ls, linewidth=0, antialiased=True)
    ax3d.plot_surface(Xb, Yb, np.vstack([z_seam, z_top_rim]),
                      color="#1E2227", shade=True, lightsource=ls, linewidth=0, antialiased=True)
    ax3d.plot_surface(X, Y, Z_top,
                      color="#1E2227", shade=True, lightsource=ls, linewidth=0, antialiased=True, rstride=1, cstride=1)

    # Junta perimetral IP54 en Petróleo
    ax3d.plot(xb, yb, z_seam + 0.12, color="#3E8E9E", lw=2.0, alpha=0.92, zorder=8)

    # Marco Petróleo + tecla KCD1 embutida (lado superior-centro-derecha según tu foto!)
    cx = np.array([-26.0, -6.0, -6.0, -26.0, -26.0])
    cy = np.array([1.0, 1.0, 14.5, 14.5, 1.0])
    cz = 22.0 - 2.3 * (cx / 37.5) + 0.35
    ax3d.plot(cx, cy, cz, color="#3E8E9E", lw=3.0, zorder=9)

    xs = np.linspace(-24.8, -7.2, 10)
    ys = np.linspace(2.2, 13.3, 8)
    XS, YS = np.meshgrid(xs, ys)
    ZS = (22.0 - 2.3 * (XS / 37.5)) + 0.25 + 1.0 * ((XS + 16.0) / 8.8)
    ax3d.plot_surface(XS, YS, ZS, color="#121417", shade=True, lightsource=ls, linewidth=0, zorder=10)

    # Puerto USB-C de carga HW-373 en cara derecha (+X = 37.5, zona inferior-derecha de la foto)
    uy = np.linspace(6.0, 16.5, 10)
    uz = np.linspace(10.5, 14.2, 6)
    UY, UZ = np.meshgrid(uy, uz)
    UX = np.full_like(UY, 37.65)
    ax3d.plot_surface(UX, UY, UZ, color="#0A0C0F", shade=False, linewidth=0, zorder=10)

    # Marca discreta KNTX · HUB
    ax3d.text(14.5, -5.0, 21.3, "KNTX · HUB", color="#8FD0C8",
              fontsize=9.5, fontweight="bold", ha="center", va="center", zorder=11)

    ax3d.set_xlim(-42, 42)
    ax3d.set_ylim(-36, 36)
    ax3d.set_zlim(0, 32)
    ax3d.set_box_aspect((1.22, 1.0, 0.48))
    ax3d.view_init(elev=27, azim=-44)
    ax3d.axis("off")
    ax3d.set_facecolor(PAPEL_CARD)

    ax3d.text2D(0.5, 0.95, "GATEWAY LUMBAR ESP32-S3 · VISTA 3D A ESCALA",
                transform=ax3d.transAxes, ha="center", va="top", color=TINTA, fontsize=11.0, fontweight="bold")
    ax3d.text2D(0.5, 0.88, "~75 × 56.5 × 24 mm ext. · Más delgado que los satélites (16 mm base + 21 mm switch)",
                transform=ax3d.transAxes, ha="center", va="top", color=GRIS_SUB, fontsize=8.4)


def build_gateway_sheet():
    fig = plt.figure(figsize=(14.5, 9.4), dpi=200, facecolor=PAPEL)

    fig.text(0.035, 0.96, "KNTX · BOCETO CARCASA GATEWAY CENTRAL LUMBAR (ESP32-S3 + BMI160)",
             color=TINTA, fontsize=15.0, fontweight="bold", ha="left", va="top")
    fig.text(0.035, 0.925,
             "Placa real cortada: 70.0 × 51.5 mm · Grosor 16 mm (21 mm con KCD1)  |  Acceso directo a USB-C Datos (COM4) y USB-C Carga (HW-373)",
             color=PETROLEO, fontsize=9.6, fontweight="bold", ha="left", va="top")

    # Izquierda arriba: Render 3D del Gateway
    ax3d = fig.add_axes([0.035, 0.44, 0.48, 0.45], projection="3d", facecolor=PAPEL_CARD)
    render_3d_gateway(ax3d)

    # Derecha arriba + fila inferior en ejes 2D limpios
    ax = fig.add_axes([0.035, 0.03, 0.93, 0.86], facecolor="none")
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9.0)
    ax.axis("off")

    # Panel Derecho Arriba: Mapa de puertos y distribución exacta basada en tu foto
    rbox(ax, 7.45, 4.30, 6.50, 4.65, r=0.24, fc=PAPEL_CARD, ec=BORDE, lw=1.4, z=1)
    ax.text(10.70, 8.62, "DISTRIBUCIÓN DE PUERTOS (SEGÚN TU FOTO REAL)", ha="center",
            color=TINTA, fontsize=10.6, fontweight="bold")
    ax.text(10.70, 8.28, "Acceso sin abrir la caja tanto para PC (COM4) como para carga (HW-373)",
            ha="center", color=GRIS_SUB, fontsize=8.2)

    # Placa 70 x 51.5 mm horizontal para mejor lectura (Izq = 2 USB-C de S3, Der = USB-C de HW-373 + Antena)
    rbox(ax, 8.35, 5.20, 4.65, 2.55, r=0.06, fc="#E8DFC5", ec="#8C7B52", lw=1.6, z=3)
    dim_arrow(ax, 8.35, 4.86, 13.00, 4.86, "70.0 mm (cortada al ras de los USB-C)", text_dy=-0.16, fontsize=7.8)
    dim_arrow(ax, 7.98, 5.20, 7.98, 7.75, "51.5 mm", text_dx=-0.18, fontsize=7.8)

    # ESP32-S3 (franja inferior en vista horizontal = izquierda en tu foto vertical)
    rbox(ax, 8.42, 5.28, 3.80, 1.22, r=0.05, fc="#181A1D", ec="#475569", lw=1.2, z=4)
    ax.text(10.30, 5.88, "ESP32-S3 N16R8", ha="center", va="center", color="#E2E8F0", fontsize=7.8, fontweight="bold", zorder=6)
    # 2 USB-C de S3 en borde izquierdo
    ax.add_patch(Rectangle((8.26, 5.42), 0.24, 0.36, facecolor="#CBD5E1", edgecolor=TINTA, lw=1.0, zorder=6))
    ax.add_patch(Rectangle((8.26, 5.98), 0.24, 0.36, facecolor="#CBD5E1", edgecolor=TINTA, lw=1.0, zorder=6))
    ax.text(8.92, 7.96, "← 2× USB-C S3 (ventana COM4)", ha="left", color=PETROLEO_D, fontsize=7.5, fontweight="bold", zorder=7)
    # Antena S3 a la derecha (sin metal cerca)
    ax.add_patch(Rectangle((12.22, 5.42), 0.56, 0.92, facecolor="#2B2D30", edgecolor=TRAZO, lw=1.1, zorder=5))
    ax.text(12.50, 5.88, "ANT", ha="center", va="center", color="#8FD0C8", fontsize=6.6, fontweight="bold", zorder=6)

    # Switch KCD1 arriba-izquierda (junto al borde del S3)
    rbox(ax, 8.65, 6.45, 1.38, 0.88, r=0.05, fc=TINTA_MID, ec=PETROLEO, lw=1.8, z=6)
    ax.text(9.34, 6.89, "KCD1\nI   O", ha="center", va="center", color="white", fontsize=8.0, fontweight="bold", zorder=7)

    # BMI160 morado arriba-centro
    rbox(ax, 10.12, 6.82, 0.82, 0.72, r=0.04, fc="#581C87", ec="#C084FC", lw=1.1, z=5)
    ax.text(10.53, 7.18, "BMI160", ha="center", va="center", color="white", fontsize=6.4, fontweight="bold", zorder=6)

    # HW-373 arriba-derecha con USB-C al borde derecho
    rbox(ax, 11.45, 6.62, 1.48, 0.92, r=0.05, fc=PETROLEO, ec=PETROLEO_D, lw=1.1, z=5)
    ax.text(12.05, 7.08, "HW-373", ha="center", va="center", color="white", fontsize=7.0, fontweight="bold", zorder=6)
    ax.add_patch(Rectangle((12.82, 6.88), 0.28, 0.40, facecolor="#CBD5E1", edgecolor=TINTA, lw=1.0, zorder=6))
    ax.text(13.45, 7.08, "USB-C\nCarga", ha="center", color=ARCILLA, fontsize=7.2, fontweight="bold", zorder=7)

    # Panel Inferior Completo: 3 detalles clave del montaje lumbar (L4-L5)
    rbox(ax, 0.0, 0.08, 13.95, 3.85, r=0.24, fc=PAPEL_CARD, ec=BORDE, lw=1.4, z=1)
    ax.text(6.98, 3.60, "MONTAJE LUMBAR (ESPALDA BAJA L4–L5) — FIRME, DISCRETO Y SIN REBOTE",
            ha="center", color=TINTA, fontsize=10.8, fontweight="bold")

    cols = [
        ("1. CINTURÓN ELÁSTICO 35–40 mm",
         "Dos puentes integrados al ras en la\nbase (misma idea que los satélites,\npero más anchos) para pasar una\ncinta elástica de cintura deportiva\no enganchar al resorte del short.",
         PETROLEO),
        ("2. DOS VENTANAS USB-C CLARAS",
         "• Extremo 1: ventana doble para los\n  USB-C de la S3 (conectas COM4 a\n  tu laptop sin desarmar la caja).\n• Extremo 2: ventana USB-C de carga\n  del HW-373 + mirilla LED Rojo/Azul.",
         PETROLEO_D),
        ("3. ZONA DE ANTENA + ANTI-DESLIZ",
         "• Sin tornillos ni metal junto a la\n  antena Wi-Fi/BLE de la S3 para\n  garantizar 100 Hz sin caídas.\n• Base con almohadilla EVA 2 mm\n  embutida para cero movimiento.",
         TRAZO),
    ]
    for i, (ct, cbody, ccol) in enumerate(cols):
        cx = 0.35 + i * 4.52
        rbox(ax, cx, 0.42, 4.22, 2.86, r=0.16, fc=PAPEL, ec=ccol, lw=1.5, z=3)
        ax.text(cx + 2.11, 2.94, ct, ha="center", va="center", color=ccol, fontsize=9.0, fontweight="bold", zorder=5)
        ax.text(cx + 2.11, 1.62, cbody, ha="center", va="center", color=TINTA, fontsize=8.3, zorder=5)

    for folder in (OUT_DIR, ART_DIR):
        fig.savefig(os.path.join(folder, "boceto_carcasa_gateway_s3.png"), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    build_gateway_sheet()
    print("Boceto Gateway S3 generado.")
