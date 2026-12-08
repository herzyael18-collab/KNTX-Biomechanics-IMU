import SwiftUI

/// En vivo, básquet. El teléfono va en el poste de la canasta: pantalla grande, legible de lejos.
struct BasquetEnVivoView: View {
    @EnvironmentObject var ble: BLEManager
    @ObservedObject var analizador: AnalizadorBasquet
    @Binding var reloj: Cronometro
    let terminar: () -> Void
    @State private var confirmarFin = false

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Text(reloj.enMarcha ? "BÁSQUET · EN VIVO" : "BÁSQUET · EN PAUSA")
                Spacer()
                Circle().fill(ble.recibiendo ? KX.petroleo : KX.grisClaro).frame(width: 9, height: 9)
                Text(ble.recibiendo ? "SENSORES \(ble.t.sensoresActivos)/4" : "SIN SEÑAL")
            }
            .font(KX.mono(12)).tracking(0.5)
            .padding(.horizontal, 20)
            .frame(height: 48)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            TimelineView(.periodic(from: .now, by: 1)) { _ in
                VStack(alignment: .leading, spacing: 0) {
                    HStack(alignment: .firstTextBaseline) {
                        Text("RETA \(analizador.reta)").font(KX.titulo(40))
                        Spacer()
                        Text(formatoTiempo(reloj.transcurrido)).font(KX.titulo(40)).monospacedDigit()
                    }
                    .padding(20)
                    .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }
                }
            }

            HStack(spacing: 0) {
                dato("SALTOS", "\(analizador.saltos.count)")
                Rectangle().fill(KX.tinta).frame(width: 1)
                dato("ÚLTIMO SALTO", analizador.ultimoSalto.map { String(format: "%.0f cm", $0.alturaCm) } ?? "—")
            }
            .fixedSize(horizontal: false, vertical: true)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            HStack(spacing: 0) {
                dato("PASOS", "\(Int(ble.t.zancadas) * 2)")
                Rectangle().fill(KX.tinta).frame(width: 1)
                dato("IMPACTOS", "\(analizador.impactos)")
            }
            .fixedSize(horizontal: false, vertical: true)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            PiernaView(cadera: ble.t.cadera, rodilla: ble.t.rodilla, tobillo: ble.t.tobillo)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .padding(.vertical, 12)
                .opacity(ble.recibiendo ? 1 : 0.35)

            Text("Las retas se separan solas después de 90 s de descanso.")
                .font(KX.texto(12)).foregroundStyle(KX.gris)
                .padding(.bottom, 8)

            HStack(spacing: 10) {
                if reloj.enMarcha {
                    BotonKX(titulo: "Nueva reta", estilo: .petroleo) { analizador.nuevaReta() }
                    BotonKX(titulo: "Pausar", estilo: .tinta) { reloj.pausar() }
                } else {
                    BotonKX(titulo: "Reanudar", estilo: .petroleo) { reloj.iniciar() }
                    BotonKX(titulo: "Terminar", estilo: .linea) { confirmarFin = true }
                }
            }
            .padding(.horizontal, 20)
            .padding(.bottom, 26)
        }
        .confirmationDialog("¿Terminar el partido?", isPresented: $confirmarFin, titleVisibility: .visible) {
            Button("Terminar y ver mi informe", role: .destructive, action: terminar)
            Button("Seguir jugando", role: .cancel) { reloj.iniciar() }
        }
    }

    private func dato(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(11)).tracking(0.6)
            Text(v).font(KX.titulo(56)).monospacedDigit().lineLimit(1).minimumScaleFactor(0.6)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 20)
        .padding(.vertical, 12)
    }
}

/// Informe al terminar el partido: saltos y altura, carga total y fatiga por reta.
struct BasquetInformeView: View {
    let r: ResumenSesion
    let listo: () -> Void

    var body: some View {
        let b = r.basquet
        VStack(spacing: 0) {
            HStack {
                Text("PARTIDO TERMINADO")
                Spacer()
                Text(r.fecha.formatted(.dateTime.day().month(.abbreviated).locale(.kntx)).uppercased())
            }
            .font(KX.mono(12)).tracking(0.5)
            .padding(.horizontal, 20)
            .frame(height: 48)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            ScrollView {
                VStack(alignment: .leading, spacing: 22) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text("BÁSQUET · \(b?.retas.count ?? 0) RETAS").font(KX.mono(11)).tracking(0.6).foregroundStyle(KX.gris)
                        Text("Partido de \(formatoTiempo(r.duracion))").font(KX.titulo(40))
                    }

                    // Saltos y altura
                    VStack(alignment: .leading, spacing: 10) {
                        Etiqueta("Saltos", color: KX.petroleo)
                        HStack(spacing: 0) {
                            cifra("SALTOS", "\(b?.saltos.count ?? 0)")
                            cifra("MÁS ALTO", b?.saltoMaxCm.map { String(format: "%.0f cm", $0) } ?? "—")
                            cifra("PROMEDIO", b?.alturaMediaCm.map { String(format: "%.0f cm", $0) } ?? "—")
                        }
                    }

                    // Carga total
                    VStack(alignment: .leading, spacing: 10) {
                        Etiqueta("Carga del partido", color: KX.petroleo)
                        HStack(spacing: 0) {
                            cifra("PASOS", "\(r.zancadas * 2)")
                            cifra("IMPACTOS", "\(b?.impactos ?? 0)")
                            cifra("POR MIN", b.map { String(format: "%.1f", Double($0.impactos) / max(r.duracion / 60, 1)) } ?? "—")
                        }
                        Text("Impactos = golpes de 3 g o más en tu pierna derecha: pasos fuertes, frenadas y aterrizajes.")
                            .font(KX.texto(12)).foregroundStyle(KX.gris)
                    }

                    // Fatiga por reta
                    if let b, !b.retas.isEmpty {
                        VStack(alignment: .leading, spacing: 10) {
                            Etiqueta("Fatiga por reta", color: KX.petroleo)
                            if let c = b.cambioSaltoPct {
                                Text(c < -3 ? "Tu salto bajó \(Int(abs(c).rounded())) % de la primera a la última reta."
                                     : (c > 3 ? "Saltaste \(Int(c.rounded())) % más alto en la última reta."
                                        : "Mantuviste tu salto de principio a fin."))
                                    .font(KX.titulo(24))
                            }
                            tablaRetas(b.retas)
                        }
                    }

                    if let b, b.segundosSinDatos > 20 {
                        Text("Hubo \(Int(b.segundosSinDatos)) s sin datos (el Bluetooth se cortó). Esos tramos no cuentan.")
                            .font(KX.texto(12)).foregroundStyle(KX.gris)
                    }
                    if let f = r.archivoDatos {
                        Text("Datos crudos: Archivos › En mi iPhone › KNTX › \(f)")
                            .font(KX.mono(10)).foregroundStyle(KX.gris)
                    }
                }
                .padding(20)
            }

            BotonKX(titulo: "Listo", estilo: .petroleo, accion: listo)
                .padding(.horizontal, 20)
                .padding(.bottom, 26)
        }
        .background(KX.papel.ignoresSafeArea())
    }

    private func tablaRetas(_ retas: [Reta]) -> some View {
        VStack(spacing: 0) {
            fila(["RETA", "MIN", "SALTOS", "ALTURA", "IMP/MIN"], cabecera: true)
            ForEach(retas.indices, id: \.self) { i in
                let x = retas[i]
                fila(["\(i + 1)",
                      String(format: "%.0f", x.minutos),
                      "\(x.saltos)",
                      x.alturaMediaCm.map { String(format: "%.0f cm", $0) } ?? "—",
                      String(format: "%.1f", Double(x.impactos) / x.minutos)], cabecera: false)
            }
        }
        .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
    }

    private func fila(_ c: [String], cabecera: Bool) -> some View {
        HStack(spacing: 0) {
            ForEach(c.indices, id: \.self) { i in
                Text(c[i])
                    .font(cabecera ? KX.mono(10) : KX.titulo(20))
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
        }
        .padding(.horizontal, 10)
        .padding(.vertical, 8)
        .background(cabecera ? KX.niebla.opacity(0.6) : Color.clear)
        .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta.opacity(0.15)).frame(height: 1) }
    }

    private func cifra(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(10)).tracking(0.5)
            Text(v).font(KX.titulo(30)).monospacedDigit().lineLimit(1).minimumScaleFactor(0.6)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
