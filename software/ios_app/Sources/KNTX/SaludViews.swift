import SwiftUI

/// Forma + palabra de cada nivel (nunca solo color).
struct FormaNivel: View {
    let nivel: NivelAviso
    var tam: CGFloat = 14
    var claro = false
    var body: some View {
        switch nivel {
        case .atencion:
            Circle().stroke(claro ? KX.tinta : KX.ocre, lineWidth: 2.5).frame(width: tam, height: tam)
        case .dolor:
            SVGPath.path("M9 2 L17 16 L1 16 Z").fill(claro ? .white : KX.arcilla)
                .frame(width: 18, height: 18).scaleEffect(tam / 18)
                .frame(width: tam, height: tam)
        case .consulta:
            Rectangle().fill(claro ? .white : KX.rojo).frame(width: tam, height: tam)
        case .ninguno:
            EmptyView()
        }
    }
}

extension NivelAviso {
    var color: Color {
        switch self {
        case .atencion: return KX.ocre
        case .dolor: return KX.arcilla
        case .consulta: return KX.rojo
        case .ninguno: return KX.petroleo
        }
    }
}

// MARK: Check-in de la mañana (lienzo · B-Checkin)

struct CheckinView: View {
    @EnvironmentObject var sesiones: Sesiones
    let sesion: ResumenSesion
    let listo: () -> Void

    @State private var dolor: Int?
    @State private var respuestas: [Bool?] = [nil, nil, nil]
    private let preguntas = [
        "¿Te duele al caminar o al bajar escaleras?",
        "¿El dolor está en un solo punto que puedes señalar con un dedo?",
        "¿Hoy te duele más que la semana pasada?",
    ]

    private var marca: MarcaDolor? { sesion.dolores?.max { $0.intensidad < $1.intensidad } }
    private var completo: Bool { dolor != nil && !respuestas.contains { $0 == nil } }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text("SALUD · 30 SEGUNDOS")
                Spacer()
                Text(Date().formatted(.dateTime.weekday(.abbreviated).hour().minute().locale(.kntx)).uppercased())
            }
            .font(KX.mono(12)).tracking(0.5)
            .padding(.horizontal, 20).frame(height: 48)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("MARCASTE DOLOR EN \(marca?.zona.uppercased() ?? "") · \(marca?.intensidad ?? 0)/10")
                            .font(KX.mono(11)).tracking(0.6).foregroundStyle(KX.arcilla)
                        Text("¿Cómo amaneció tu \(marca?.zona.lowercased() ?? "pierna")?").font(KX.titulo(36))
                    }

                    VStack(alignment: .leading, spacing: 6) {
                        Text("AHORA, EN REPOSO · 0 A 10").font(KX.mono(11)).tracking(0.6)
                        HStack(spacing: 3) {
                            ForEach(0...10, id: \.self) { n in
                                Button { dolor = n } label: {
                                    Text("\(n)").font(KX.mono(13, medio: true))
                                        .frame(maxWidth: .infinity).frame(height: 38)
                                        .foregroundStyle(dolor == n ? KX.papel : KX.tinta)
                                        .background(dolor == n ? KX.tinta : .clear)
                                        .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }

                    ForEach(preguntas.indices, id: \.self) { i in
                        VStack(alignment: .leading, spacing: 8) {
                            Text(preguntas[i]).font(KX.texto(15, .medium))
                            HStack(spacing: 6) {
                                opcion("SÍ", i, true)
                                opcion("NO", i, false)
                            }
                        }
                    }

                    if completo { veredicto }

                    BotonKX(titulo: "Guardar", estilo: .petroleo) {
                        guard let d = dolor, let m = marca else { return }
                        sesiones.guardar(CheckIn(fecha: Date(), sesion: sesion.id, zona: m.zona,
                                                 dolorEnCarrera: m.intensidad, dolorAlDespertar: d,
                                                 dueleAlCaminar: respuestas[0] ?? false,
                                                 unSoloPunto: respuestas[1] ?? false,
                                                 masQueLaSemanaPasada: respuestas[2] ?? false))
                        listo()
                    }
                    .disabled(!completo).opacity(completo ? 1 : 0.35)

                    Button("AHORA NO") { listo() }
                        .font(KX.mono(12)).foregroundStyle(KX.gris)
                        .frame(maxWidth: .infinity)
                }
                .padding(20)
            }
        }
        .background(KX.papel.ignoresSafeArea())
    }

    private func opcion(_ t: String, _ i: Int, _ v: Bool) -> some View {
        Button { respuestas[i] = v } label: {
            Text(t).font(KX.mono(12, medio: true))
                .frame(maxWidth: .infinity).frame(height: 44)
                .foregroundStyle(respuestas[i] == v ? KX.papel : KX.tinta)
                .background(respuestas[i] == v ? KX.tinta : .clear)
                .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
        }
        .buttonStyle(.plain)
    }

    private var veredicto: some View {
        let bien = dolor == 0 && respuestas.allSatisfy { $0 == false }
        return VStack(alignment: .leading, spacing: 4) {
            Text(bien ? "Bien: el dolor se fue al despertar." : "Lo revisamos contigo.")
                .font(KX.titulo(24))
            Text(bien ? "Puedes seguir tu plan. Si vuelve a aparecer, lo comparamos con hoy."
                 : "Al guardar te decimos qué nivel de aviso aplica y por qué.")
                .font(KX.texto(14)).foregroundStyle(KX.gris)
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .overlay(alignment: .leading) { Rectangle().fill(bien ? KX.petroleo : KX.arcilla).frame(width: 4) }
        .background(KX.niebla.opacity(bien ? 0.5 : 0))
    }
}

// MARK: Aviso de salud (lienzo · B-Alerta)

struct AlertaSaludView: View {
    let ev: EvaluacionSalud
    let compartir: () -> Void
    let cerrar: () -> Void

    private let niveles: [(NivelAviso, String)] = [
        (.atencion, "Sin dolor: tu carga subió de golpe. Te sugerimos un ajuste."),
        (.dolor, "Dolor hasta 5/10 que se quita al día siguiente. Lo vigilamos."),
        (.consulta, "Pasa esos límites o se repite. Conviene que te revisen."),
    ]

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Text("SALUD")
                Spacer()
                Button("CERRAR", action: cerrar).foregroundStyle(KX.tinta)
            }
            .font(KX.mono(12)).tracking(0.5)
            .padding(.horizontal, 20).frame(height: 48)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    VStack(alignment: .leading, spacing: 8) {
                        HStack(spacing: 8) {
                            FormaNivel(nivel: ev.nivel, tam: 11, claro: ev.nivel != .atencion)
                            Text("NIVEL \(ev.nivel.rawValue) · \(ev.nivel.nombre.uppercased())")
                                .font(KX.mono(12)).tracking(0.6)
                        }
                        Text(titulo).font(KX.titulo(40)).lineSpacing(-4)
                    }
                    .foregroundStyle(ev.nivel == .atencion ? KX.tinta : .white)
                    .padding(20)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(ev.nivel.color)

                    VStack(alignment: .leading, spacing: 18) {
                        VStack(alignment: .leading, spacing: 12) {
                            Etiqueta("Por qué te lo decimos", color: KX.gris)
                            ForEach(ev.motivos, id: \.self) { m in
                                HStack(alignment: .top, spacing: 10) {
                                    FormaNivel(nivel: ev.nivel, tam: 10).padding(.top, 5)
                                    VStack(alignment: .leading, spacing: 3) {
                                        Text(m.texto).font(KX.texto(15, .medium))
                                        Text(m.regla).font(KX.mono(10)).foregroundStyle(KX.gris)
                                    }
                                }
                            }
                        }

                        VStack(alignment: .leading, spacing: 6) {
                            Etiqueta("Mientras tanto", color: KX.gris)
                            Text(mientras).font(KX.texto(14)).lineSpacing(3)
                            Text("Esto no es un diagnóstico: KNTX ve cómo te mueves, no lo que pasa dentro de tu pierna.")
                                .font(KX.texto(13)).foregroundStyle(KX.gris)
                        }

                        if ev.nivel >= .dolor {
                            BotonKX(titulo: "Compartir con mi fisio o médico", estilo: .tinta, accion: compartir)
                        }
                        BotonKX(titulo: "Ahora no · recordar mañana", estilo: .linea, accion: cerrar)

                        VStack(alignment: .leading, spacing: 10) {
                            Etiqueta("Los 3 niveles de aviso", color: KX.gris)
                            ForEach(niveles, id: \.0) { n in
                                HStack(alignment: .top, spacing: 10) {
                                    FormaNivel(nivel: n.0, tam: 10).frame(width: 14).padding(.top, 3)
                                    VStack(alignment: .leading, spacing: 2) {
                                        Text(n.0.nombre.uppercased()).font(KX.mono(11, medio: true))
                                        Text(n.1).font(KX.texto(13)).foregroundStyle(KX.gris)
                                    }
                                }
                            }
                        }
                        .padding(.top, 8)
                        .overlay(alignment: .top) { Rectangle().fill(KX.tinta.opacity(0.15)).frame(height: 1).offset(y: -4) }
                    }
                    .padding(20)
                }
            }
        }
        .background(KX.papel.ignoresSafeArea())
    }

    private var titulo: String {
        switch ev.nivel {
        case .consulta: return "Conviene que te revise un profesional"
        case .dolor: return "Vigilamos tu dolor"
        default: return "Te sugerimos un ajuste"
        }
    }

    private var mientras: String {
        switch ev.nivel {
        case .consulta: return "Te recomendamos no correr hasta que te valoren. Si no puedes apoyar el pie, busca atención médica hoy mismo."
        case .dolor: return "Puedes seguir entrenando suave. Mañana te preguntamos cómo amaneciste; si el dolor no se quita o sube, te avisamos."
        default: return "Haz tu próxima sesión más corta o más suave. No hace falta parar."
        }
    }
}

/// Tarjeta en Inicio con el nivel de aviso actual.
struct TarjetaAviso: View {
    let ev: EvaluacionSalud
    let abrir: () -> Void
    var body: some View {
        Button(action: abrir) {
            HStack(spacing: 12) {
                FormaNivel(nivel: ev.nivel, tam: 16)
                VStack(alignment: .leading, spacing: 2) {
                    Text("NIVEL \(ev.nivel.rawValue) · \(ev.nivel.nombre.uppercased())").font(KX.mono(11, medio: true))
                    Text(ev.motivos.first?.texto ?? "").font(KX.texto(13)).foregroundStyle(KX.gris).lineLimit(2)
                }
                Spacer()
                Image(systemName: "chevron.right").font(.system(size: 13))
            }
            .foregroundStyle(KX.tinta)
            .padding(14)
            .overlay(Rectangle().stroke(ev.nivel.color, lineWidth: 1.5))
        }
        .buttonStyle(.plain)
    }
}

/// Tarjeta en Inicio para hacer el check-in.
struct TarjetaCheckin: View {
    let s: ResumenSesion
    let abrir: () -> Void
    var body: some View {
        Button(action: abrir) {
            HStack(spacing: 12) {
                FormaNivel(nivel: .dolor, tam: 16)
                VStack(alignment: .leading, spacing: 2) {
                    Text("¿CÓMO AMANECISTE? · 30 SEGUNDOS").font(KX.mono(11, medio: true))
                    Text("Ayer marcaste dolor en \(s.dolores?.first?.zona.lowercased() ?? "la pierna").")
                        .font(KX.texto(13)).foregroundStyle(KX.gris)
                }
                Spacer()
                Image(systemName: "chevron.right").font(.system(size: 13))
            }
            .foregroundStyle(KX.tinta)
            .padding(14)
            .overlay(Rectangle().stroke(KX.arcilla, lineWidth: 1.5))
        }
        .buttonStyle(.plain)
    }
}
