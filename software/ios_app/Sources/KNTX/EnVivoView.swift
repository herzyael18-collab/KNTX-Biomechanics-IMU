import SwiftUI

/// Pantalla «Carrera en vivo» (lienzo · B-Movil).
/// El atleta ve resultados y una sola indicación; nunca ángulos.
struct EnVivoView: View {
    @EnvironmentObject var ble: BLEManager
    @EnvironmentObject var ubicacion: Ubicacion
    @EnvironmentObject var coach: Coach
    @Binding var reloj: Cronometro
    @Binding var dolores: [MarcaDolor]
    let terminar: () -> Void
    @State private var marcandoDolor = false
    @State private var mapaGrande = false
    @State private var confirmarFin = false

    var body: some View {
        VStack(spacing: 0) {
            encabezado
            metricas
            if mapaGrande {
                franjaCompacta
                    .transition(.opacity)
            } else {
                Group {
                    piernaYCadencia
                    pasos
                    indicacion
                }
                .transition(.opacity)
            }
            MapaRutaView(grande: mapaGrande) {
                withAnimation(.easeInOut(duration: 0.3)) { mapaGrande.toggle() }
            }
            .frame(minHeight: 150, maxHeight: .infinity)
            botones
        }
        .onChange(of: ble.pisadas.count) { _, _ in
            coach.evaluar(pisadas: ble.pisadas, cadencia: ble.cadenciaSPM)
        }
        .overlay { if confirmarFin { confirmacion } }
        .fullScreenCover(isPresented: $marcandoDolor) {
            DolorView(tiempo: reloj.transcurrido) { marca in
                marcandoDolor = false
                guard let m = marca else { reanudar(); return }
                dolores.append(m)
                if m.accion == "TERMINAR" {
                    terminar()
                } else {
                    reanudar()
                    coach.decir(m.accion == "CAMINAR" ? "Camina un poco. Aquí seguimos." : "Sigue suave.")
                }
            }
        }
    }

    private func pausar() {
        reloj.pausar()
        ubicacion.pausar()
        coach.pausar()
    }

    private func reanudar() {
        reloj.iniciar()
        ubicacion.reanudar()
        coach.reanudar()
    }

    // MARK: ¿Terminar la sesión?

    private var confirmacion: some View {
        ZStack(alignment: .bottom) {
            Color(hex: 0x111111).opacity(0.55).ignoresSafeArea()
                .onTapGesture { confirmarFin = false }
            VStack(alignment: .leading, spacing: 12) {
                Text("\(formatoTiempo(reloj.transcurrido)) · \(String(format: "%.2f", ubicacion.distanciaM / 1000)) KM · \(ble.t.zancadas) ZANCADAS")
                    .font(KX.mono(11)).tracking(0.6).foregroundStyle(KX.gris)
                Text("¿Terminar la sesión?").font(KX.titulo(36))
                BotonKX(titulo: "Terminar y ver mi trazo", estilo: .petroleo) {
                    confirmarFin = false
                    terminar()
                }
                BotonKX(titulo: "Seguir corriendo", estilo: .linea) {
                    confirmarFin = false
                    reanudar()
                }
            }
            .padding(20)
            .padding(.bottom, 10)
            .background(KX.papel)
            .overlay(alignment: .top) { Rectangle().fill(KX.tinta).frame(height: 1) }
            .transition(.move(edge: .bottom))
        }
    }

    // MARK: Franja compacta (con el mapa grande)

    private var franjaCompacta: some View {
        HStack(spacing: 14) {
            PiernaView(cadera: ble.t.cadera, rodilla: ble.t.rodilla, tobillo: ble.t.tobillo, suelo: false)
                .frame(width: 54, height: 70)
            VStack(alignment: .leading, spacing: 0) {
                Text("CADENCIA").font(KX.mono(10)).tracking(0.6)
                Text(ble.cadenciaSPM.map(String.init) ?? "—").font(KX.titulo(34)).monospacedDigit()
            }
            Spacer()
            VStack(alignment: .trailing, spacing: 6) {
                Text(etiquetaPisada.uppercased()).font(KX.titulo(18))
                HStack(spacing: 2) {
                    ForEach(0..<8, id: \.self) { i in
                        let lista = Array(ble.pisadas.suffix(8))
                        let indice = i - (8 - lista.count)
                        if indice >= 0 {
                            Rectangle().fill(lista[indice].fuerte ? KX.petroleo : KX.tinta)
                        } else {
                            Rectangle().stroke(KX.tinta.opacity(0.2), lineWidth: 1)
                        }
                    }
                }
                .frame(width: 120, height: 14)
            }
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 10)
        .overlay(alignment: .bottom) { linea }
    }

    // MARK: Encabezado

    private var encabezado: some View {
        HStack {
            Text(reloj.enMarcha ? "EN VIVO" : "EN PAUSA")
                .foregroundStyle(reloj.enMarcha ? KX.tinta : KX.petroleo)
            Spacer()
            HStack(spacing: 14) {
                Button { coach.vozActiva.toggle(); Haptico.toque() } label: {
                    HStack(spacing: 5) {
                        Image(systemName: coach.vozActiva ? "speaker.wave.2" : "speaker.slash")
                            .font(.system(size: 12))
                        Text("VOZ")
                    }
                    .foregroundStyle(coach.vozActiva ? KX.tinta : KX.gris)
                    .opacity(coach.vozActiva ? 1 : 0.6)
                }
                .buttonStyle(.plain)
                Button { coach.metronomoActivo.toggle(); Haptico.toque() } label: {
                    HStack(spacing: 5) {
                        Image(systemName: coach.metronomoActivo ? "metronome.fill" : "metronome")
                            .font(.system(size: 12))
                        Text("METRÓNOMO")
                    }
                    .foregroundStyle(coach.metronomoActivo ? KX.tinta : KX.gris)
                    .opacity(coach.metronomoActivo ? 1 : 0.6)
                }
                .buttonStyle(.plain)
            }
        }
        .font(KX.mono(12)).tracking(0.5)
        .padding(.horizontal, 20)
        .frame(height: 48)
        .overlay(alignment: .bottom) { linea }
    }

    // MARK: Distancia · Ritmo · Tiempo

    private var metricas: some View {
        TimelineView(.periodic(from: .now, by: 1)) { _ in
            HStack(spacing: 0) {
                metrica("DISTANCIA", String(format: "%.2f", ubicacion.distanciaM / 1000), " km")
                    .padding(.leading, 20).padding(.trailing, 8)
                separador
                metrica("RITMO", formatoRitmo(ubicacion.ritmoSegPorKm), " /km")
                    .padding(.horizontal, 14)
                separador
                metrica("TIEMPO", formatoTiempo(reloj.transcurrido), "")
                    .padding(.horizontal, 14)
            }
            .fixedSize(horizontal: false, vertical: true)
            .padding(.vertical, 12)
            .overlay(alignment: .bottom) { linea }
        }
    }

    private func metrica(_ t: String, _ v: String, _ u: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(11)).tracking(0.6)
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                Text(v).font(KX.titulo(30)).monospacedDigit()
                if !u.isEmpty { Text(u).font(KX.titulo(16)) }
            }
            .lineLimit(1).minimumScaleFactor(0.7)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    // MARK: Pierna + cadencia

    private var piernaYCadencia: some View {
        ZStack(alignment: .topTrailing) {
            PiernaView(cadera: ble.t.cadera, rodilla: ble.t.rodilla, tobillo: ble.t.tobillo)
                .frame(width: 200, height: 228)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.leading, 40)
                .padding(.top, 4)
                .opacity(ble.recibiendo ? 1 : 0.35)
            VStack(alignment: .trailing, spacing: 0) {
                Text("CADENCIA").font(KX.mono(11)).tracking(0.6)
                Text(ble.cadenciaSPM.map(String.init) ?? "—")
                    .font(KX.titulo(64)).monospacedDigit()
                Text("META \(coach.metaCadencia)").font(KX.mono(12))
            }
            .padding(.trailing, 20)
            .padding(.top, 16)
            if !ble.recibiendo {
                Text("SIN SEÑAL DE SENSORES")
                    .font(KX.mono(11)).foregroundStyle(KX.petroleo)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
                    .padding(20)
            }
        }
        .frame(height: 236)
        .overlay(alignment: .bottom) { linea }
    }

    // MARK: Últimos 16 pasos

    private var ultimas16: [Pisada] { Array(ble.pisadas.suffix(16)) }

    private var etiquetaPisada: String {
        let r = ble.pisadas.suffix(8)
        guard r.count >= 4 else { return "" }
        return r.filter(\.fuerte).count * 2 >= r.count ? "Pisada fuerte" : "Pisada suave"
    }

    private var pasos: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .firstTextBaseline) {
                Text("TUS ÚLTIMOS 16 PASOS").font(KX.mono(11)).tracking(0.6)
                Spacer()
                Text(etiquetaPisada.uppercased()).font(KX.titulo(26))
            }
            HStack(spacing: 3) {
                ForEach(0..<16, id: \.self) { i in
                    let lista = ultimas16
                    let indice = i - (16 - lista.count)
                    if indice >= 0 {
                        Rectangle().fill(lista[indice].fuerte ? KX.petroleo : KX.tinta)
                    } else {
                        Rectangle().stroke(KX.tinta.opacity(0.2), lineWidth: 1)
                    }
                }
            }
            .frame(height: 26)
            .animation(.easeOut(duration: 0.2), value: ble.pisadas.count)
            HStack(spacing: 16) {
                leyenda(KX.tinta, "SUAVE")
                leyenda(KX.petroleo, "FUERTE")
            }
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 16)
        .overlay(alignment: .bottom) { linea }
    }

    private func leyenda(_ c: Color, _ t: String) -> some View {
        HStack(spacing: 6) {
            Rectangle().fill(c).frame(width: 10, height: 10)
            Text(t).font(KX.mono(11))
        }
    }

    // MARK: Te lo decimos al oído

    private var indicacion: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("TE LO DECIMOS AL OÍDO").font(KX.mono(12)).tracking(0.6).foregroundStyle(KX.trazoFoto)
            Text("«\(coach.indicacion.titulo)»".uppercased()).font(KX.titulo(34))
            Text(coach.indicacion.detalle).font(KX.texto(14)).foregroundStyle(KX.grisClaro)
        }
        .foregroundStyle(KX.papel)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 20)
        .padding(.vertical, 18)
        .background(KX.tinta)
        .animation(.easeInOut(duration: 0.25), value: coach.indicacion)
    }

    // MARK: Botones

    private var botones: some View {
        HStack(spacing: 10) {
            if reloj.enMarcha {
                BotonKX(titulo: "Pausar", estilo: .tinta, accion: pausar)
                BotonKX(titulo: "Marcar dolor", estilo: .linea) {
                    pausar()
                    marcandoDolor = true
                }
            } else {
                BotonKX(titulo: "Reanudar", estilo: .petroleo, accion: reanudar)
                BotonKX(titulo: "Terminar", estilo: .linea) {
                    withAnimation(.easeOut(duration: 0.2)) { confirmarFin = true }
                }
            }
        }
        .padding(.horizontal, 20)
        .padding(.top, 14)
        .padding(.bottom, 26)
    }

    private var linea: some View { Rectangle().fill(KX.tinta).frame(height: 1) }
    private var separador: some View { Rectangle().fill(KX.tinta).frame(width: 1) }
}

/// Resumen al terminar (el «revelado» del trazo llega en la siguiente fase).
struct ResumenView: View {
    let r: ResumenSesion
    let listo: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text("SESIÓN TERMINADA")
                Spacer()
                Text(r.fecha.formatted(.dateTime.day().month(.abbreviated).locale(.kntx)).uppercased())
            }
            .font(KX.mono(12)).tracking(0.5)
            .padding(.horizontal, 20)
            .frame(height: 48)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            VStack(alignment: .leading, spacing: 20) {
                if let n = r.suavesDe20 {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("DE CADA 20 PASOS").font(KX.mono(12))
                        HStack(alignment: .firstTextBaseline, spacing: 8) {
                            Text("\(n)").font(KX.titulo(96, bold: true)).foregroundStyle(KX.petroleo)
                            Text("fueron\nsuaves").font(KX.titulo(28)).lineSpacing(-4)
                        }
                    }
                } else {
                    Text("¡Bien hecho!").font(KX.titulo(56))
                }

                if let ds = r.dolores, !ds.isEmpty {
                    VStack(alignment: .leading, spacing: 6) {
                        ForEach(Array(ds.enumerated()), id: \.offset) { _, d in
                            HStack(spacing: 10) {
                                TrianguloAviso()
                                Text("Dolor vigilado · \(d.zona) \(d.intensidad)/10 · min \(Int(d.minuto / 60))")
                                    .font(KX.texto(14, .medium))
                            }
                        }
                        Text("Mañana te preguntaremos cómo amaneciste.")
                            .font(KX.texto(13)).foregroundStyle(KX.gris)
                    }
                }

                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], alignment: .leading, spacing: 18) {
                    cifra("TIEMPO", formatoTiempo(r.duracion), "")
                    cifra("DISTANCIA", String(format: "%.2f", r.distanciaM / 1000), " km")
                    cifra("RITMO MEDIO", formatoRitmo(r.ritmoSegPorKm), " /km")
                    cifra("CADENCIA", r.cadenciaMedia.map(String.init) ?? "—", " ppm")
                }
            }
            .padding(20)

            Spacer()
            BotonKX(titulo: "Listo", estilo: .petroleo, accion: listo)
                .padding(.horizontal, 20)
                .padding(.bottom, 26)
        }
    }

    private func cifra(_ t: String, _ v: String, _ u: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(11)).tracking(0.6)
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                Text(v).font(KX.titulo(36))
                if !u.isEmpty { Text(u).font(KX.titulo(16)) }
            }
        }
    }
}
