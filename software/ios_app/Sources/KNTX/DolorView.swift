import SwiftUI

/// Marcar dolor a media carrera (lienzo · B-Dolor): 3 toques — dónde, cuánto y qué vas a hacer.
/// La carrera queda en pausa mientras está abierto. Lo cálido (arcilla) es solo para salud.
struct DolorView: View {
    let tiempo: TimeInterval
    let listo: (MarcaDolor?) -> Void

    static let zonas: [(nombre: String, x: CGFloat, y: CGFloat)] = [
        ("Cadera", 60, 22), ("Muslo", 62, 70), ("Rodilla", 64, 116),
        ("Espinilla", 66, 160), ("Tobillo", 68, 204), ("Pie", 70, 220),
    ]
    private static let silueta = SVGPath.path("M30 6 L90 6 L94 40 L80 112 L82 150 L78 200 L84 222 L54 224 L58 200 L52 150 L46 112 L28 40 Z")

    @State private var zona: Int?
    @State private var intensidad: Int?

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text("EN VIVO · \(formatoTiempo(tiempo)) · PAUSADO")
                Spacer()
                Button("CERRAR") { listo(nil) }.foregroundStyle(KX.tinta)
            }
            .font(KX.mono(12)).tracking(0.6)
            .padding(.horizontal, 20)
            .frame(height: 48)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text("3 TOQUES · SE GUARDA PARA TU FISIO")
                            .font(KX.mono(11)).tracking(0.6).foregroundStyle(KX.gris)
                        Text("¿DÓNDE TE DUELE?").font(KX.titulo(36))
                    }

                    HStack(alignment: .top, spacing: 14) {
                        mapaPierna.frame(width: 120, height: 230)
                        VStack(spacing: 6) {
                            ForEach(Self.zonas.indices, id: \.self) { i in
                                Button { zona = i } label: {
                                    Text(Self.zonas[i].nombre)
                                        .font(KX.texto(13, .medium))
                                        .frame(maxWidth: .infinity, alignment: .leading)
                                        .padding(.horizontal, 10)
                                        .frame(height: 34)
                                        .background(zona == i ? KX.arcilla : Color.clear)
                                        .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }

                    VStack(alignment: .leading, spacing: 6) {
                        HStack(alignment: .firstTextBaseline) {
                            Text("¿CUÁNTO? 0 = NADA · 10 = EL PEOR").font(KX.mono(11)).tracking(0.6)
                            Spacer()
                            Text(intensidad.map(String.init) ?? "—").font(KX.titulo(24))
                        }
                        HStack(spacing: 3) {
                            ForEach(0...10, id: \.self) { n in
                                Button { intensidad = n } label: {
                                    Text("\(n)")
                                        .font(KX.mono(13, medio: true))
                                        .frame(maxWidth: .infinity)
                                        .frame(height: 38)
                                        .foregroundStyle(intensidad == n ? KX.papel : KX.tinta)
                                        .background(intensidad == n ? KX.tinta : Color.clear)
                                        .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
                                }
                                .buttonStyle(.plain)
                                .accessibilityLabel("Dolor \(n)")
                            }
                        }
                    }

                    VStack(alignment: .leading, spacing: 8) {
                        Text("¿QUÉ VAS A HACER?").font(KX.mono(11)).tracking(0.6)
                        HStack(spacing: 6) {
                            accion("SEGUIR SUAVE", oscuro: false)
                            accion("CAMINAR", oscuro: false)
                            accion("TERMINAR", oscuro: true)
                        }
                        .disabled(zona == nil || intensidad == nil)
                        .opacity(zona == nil || intensidad == nil ? 0.35 : 1)
                    }

                    Text("Si el dolor es fuerte, aparece en un punto del hueso o empeora al pisar, mejor para. Mañana te preguntaremos cómo amaneciste.")
                        .font(KX.texto(13))
                        .foregroundStyle(Color(hex: 0x333333))
                        .lineSpacing(3)
                        .padding(.top, 10)
                        .overlay(alignment: .top) { Rectangle().fill(Color(hex: 0xCFCABF)).frame(height: 1) }
                }
                .padding(20)
            }
        }
        .background(KX.papel.ignoresSafeArea())
    }

    private var mapaPierna: some View {
        Canvas { ctx, size in
            let s = min(size.width / 120, size.height / 230)
            ctx.scaleBy(x: s, y: s)
            ctx.fill(Self.silueta, with: .color(Color(hex: 0xE6E2DA)))
            ctx.stroke(Self.silueta, with: .color(KX.tinta), lineWidth: 1.2)
            for (i, z) in Self.zonas.enumerated() {
                let r: CGFloat = zona == i ? 10 : 6
                let c = Path(ellipseIn: CGRect(x: z.x - r, y: z.y - r, width: r * 2, height: r * 2))
                ctx.fill(c, with: .color(zona == i ? KX.arcilla : KX.papel))
                ctx.stroke(c, with: .color(KX.tinta), lineWidth: 1.2)
            }
        }
        .accessibilityLabel("Pierna derecha vista de frente")
    }

    private func accion(_ t: String, oscuro: Bool) -> some View {
        Button {
            guard let z = zona, let n = intensidad else { return }
            listo(MarcaDolor(fecha: Date(), minuto: tiempo, zona: Self.zonas[z].nombre, intensidad: n, accion: t))
        } label: {
            Text(t)
                .font(KX.mono(12, medio: true))
                .frame(maxWidth: .infinity)
                .frame(height: 52)
                .foregroundStyle(oscuro ? KX.papel : KX.tinta)
                .background(oscuro ? KX.tinta : Color.clear)
                .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
        }
        .buttonStyle(.plain)
    }
}

/// Triángulo arcilla = Nivel 2 · Dolor vigilado (sistema de avisos con forma + palabra).
struct TrianguloAviso: View {
    var body: some View {
        SVGPath.path("M9 2 L17 16 L1 16 Z")
            .fill(KX.arcilla)
            .frame(width: 18, height: 18)
    }
}
