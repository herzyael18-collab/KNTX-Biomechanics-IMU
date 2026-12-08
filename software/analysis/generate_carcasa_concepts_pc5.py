#!/usr/bin/env python3
"""
Genera 2 láminas de boceto industrial a escala real (mm) para la carcasa ergonómica KNTX (PC5),
alineadas con la identidad de marca Editorial Petróleo (#F1EFEA papel, #111111 tinta, #0F4C5C petróleo).

Incluye:
  1. boceto_carcasa_kntx_propuestas.png -> Renders 3D sombreados de las 2 ediciones (Sigilo vs Editorial)
                                           + perfil ergonómico inclinado + vista de montaje en pierna/tenis.
  2. boceto_carcasa_kntx_ensamble_corte.png -> Solución mecánica al switch KCD1 fijo (tapa de caída vertical
                                               con bisel embutido SIN ranura lateral floja) + agarre antideslizante
                                               con canales ocultos al ras y almohadilla EVA.
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon, FancyArrowPatch, Wedge

OUT_DIR = r"c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU\docs\evidencias"
ART_DIR = r"C:\Users\yaely\.gemini\antigravity\brain\98a1cc97-11e7-4065-9b93-7f3e41d1753e"
os.makedirs(OUT_DIR, exist_ok=True)

# Paleta oficial KNTX v2 (KNTX_App_Diseno_v1.md)
PAPEL      = "#F1EFEA"
PAPEL_CARD = "#FAF9F6"
TINTA      = "#111111"
TINTA_MID  = "#2B2D30"
PETROLEO   = "#0F4C5C"
PETROLEO_D = "#0A3742"
TRAZO      = "#5E9C9A"
NIEBLA     = "#CFE1DC"
GRIS_SUB   = "#5C6066"
BORDE      = "#D6D3CB"
ARCILLA    = "#C4561E"


def rbox(ax, x, y, w, h, r=0.18, fc=PAPEL_CARD, ec=BORDE, lw=1.4, alpha=1.0, z=2):
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, alpha=alpha, zorder=z
    )
    ax.add_patch(p)
    return p


def arrow(ax, x1, y1, x2, y2, color=PETROLEO, lw=1.8, style="-|>", z=7):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=12, linewidth=lw, color=color, zorder=z))


def dim_arrow(ax, x1, y1, x2, y2, label, text_dx=0, text_dy=0, color=PETROLEO_D, fontsize=8.5):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<->",
                                 mutation_scale=10, linewidth=1.3, color=color, zorder=8))
    mx, my = (x1 + x2) / 2.0 + text_dx, (y1 + y2) / 2.0 + text_dy
    ax.text(mx, my, label, ha="center", va="center", color=color, fontsize=fontsize,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.16", fc=PAPEL_CARD, ec="none", alpha=0.92), zorder=9)


def render_3d_pod(ax3d, top_color, base_color, ring_color, title_str, subtitle_str):
    """Renderiza una cápsula 3D polar continua sin grietas con pendiente ergonómica y switch embutido."""
    n_r, n_t = 36, 160
    r = np.linspace(0.0, 1.0, n_r)
    theta = np.linspace(0.0, 2.0 * np.pi, n_t)
    R, TH = np.meshgrid(r, theta)

    ct, st = np.cos(TH), np.sin(TH)
    # Superelipse n=5 suave (esquinas redondeadas estilo Braun/Whoop)
    r_sup = (np.abs(ct) ** 5 + np.abs(st) ** 5) ** (-1.0 / 5.0)
    X = 28.5 * R * r_sup * ct
    Y = 27.5 * R * r_sup * st

    # Pendiente ergonómica: más alta en el switch (izq, 26 mm), más baja en el USB-C (der, 21 mm)
    u_norm = X / 28.5
    slope = 23.8 - 2.3 * u_norm
    # Bisel perimetral continuo de R=0.84 a R=1.0 -> se une EXACTAMENTE con z_top_rim en R=1.0!
    t_bevel = np.clip((R - 0.82) / 0.18, 0.0, 1.0)
    bevel_h = 3.2 * (1.0 - np.sqrt(1.0 - t_bevel ** 2))
    Z_top = slope - bevel_h

    # Borde perimetral exacto (R = 1.0)
    xb = X[:, -1]
    yb = Y[:, -1]
    z_top_rim = Z_top[:, -1]
    z_seam = 10.5 * np.ones_like(xb)
    z_bot_curve = 2.4 * (yb / 27.5) ** 2

    ls = LightSource(azdeg=315, altdeg=50)

    # 1. Pared base inferior (base_color)
    Xb = np.vstack([xb, xb])
    Yb = np.vstack([yb, yb])
    ax3d.plot_surface(Xb, Yb, np.vstack([z_bot_curve, z_seam]),
                      color=base_color, shade=True, lightsource=ls, linewidth=0, antialiased=True)

    # 2. Pared lateral superior (top_color) — unión exacta con Z_top[:, -1]
    ax3d.plot_surface(Xb, Yb, np.vstack([z_seam, z_top_rim]),
                      color=top_color, shade=True, lightsource=ls, linewidth=0, antialiased=True)

    # 3. Tapa superior continua (cero grietas!)
    ax3d.plot_surface(X, Y, Z_top,
                      color=top_color, shade=True, lightsource=ls, linewidth=0, antialiased=True, rstride=1, cstride=1)

    # 4. Línea perimetral de junta IP54 en Petróleo
    ax3d.plot(xb, yb, z_seam + 0.12, color=ring_color, lw=2.0, alpha=0.92, zorder=8)

    # 5. Marco acento Petróleo embutido alrededor del switch KCD1
    cx = np.array([-21.2, -1.8, -1.8, -21.2, -21.2])
    cy = np.array([-8.0, -8.0, 8.0, 8.0, -8.0])
    cz = 23.8 - 2.3 * (cx / 28.5) + 0.35
    ax3d.plot(cx, cy, cz, color=ring_color, lw=3.2, zorder=9)

    # 6. Tecla balancín KCD1 negra mate embutida (I / O)
    xs = np.linspace(-20.2, -2.8, 10)
    ys = np.linspace(-6.8, 6.8, 10)
    XS, YS = np.meshgrid(xs, ys)
    ZS = (23.8 - 2.3 * (XS / 28.5)) + 0.25 + 1.15 * ((XS + 11.5) / 8.7)
    ax3d.plot_surface(XS, YS, ZS, color="#141619", shade=True, lightsource=ls, linewidth=0, zorder=10)

    # 7. Puerto USB-C embutido en la cara derecha (X = +28.5)
    uy = np.linspace(-4.5, 4.5, 10)
    uz = np.linspace(11.6, 15.0, 6)
    UY, UZ = np.meshgrid(uy, uz)
    UX = np.full_like(UY, 28.65)
    ax3d.plot_surface(UX, UY, UZ, color="#0A0C0F", shade=False, linewidth=0, zorder=10)

    # 8. Marca minimalista KNTX en la zona plana derecha
    ax3d.text(12.8, 0.0, 23.3, "KNTX", color=ring_color if top_color != "#1D2024" else "#8FD0C8",
              fontsize=10, fontweight="bold", ha="center", va="center", zorder=11)

    ax3d.set_xlim(-33, 33)
    ax3d.set_ylim(-33, 33)
    ax3d.set_zlim(0, 32)
    ax3d.set_box_aspect((1.05, 1.0, 0.56))
    ax3d.view_init(elev=28, azim=-46)
    ax3d.axis("off")
    ax3d.set_facecolor(PAPEL_CARD)

    ax3d.text2D(0.5, 0.95, title_str, transform=ax3d.transAxes, ha="center", va="top",
                color=TINTA, fontsize=11.0, fontweight="bold")
    ax3d.text2D(0.5, 0.88, subtitle_str, transform=ax3d.transAxes, ha="center", va="top",
                color=GRIS_SUB, fontsize=8.5)


# ============================================================================
# LÁMINA 1: 2 PROPUESTAS DE DISEÑO INDUSTRIAL (STEALTH VS EDITORIAL) + MONTAJE
# ============================================================================
def build_concept_sheet_1():
    fig = plt.figure(figsize=(14.5, 9.8), dpi=200, facecolor=PAPEL)

    # Encabezado editorial estilo Braun / KNTX
    fig.text(0.035, 0.96, "KNTX · DISEÑO INDUSTRIAL DE CARCASA PORTÁTIL (BOCETO v1)",
             color=TINTA, fontsize=15.5, fontweight="bold", ha="left", va="top")
    fig.text(0.035, 0.925,
             "Identidad Laboratorio Editorial (Papel #F1EFEA · Tinta #111111 · Petróleo #0F4C5C)  |  Escala real: placa 52 × 50 mm",
             color=PETROLEO, fontsize=10, fontweight="bold", ha="left", va="top")
    fig.text(0.965, 0.955, "PROPUESTAS ANTES DE CAD", color=GRIS_SUB, fontsize=9,
             fontweight="bold", ha="right", va="top")

    # Panel A (Arriba-Izquierda): 3D Opción A — Edición Sigilo (Stealth Tinta + Petróleo)
    ax_a = fig.add_axes([0.035, 0.45, 0.455, 0.44], projection="3d", facecolor=PAPEL_CARD)
    render_3d_pod(
        ax_a,
        top_color="#1D2024",
        base_color="#101214",
        ring_color="#3E8E9E",
        title_str="OPCIÓN A · SIGILO (RECOMENDADA PARA PASAR DESAPERCIBIDO)",
        subtitle_str="PETG Negro Mate / Carbón (#111111) + collarín Petróleo (#0F4C5C) + marca en bajo relieve"
    )

    # Panel B (Arriba-Derecha): 3D Opción B — Edición Laboratorio Editorial (Papel + Tinta + Petróleo)
    ax_b = fig.add_axes([0.51, 0.45, 0.455, 0.44], projection="3d", facecolor=PAPEL_CARD)
    render_3d_pod(
        ax_b,
        top_color="#ECE9E2",
        base_color="#181A1D",
        ring_color=PETROLEO,
        title_str="OPCIÓN B · LABORATORIO EDITORIAL (BRAUN / DIETER RAMS)",
        subtitle_str="Tapa Papel Mate (#F1EFEA) + Base ergonómica Tinta (#111111) + marco switch Petróleo"
    )

    # Panel Inferior: 3 claves visuales del diseño (Perfil bajo inclinado, Agarre oculto sin orejas, Cómo se ve puesto)
    ax_bot = fig.add_axes([0.035, 0.035, 0.93, 0.39], facecolor=PAPEL)
    ax_bot.set_xlim(0, 14)
    ax_bot.set_ylim(0, 4.4)
    ax_bot.axis("off")

    # Tarjeta 1: Truco visual para que NO se vea tosco a pesar de los 25 mm del switch
    rbox(ax_bot, 0.0, 0.1, 4.45, 4.2, r=0.22, fc=PAPEL_CARD, ec=BORDE, lw=1.4)
    ax_bot.text(2.22, 3.92, "1. PERFIL ASIMÉTRICO DE BAJO IMPACTO", ha="center",
                color=TINTA, fontsize=10, fontweight="bold")
    ax_bot.text(2.22, 3.58, "Disimula los 6 mm extra del switch sin hacer una caja cuadrada",
                ha="center", color=GRIS_SUB, fontsize=8.0)

    # Perfil comparativo (Caja cuadrada fea punteada vs Perfil esculpido KNTX)
    ax_bot.plot([0.65, 3.80, 3.80, 0.65, 0.65], [1.25, 1.25, 2.95, 2.95, 1.25],
                color="#B8B4AC", ls="--", lw=1.2, zorder=3)
    ax_bot.text(3.35, 3.06, "Caja brick (28 mm)", color="#8A867E", fontsize=7.5, ha="center")

    # Silueta aerodinámica KNTX (esculpida de 26.5 mm en switch a 21 mm en USB-C)
    pod_prof = Polygon([
        (0.75, 1.32), (3.72, 1.32), (3.80, 1.55), (3.72, 2.42),
        (3.45, 2.52), (1.05, 2.86), (0.72, 2.74), (0.68, 1.52)
    ], closed=True, facecolor=TINTA_MID, edgecolor=PETROLEO, lw=2.0, zorder=4)
    ax_bot.add_patch(pod_prof)
    # Switch embutido al ras del bisel
    ax_bot.add_patch(Polygon([(1.08, 2.84), (1.88, 2.76), (1.88, 2.94), (1.22, 2.88)],
                             closed=True, facecolor=PETROLEO, edgecolor="white", lw=1.0, zorder=5))
    ax_bot.text(1.48, 3.12, "Switch embutido\n(no se acciona por roce)", ha="center", color=PETROLEO_D, fontsize=7.6, fontweight="bold")
    # Puerto USB-C lateral derecho
    ax_bot.add_patch(Rectangle((3.64, 1.72), 0.16, 0.34, facecolor="#8FD0C8", edgecolor=TINTA, lw=0.8, zorder=5))
    ax_bot.text(3.40, 2.15, "USB-C\nal ras", ha="center", color="#F1EFEA", fontsize=7.2, fontweight="bold", zorder=6)

    dim_arrow(ax_bot, 0.45, 1.32, 0.45, 2.86, "26 mm", text_dx=-0.12, fontsize=7.5)
    dim_arrow(ax_bot, 4.02, 1.32, 4.02, 2.48, "21 mm", text_dx=0.14, fontsize=7.5)
    ax_bot.text(2.22, 0.62, "Esquinas R=6 mm + bisel superior 45°:\nvisualmente se percibe un 35% más delgado.",
                ha="center", va="center", color=TINTA, fontsize=8.1,
                bbox=dict(boxstyle="round,pad=0.25", fc=NIEBLA, ec="none"))

    # Tarjeta 2: Sistema de Agarre Antideslizante SIN orejas estorbosas
    rbox(ax_bot, 4.75, 0.1, 4.50, 4.2, r=0.22, fc=PAPEL_CARD, ec=BORDE, lw=1.4)
    ax_bot.text(7.00, 3.92, "2. AGARRE OCULTO ANTIDESLIZANTE", ha="center",
                color=TINTA, fontsize=10, fontweight="bold")
    ax_bot.text(7.00, 3.58, "Cero orejas sobresaliendo · No resbala ni rebota al correr",
                ha="center", color=GRIS_SUB, fontsize=8.0)

    # Sección pierna + base curva + cinta pasando POR DENTRO de la base
    w_leg = Wedge((7.0, -0.35), 2.15, 52, 128, width=0.42, facecolor="#DDD9D0", edgecolor="#9A968E", lw=1.3, zorder=2)
    ax_bot.add_patch(w_leg)
    ax_bot.text(7.0, 1.54, "Piel / Malla deportiva", ha="center", color=GRIS_SUB, fontsize=7.8, zorder=4)

    # Goma EVA / Silicón antideslizante embutida 1.5 mm
    ax_bot.add_patch(Rectangle((5.92, 1.76), 2.16, 0.14, facecolor=PETROLEO, edgecolor=PETROLEO_D, lw=1.0, zorder=4))
    # Carcasa abrazando
    rbox(ax_bot, 5.68, 1.90, 2.64, 1.12, r=0.18, fc=TINTA_MID, ec=TINTA, lw=1.6, z=4)
    ax_bot.text(7.00, 2.52, "Módulo KNTX\n(57 × 55 mm ext.)", ha="center", va="center",
                color=PAPEL, fontsize=8.0, fontweight="bold", zorder=6)

    # Canales pasacintas OCULTOS dentro del espesor inferior de la base (izquierda y derecha)
    ax_bot.add_patch(Rectangle((5.76, 1.94), 0.22, 0.24, facecolor=PAPEL, edgecolor=TRAZO, lw=1.1, zorder=5))
    ax_bot.add_patch(Rectangle((8.02, 1.94), 0.22, 0.24, facecolor=PAPEL, edgecolor=TRAZO, lw=1.1, zorder=5))
    # Cinta elástica pasando por dentro y apretando contra la pierna
    ax_bot.plot([5.86, 5.15, 4.98], [2.04, 1.62, 1.05], color=PETROLEO, lw=4.2, zorder=5)
    ax_bot.plot([8.14, 8.85, 9.02], [2.04, 1.62, 1.05], color=PETROLEO, lw=4.2, zorder=5)
    ax_bot.plot([5.86, 8.14], [1.83, 1.83], color=PETROLEO, lw=2.8, ls=":", zorder=5)

    arrow(ax_bot, 5.25, 2.75, 5.82, 2.16, color=PETROLEO, lw=1.4)
    ax_bot.text(5.28, 3.05, "Puente interno\n(cinta 25 mm)", ha="center", color=PETROLEO_D, fontsize=7.5, fontweight="bold")
    arrow(ax_bot, 8.65, 2.75, 8.05, 1.83, color=ARCILLA, lw=1.4)
    ax_bot.text(8.62, 3.05, "Pad EVA / Silicón\n(fricción en sudor)", ha="center", color=ARCILLA, fontsize=7.5, fontweight="bold")

    ax_bot.text(7.00, 0.56, "Al pasar la cinta POR DENTRO de la base, al apretar el Velcro\nel módulo se prensa hacia adentro sin balancearse.",
                ha="center", va="center", color=TINTA, fontsize=8.0,
                bbox=dict(boxstyle="round,pad=0.25", fc=NIEBLA, ec="none"))

    # Tarjeta 3: Escala real en cuerpo (Pierna + Tenis)
    rbox(ax_bot, 9.55, 0.1, 4.45, 4.2, r=0.22, fc=PAPEL_CARD, ec=BORDE, lw=1.4)
    ax_bot.text(11.78, 3.92, "3. PRESENCIA DISCRETA EN USO REAL", ha="center",
                color=TINTA, fontsize=10, fontweight="bold")
    ax_bot.text(11.78, 3.58, "Proporción real (~5.7 cm) vs pierna y tenis de corredor",
                ha="center", color=GRIS_SUB, fontsize=8.0)

    # Pierna estilizada (tibia + tenis) a escala proporcional
    leg_p = Polygon([(10.55, 3.35), (11.35, 3.35), (11.12, 1.35), (10.52, 1.35)],
                    closed=True, facecolor="#E4E1D9", edgecolor="#8F8B83", lw=1.4, zorder=2)
    shoe_p = Polygon([(10.48, 1.38), (10.22, 0.85), (12.25, 0.85), (12.18, 1.15), (11.18, 1.42)],
                     closed=True, facecolor="#2B2D30", edgecolor=TINTA, lw=1.5, zorder=3)
    ax_bot.add_patch(leg_p)
    ax_bot.add_patch(shoe_p)
    # Correa + Pod discreto en Tibia
    ax_bot.add_patch(Rectangle((10.51, 1.92), 0.70, 0.24, facecolor=TINTA, zorder=4))
    rbox(ax_bot, 10.68, 1.82, 0.36, 0.44, r=0.08, fc=TINTA_MID, ec=PETROLEO, lw=1.6, z=5)
    # Pod discreto en Empeine (agujetas pasando por los mismos puentes internos)
    rbox(ax_bot, 11.32, 1.16, 0.40, 0.22, r=0.06, fc=TINTA_MID, ec=PETROLEO, lw=1.5, z=5)

    ax_bot.text(12.75, 2.55, "En Negro Mate:\nse confunde con\nla cinta elástica\ny parece un pod\ncomercial tipo\nStryd / Whoop.",
                ha="center", va="center", color=TINTA, fontsize=8.2,
                bbox=dict(boxstyle="round,pad=0.30", fc=NIEBLA, ec="none"))

    ax_bot.text(11.78, 0.48, "Mismo pod en Muslo, Tibia y Empeine (agujetas).",
                ha="center", color=PETROLEO_D, fontsize=8.0, fontweight="bold")

    for folder in (OUT_DIR, ART_DIR):
        fig.savefig(os.path.join(folder, "boceto_carcasa_kntx_propuestas.png"), dpi=200)
    plt.close(fig)


# ============================================================================
# LÁMINA 2: SOLUCIÓN MECÁNICA AL SWITCH FIJO (TAPA CAÍDA VERTICAL + CORTE)
# ============================================================================
def build_concept_sheet_2():
    fig = plt.figure(figsize=(14.5, 9.5), dpi=200, facecolor=PAPEL)
    ax = fig.add_axes([0.025, 0.025, 0.95, 0.88], facecolor=PAPEL)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    fig.text(0.035, 0.96, "KNTX · ARQUITECTURA MECÁNICA SIN PIEZAS SUELTAS (SOLUCIÓN AL SWITCH KCD1 FIJO)",
             color=TINTA, fontsize=14.8, fontweight="bold", ha="left", va="top")
    fig.text(0.035, 0.925,
             "En lugar de una ranura lateral con tapa floja, la carcasa se divide en 2 piezas limpias: Cuna Ergonómica + Tapa Envolvente Superior",
             color=PETROLEO, fontsize=9.8, fontweight="bold", ha="left", va="top")

    # ---- PANEL IZQUIERDO: CORTE DE ENSAMBLE VERTICAL (CÓMO ENTRA EL SWITCH CON SUS CEJAS!) ----
    rbox(ax, 0.15, 0.3, 6.75, 8.6, r=0.25, fc=PAPEL_CARD, ec=BORDE, lw=1.5, z=1)
    ax.text(3.52, 8.55, "1. POR QUÉ NO NECESITAS RANURA LATERAL", ha="center",
            color=TINTA, fontsize=11.2, fontweight="bold")
    ax.text(3.52, 8.20, "La tapa baja desde ARRIBA con un collarín embutido que libra las cejas del KCD1",
            ha="center", color=GRIS_SUB, fontsize=8.6)

    # Tapa superior bajando (en posición semi-explosiva arriba)
    # Perfil exterior tapa
    lid_x = [1.05, 1.05, 1.35, 2.10, 2.10, 3.65, 3.65, 5.75, 6.05, 6.05, 5.82, 5.82, 3.85, 3.85, 1.90, 1.90, 1.28, 1.28]
    lid_y = [6.05, 7.25, 7.50, 7.45, 7.05, 7.05, 7.36, 7.12, 6.88, 6.05, 6.05, 6.82, 7.04, 6.82, 6.82, 7.18, 7.18, 6.05]
    # Dibujamos tapa superior simplificada pero ultra clara (sección transversal izquierda y derecha de la ventana del switch)
    rbox(ax, 1.00, 6.10, 1.15, 1.32, r=0.14, fc=TINTA_MID, ec=TINTA, lw=1.6, z=4)
    rbox(ax, 3.55, 6.10, 2.48, 1.10, r=0.14, fc=TINTA_MID, ec=TINTA, lw=1.6, z=4)
    # Techo conector (visto en corte: ventana abierta entre x=2.15 y x=3.55 para el switch!)
    ax.plot([2.15, 3.55], [7.20, 7.20], color=PETROLEO, lw=2.2, ls=":", zorder=4)
    ax.text(2.85, 7.55, "Ventana 21.6 × 15.6 mm\n(holgura para el borde\nexterior + cejas)",
            ha="center", va="center", color=PETROLEO_D, fontsize=8.2, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.22", fc=NIEBLA, ec=PETROLEO, lw=1.0), zorder=7)
    ax.text(4.80, 6.65, "TAPA SUPERIOR\n(cae verticalmente)", ha="center", va="center",
            color=PAPEL, fontsize=8.8, fontweight="bold", zorder=6)

    # Flechas de descenso vertical de la tapa
    arrow(ax, 1.55, 5.95, 1.55, 5.25, color=PETROLEO, lw=2.4)
    arrow(ax, 5.15, 5.95, 5.15, 5.25, color=PETROLEO, lw=2.4)

    # Ensamble inferior: Placa 52x50 + Componentes + Batería + Switch KCD1 pegado fijo!
    # Cuna base ergonómica
    rbox(ax, 0.95, 2.15, 5.15, 1.25, r=0.18, fc="#2B2D30", ec=TINTA, lw=1.8, z=3)
    ax.text(3.52, 2.48, "BASE ERGONÓMICA CURVA (Cuna rígida + Labio IP54)", ha="center",
            color=PAPEL, fontsize=8.5, fontweight="bold", zorder=6)

    # Batería LiPo + Silicón en fondo
    rbox(ax, 1.35, 3.05, 4.35, 0.65, r=0.06, fc="#94A3B8", ec=TINTA, lw=1.2, z=4)
    ax.text(3.52, 3.37, "Batería LiPo + Silicón aislante (fondo)", ha="center", va="center",
            color=TINTA, fontsize=8.0, fontweight="bold", zorder=6)

    # Placa pre-perforada (52 mm)
    ax.add_patch(Rectangle((1.22, 3.72), 4.60, 0.18, facecolor="#D6C79C", edgecolor="#786A45", lw=1.2, zorder=5))
    ax.text(4.65, 3.81, "Placa 52 mm", ha="center", va="center", color=TINTA, fontsize=7.2, fontweight="bold", zorder=6)

    # Componentes (ESP32-C3 + IMU + HW-373 USB-C al borde derecho)
    rbox(ax, 1.45, 3.92, 1.95, 0.65, r=0.05, fc="#1E293B", ec="#64748B", lw=1.1, z=5)
    ax.text(2.42, 4.24, "ESP32-C3 + IMU", ha="center", va="center", color="white", fontsize=7.6, zorder=6)
    rbox(ax, 4.05, 3.92, 1.72, 0.58, r=0.05, fc=PETROLEO, ec=PETROLEO_D, lw=1.1, z=5)
    ax.text(4.85, 4.21, "HW-373", ha="center", va="center", color="white", fontsize=7.6, fontweight="bold", zorder=6)
    # Conector USB-C al borde derecho
    ax.add_patch(Rectangle((5.62, 4.08), 0.36, 0.28, facecolor="#CBD5E1", edgecolor=TINTA, lw=1.1, zorder=6))
    ax.text(5.78, 4.62, "USB-C\n(al ras)", ha="center", color=PETROLEO_D, fontsize=7.4, fontweight="bold", zorder=8)

    # Switch KCD1 pegado fijo arriba (con sus cejas laterales marcadas en naranja!)
    ax.add_patch(Rectangle((2.32, 4.58), 1.06, 0.92, facecolor="#1F2328", edgecolor=TINTA, lw=1.4, zorder=6))
    # Pestaña superior (flange) del KCD1
    ax.add_patch(Rectangle((2.18, 5.42), 1.34, 0.16, facecolor="#111111", edgecolor=TINTA, lw=1.2, zorder=7))
    # Tecla balancín
    ax.add_patch(Polygon([(2.38, 5.58), (3.32, 5.58), (3.26, 5.82), (2.52, 5.66)],
                         closed=True, facecolor="#33373D", edgecolor="white", lw=0.8, zorder=7))
    # Cejas laterales en Arcilla (destacadas!)
    ax.add_patch(Polygon([(2.32, 5.34), (2.18, 4.98), (2.32, 4.98)], closed=True, facecolor=ARCILLA, zorder=8))
    ax.add_patch(Polygon([(3.38, 5.34), (3.52, 4.98), (3.38, 4.98)], closed=True, facecolor=ARCILLA, zorder=8))
    arrow(ax, 1.55, 5.10, 2.15, 5.10, color=ARCILLA, lw=1.5)
    ax.text(1.12, 5.10, "Cejas\nKCD1", ha="center", va="center", color=ARCILLA, fontsize=7.6, fontweight="bold")

    # Cotas clave medidas por el usuario
    dim_arrow(ax, 6.45, 3.05, 6.45, 4.58, "19 mm", text_dx=0.0, text_dy=0.0, fontsize=7.8)
    dim_arrow(ax, 0.58, 3.05, 0.58, 5.80, "25 mm", text_dx=0.0, text_dy=0.0, fontsize=7.8)

    ax.text(
        3.52, 1.05,
        "VENTAJA CLAVE:\n"
        "• La tapa superior se coloca desde arriba en 1 segundo: la ventana libra\n"
        "  tanto las cejas como el borde del KCD1 (cero piezas sueltas que se pierdan).\n"
        "• El collarín de la tapa rodea el switch casi al ras: bloquea el agua/sudor\n"
        "  y evita apagados accidentales al rozar con la ropa o la otra pierna.",
        ha="center", va="center", color=TINTA, fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.35", fc=NIEBLA, ec=PETROLEO, lw=1.0), zorder=6
    )

    # ---- PANEL DERECHO ARRIBA: VISTA DE PLANTA Y QUÉ MEDIDAS EXACTAS CONFIRMAR ----
    rbox(ax, 7.15, 4.55, 6.70, 4.35, r=0.25, fc=PAPEL_CARD, ec=BORDE, lw=1.5, z=1)
    ax.text(10.50, 8.55, "2. COTAS EXACTAS QUE NECESITO PARA MODELAR EL .STL", ha="center",
            color=TINTA, fontsize=11.0, fontweight="bold")
    ax.text(10.50, 8.20, "Basado en tu foto (borde derecho = donde cortas la cinta 'Pie')",
            ha="center", color=GRIS_SUB, fontsize=8.5)

    # Esquema de tu placa vista desde arriba (52 x 50 mm)
    rbox(ax, 8.20, 5.10, 3.80, 2.75, r=0.06, fc="#E8DFC5", ec="#8C7B52", lw=1.6, z=3)
    dim_arrow(ax, 8.20, 4.82, 12.00, 4.82, "52 mm (ya cortada)", text_dy=-0.16, fontsize=8.0)
    dim_arrow(ax, 7.82, 5.10, 7.82, 7.85, "50 mm", text_dx=-0.26, fontsize=8.0)

    # Switch KCD1 izquierda-arriba/centro (como en tu foto!)
    rbox(ax, 8.35, 6.00, 1.55, 1.05, r=0.05, fc=TINTA_MID, ec=PETROLEO, lw=1.8, z=5)
    ax.text(9.12, 6.52, "KCD1\nI   O", ha="center", va="center", color="white", fontsize=8.5, fontweight="bold", zorder=6)

    # Cinta negra / HW-373 + USB-C en borde derecho
    ax.add_patch(Rectangle((10.05, 5.12), 1.15, 2.71, facecolor="#1F2328", alpha=0.82, zorder=4))
    rbox(ax, 11.42, 6.45, 0.58, 0.62, r=0.04, fc="#CBD5E1", ec=TINTA, lw=1.4, z=6)
    ax.text(11.71, 6.76, "USB-C", ha="center", va="center", color=TINTA, fontsize=6.6, fontweight="bold", zorder=7)

    # Cotas faltantes marcadas en color Arcilla (A, B, C, D)
    dim_arrow(ax, 8.20, 7.35, 8.35, 7.35, "A", text_dy=0.22, color=ARCILLA, fontsize=8.5)
    dim_arrow(ax, 9.12, 7.05, 9.12, 7.85, "B", text_dx=0.24, color=ARCILLA, fontsize=8.5)
    dim_arrow(ax, 12.22, 7.07, 12.22, 7.85, "C", text_dx=0.22, color=ARCILLA, fontsize=8.5)

    ax.text(
        13.10, 6.35,
        "Pásame solo:\n"
        "A = borde izq.\n    al switch\n"
        "B = borde sup.\n    al switch\n"
        "C = borde sup.\n    al USB-C\n"
        "D = medida\n    exterior de\n    la pestaña\n    del KCD1",
        ha="center", va="center", color=ARCILLA, fontsize=7.9, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.28", fc="#FDF3EE", ec=ARCILLA, lw=1.0), zorder=7
    )

    # ---- PANEL DERECHO ABAJO: CIERRE Y SUJECIÓN PARA LOS 3 SATÉLITES ----
    rbox(ax, 7.15, 0.30, 6.70, 4.00, r=0.25, fc=PAPEL_CARD, ec=BORDE, lw=1.5, z=1)
    ax.text(10.50, 3.92, "3. SUJECIÓN DEFINITIVA Y CIERRE LIMPIO", ha="center",
            color=TINTA, fontsize=11.0, fontweight="bold")

    cards = [
        ("MUSLO Y TIBIA", "Cinta elástica deportiva\n25 mm con Velcro +\nalmohadilla EVA 2 mm\npegada en la base curva.", PETROLEO),
        ("PIE (TENIS)", "Las mismas 2 ranuras\nocultas de la base\ndejarán pasar las\nagujetas del tenis.", PETROLEO_D),
        ("CIERRE DE TAPA", "Opción 1: 4 tornillos M2\nocultos desde abajo.\nOpción 2: Snap-fit a\npresión (sin tornillos).", TRAZO),
    ]
    for i, (t, body, col) in enumerate(cards):
        cx = 7.38 + i * 2.15
        rbox(ax, cx, 0.95, 1.98, 2.65, r=0.14, fc=PAPEL, ec=col, lw=1.5, z=3)
        ax.text(cx + 0.99, 3.25, t, ha="center", va="center", color=col, fontsize=8.4, fontweight="bold", zorder=5)
        ax.text(cx + 0.99, 2.02, body, ha="center", va="center", color=TINTA, fontsize=7.8, zorder=5)

    ax.text(10.50, 0.58,
            "Medidas externas estimadas (pared 2.0 mm): ~57 × 55 × 26 mm · Sin tornillos visibles arriba",
            ha="center", color=GRIS_SUB, fontsize=7.6, fontweight="bold")

    for folder in (OUT_DIR, ART_DIR):
        fig.savefig(os.path.join(folder, "boceto_carcasa_kntx_ensamble_corte.png"), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    build_concept_sheet_1()
    build_concept_sheet_2()
    print("Bocetos de carcasa KNTX generados correctamente.")
