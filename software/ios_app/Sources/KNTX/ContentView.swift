import SwiftUI

/// Estructura principal: Inicio · Moments · Correr · Progreso · Perfil (barra del diseño).
struct ContentView: View {
    enum Pestana { case inicio, moments, progreso, perfil }
    @State private var pestana: Pestana = .inicio
    @State private var corriendo = false
    @AppStorage("kntx.actividad") private var actividadGuardada = Actividad.correr.rawValue
    private var actividad: Actividad { Actividad(rawValue: actividadGuardada) ?? .correr }
    @EnvironmentObject var ble: BLEManager
    @EnvironmentObject var ubicacion: Ubicacion
    @EnvironmentObject var coach: Coach
    @EnvironmentObject var sesiones: Sesiones

    @State private var arranque = true
    @Namespace private var marcaTab

    var body: some View {
        ZStack {
            VStack(spacing: 0) {
                ZStack {
                    switch pestana {
                    case .inicio: InicioView(actividad: actividad, correr: empezar)
                            .transition(.opacity.combined(with: .offset(y: 8)))
                    case .moments: MomentsView()
                            .transition(.opacity.combined(with: .offset(y: 8)))
                    case .progreso: ProgresoView()
                            .transition(.opacity.combined(with: .offset(y: 8)))
                    case .perfil: PerfilView()
                            .transition(.opacity.combined(with: .offset(y: 8)))
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)

                barra
            }
            .background(KX.papel.ignoresSafeArea())

            if arranque {
                ArranqueView { arranque = false }
                    .environment(\.colorScheme, .light)
                    .zIndex(10)
            }
        }
        .fullScreenCover(isPresented: $corriendo) {
            CarreraFlujoView(actividad: actividad, cerrar: { corriendo = false })
                .environmentObject(ble)
                .environmentObject(ubicacion)
                .environmentObject(coach)
                .environmentObject(sesiones)
        }
    }

    private func empezar() {
        Haptico.firme()
        corriendo = true
    }

    private var barra: some View {
        HStack(spacing: 0) {
            item("INICIO", .inicio) { IconoInicio() }
            item("MOMENTS", .moments) { IconoMoments() }
            Button(action: empezar) {
                ZStack {
                    Circle().fill(KX.petroleo).frame(width: 58, height: 58)
                        .shadow(color: KX.petroleo.opacity(0.35), radius: 8, y: 4)
                    Image(systemName: "play.fill").font(.system(size: 20)).foregroundStyle(KX.papel)
                }
            }
            .buttonStyle(Presionable(escala: 0.9))
            .frame(maxWidth: .infinity)
            .accessibilityLabel("Empezar: \(actividad.nombre)")
            .overlay(alignment: .top) { selectorModo.offset(y: -34) }
            item("PROGRESO", .progreso) { IconoProgreso() }
            item("PERFIL", .perfil) { IconoPerfil() }
        }
        .frame(height: 76)
        .background(KX.papel)
        .overlay(alignment: .top) { Rectangle().fill(KX.tinta).frame(height: 1) }
    }

    /// Modo elegido antes de dar play; se queda guardado.
    private var selectorModo: some View {
        Menu {
            ForEach(Actividad.allCases) { a in
                Button {
                    Haptico.toque()
                    withAnimation(.snappy) { actividadGuardada = a.rawValue }
                } label: {
                    if a == actividad { Label(a.nombre, systemImage: "checkmark") } else { Text(a.nombre) }
                }
            }
        } label: {
            HStack(spacing: 4) {
                Text(actividad.nombre.uppercased()).font(KX.mono(10, medio: true)).tracking(0.6)
                Image(systemName: "chevron.up").font(.system(size: 8, weight: .bold))
            }
            .foregroundStyle(KX.petroleo)
            .padding(.horizontal, 10)
            .frame(height: 22)
            .background(KX.papel)
            .overlay(Capsule().stroke(KX.petroleo, lineWidth: 1))
            .clipShape(Capsule())
        }
        .accessibilityLabel("Modo: \(actividad.nombre). Cambiar")
    }

    private func item<I: View>(_ titulo: String, _ p: Pestana, @ViewBuilder icono: () -> I) -> some View {
        Button {
            guard pestana != p else { return }
            Haptico.toque()
            withAnimation(.easeOut(duration: 0.22)) { pestana = p }
        } label: {
            VStack(spacing: 4) {
                ZStack {
                    if pestana == p {
                        Rectangle().fill(KX.petroleo).frame(width: 22, height: 2)
                            .matchedGeometryEffect(id: "marca", in: marcaTab)
                    }
                }
                .frame(height: 2)
                .padding(.bottom, 4)
                icono().frame(width: 20, height: 20)
                Text(titulo).font(KX.mono(10)).tracking(0.4)
            }
            .foregroundStyle(pestana == p ? KX.tinta : KX.gris)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }
}

// MARK: Iconos de la barra (trazos del diseño)

private struct IconoInicio: View {
    var body: some View {
        SVGPath.path("M4 11 L12 4 L20 11 L20 20 L4 20 Z")
            .stroke(style: StrokeStyle(lineWidth: 1.8, lineJoin: .round))
            .frame(width: 24, height: 24).scaleEffect(20 / 24)
    }
}
private struct IconoMoments: View {
    var body: some View {
        ZStack {
            SVGPath.path("M6 3 L18 3 L18 21 L6 21 Z").stroke(lineWidth: 1.8)
            SVGPath.path("M10 9 L15 12 L10 15 Z").stroke(lineWidth: 1.8)
        }
        .frame(width: 24, height: 24).scaleEffect(20 / 24)
    }
}
private struct IconoProgreso: View {
    var body: some View {
        SVGPath.path("M5 20 L5 10 M12 20 L12 4 M19 20 L19 13")
            .stroke(lineWidth: 1.8)
            .frame(width: 24, height: 24).scaleEffect(20 / 24)
    }
}
private struct IconoPerfil: View {
    var body: some View {
        ZStack {
            Circle().stroke(lineWidth: 1.8).frame(width: 8, height: 8).offset(y: -4)
            SVGPath.path("M4 21 C5 17 8 15 12 15 C16 15 19 17 20 21").stroke(lineWidth: 1.8)
        }
        .frame(width: 24, height: 24).scaleEffect(20 / 24)
    }
}

// MARK: Pestañas

struct EncabezadoPestana: View {
    let titulo: String
    var body: some View {
        HStack {
            Text(titulo.uppercased()).font(KX.titulo(34)).tracking(1)
            Spacer()
            HStack(spacing: 6) {
                LogoKNTX(grueso: 1.6).frame(width: 22, height: 16)
                Text("KNTX").font(KX.titulo(18, bold: true)).tracking(3)
            }
            .foregroundStyle(KX.petroleo)
        }
        .padding(.horizontal, 20)
        .padding(.top, 8)
        .padding(.bottom, 12)
        .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }
    }
}

struct ProximamenteView: View {
    let titulo: String
    let texto: String
    var body: some View {
        VStack(spacing: 0) {
            EncabezadoPestana(titulo: titulo)
            VStack(alignment: .leading, spacing: 10) {
                Text(texto).font(KX.texto(16)).foregroundStyle(KX.gris)
                Etiqueta("En construcción", color: KX.petroleo)
                Spacer()
            }
            .padding(20)
            .frame(maxWidth: .infinity, alignment: .leading)
        }
    }
}
