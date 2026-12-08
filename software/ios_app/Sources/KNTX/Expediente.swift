import SwiftUI
import UIKit

/// Qué se comparte con el fisio o médico (tú decides; datos crudos y mapas apagados por defecto).
struct OpcionesExpediente {
    var dolor = true
    var carga = true
    var tecnica = true
    var mapas = false
}

/// Expediente para el fisio (lienzo · B-Fisio), en PDF tamaño carta.
enum Expediente {
    static let pagina = CGSize(width: 612, height: 792)

    @MainActor
    static func pdf(sesiones: [ResumenSesion], checkins: [CheckIn], salud: EvaluacionSalud,
                    opciones: OpcionesExpediente) -> URL? {
        let url = FileManager.default.temporaryDirectory
            .appendingPathComponent("KNTX_expediente_\(Date().formatted(.iso8601.year().month().day())).pdf")
        var caja = CGRect(origin: .zero, size: pagina)
        guard let ctx = CGContext(url as CFURL, mediaBox: &caja, nil) else { return nil }
        let paginas: [AnyView] = [
            AnyView(PaginaUno(sesiones: sesiones, checkins: checkins, salud: salud, opciones: opciones)),
            AnyView(PaginaDos(sesiones: sesiones, opciones: opciones)),
        ]
        for p in paginas {
            let r = ImageRenderer(content: p.frame(width: pagina.width, height: pagina.height)
                .environment(\.colorScheme, .light))
            ctx.beginPDFPage(nil)
            r.render { _, dibujar in dibujar(ctx) }
            ctx.endPDFPage()
        }
        ctx.closePDF()
        return url
    }
}

// MARK: Piezas comunes

private struct Encabezado: View {
    let titulo: String
    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            Text("KNTX").font(KX.titulo(20, bold: true)).tracking(2)
            Text("SALUD COMPARTIDA CONTIGO").font(KX.mono(9)).tracking(1)
            Spacer()
            Text(titulo).font(KX.mono(9)).tracking(1)
        }
        .padding(.bottom, 8)
        .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }
    }
}

private struct Seccion<C: View>: View {
    let numero: String
    let titulo: String
    @ViewBuilder let contenido: C
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("\(numero) — \(titulo)").font(KX.mono(10, medio: true)).tracking(1).foregroundStyle(KX.petroleo)
            contenido
        }
    }
}

private struct Dato: View {
    let k: String, v: String
    var body: some View {
        HStack(alignment: .top, spacing: 8) {
            Text(k).font(KX.mono(9)).tracking(0.8).foregroundStyle(KX.gris).frame(width: 90, alignment: .leading)
            Text(v).font(KX.texto(11))
        }
    }
}

private struct PiePagina: View {
    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            Text("KNTX observa cómo se mueve el deportista con 4 sensores (lumbar, fémur, tibia y pie derechos); no ve lo que pasa dentro de la pierna. No es un diagnóstico. La técnica de carrera se asocia de forma débil con las lesiones: úsalo para apoyar tu exploración, no para sustituirla. Reglas de aviso a validar con un profesional.")
                .font(KX.texto(8)).foregroundStyle(KX.gris)
            Text("Generado el \(Date().formatted(.dateTime.day().month(.wide).year().hour().minute().locale(.kntx))) · compartido por el deportista")
                .font(KX.mono(7)).foregroundStyle(KX.gris)
        }
    }
}

// MARK: Página 1 · Lo que reportó + estado

private struct PaginaUno: View {
    let sesiones: [ResumenSesion]
    let checkins: [CheckIn]
    let salud: EvaluacionSalud
    let opciones: OpcionesExpediente

    private var conDolor: [ResumenSesion] { sesiones.filter { !($0.dolores ?? []).isEmpty } }

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Encabezado(titulo: "EXPEDIENTE · 1/2")

            if salud.nivel > .ninguno {
                HStack(spacing: 10) {
                    FormaNivel(nivel: salud.nivel, tam: 12)
                    VStack(alignment: .leading, spacing: 2) {
                        Text("NIVEL \(salud.nivel.rawValue) · \(salud.nivel.nombre.uppercased())").font(KX.mono(10, medio: true))
                        ForEach(salud.motivos, id: \.self) { m in
                            Text("• \(m.texto)  (\(m.regla.lowercased()))").font(KX.texto(10))
                        }
                    }
                }
                .padding(10)
                .overlay(Rectangle().stroke(salud.nivel.color, lineWidth: 1))
            }

            if opciones.dolor {
                Seccion(numero: "01", titulo: "LO QUE REPORTÓ") {
                    if let s = conDolor.first, let d = s.dolores?.max(by: { $0.intensidad < $1.intensidad }) {
                        Text("Dolor en \(d.zona.lowercased()) derecha").font(KX.titulo(26))
                        Dato(k: "DOLOR 0–10", v: "\(d.intensidad) / 10")
                        Dato(k: "CUÁNDO", v: "min \(formatoTiempo(d.minuto)) de \(formatoTiempo(s.duracion)) · decidió: \(d.accion.lowercased())")
                        Dato(k: "FECHA", v: s.fecha.formatted(.dateTime.weekday(.wide).day().month(.wide).hour().minute().locale(.kntx)))
                        if s.distanciaM > 50 {
                            Dato(k: "SESIÓN", v: String(format: "%.2f km · ritmo %@ /km", s.distanciaM / 1000, formatoRitmo(s.ritmoSegPorKm)))
                        }
                        if let c = checkins.first(where: { $0.sesion == s.id }) {
                            Dato(k: "A LA MAÑANA", v: "\(c.dolorAlDespertar)/10 en reposo · al caminar: \(c.dueleAlCaminar ? "sí" : "no") · un solo punto: \(c.unSoloPunto ? "sí" : "no") · más que la semana pasada: \(c.masQueLaSemanaPasada ? "sí" : "no")")
                        }
                        if conDolor.count > 1 {
                            Dato(k: "PATRÓN", v: "Marcó dolor en \(conDolor.count) de sus últimas \(min(sesiones.count, 10)) sesiones.")
                        }
                    } else {
                        Text("No ha marcado dolor en sus sesiones.").font(KX.texto(11))
                    }
                }

                if !conDolor.isEmpty {
                    Seccion(numero: "", titulo: "HISTORIAL DE DOLOR") {
                        ForEach(conDolor.prefix(8)) { s in
                            ForEach(Array((s.dolores ?? []).enumerated()), id: \.offset) { _, d in
                                Text("\(s.fecha.formatted(.dateTime.day().month(.abbreviated).locale(.kntx))) · \(d.zona) \(d.intensidad)/10 · min \(Int(d.minuto / 60)) · \(d.accion.lowercased())")
                                    .font(KX.mono(9))
                            }
                        }
                    }
                }
            }
            Spacer()
            PiePagina()
        }
        .padding(40)
        .foregroundStyle(KX.tinta)
        .background(Color.white)
    }
}

// MARK: Página 2 · Qué cambió + carga + técnica

private struct PaginaDos: View {
    let sesiones: [ResumenSesion]
    let opciones: OpcionesExpediente

    private var antes: (ResumenSesion, AntesDelDolor)? {
        for s in sesiones { if let a = s.antesDelDolor { return (s, a) } }
        return nil
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Encabezado(titulo: "EXPEDIENTE · 2/2")

            if opciones.tecnica, let par = antes {
                let s = par.0
                let a = par.1
                Seccion(numero: "02", titulo: "QUÉ CAMBIÓ ANTES DEL DOLOR") {
                    HStack(alignment: .top, spacing: 16) {
                        VStack(spacing: 4) {
                            ComparaTrazos(habitual: a.trazoHabitual, antes: a.trazoAntes).frame(width: 170, height: 150)
                            HStack(spacing: 12) {
                                Text("— HABITUAL").font(KX.mono(8)).foregroundStyle(KX.tinta)
                                Text("— \(a.ventana)").font(KX.mono(8)).foregroundStyle(KX.arcilla)
                            }
                        }
                        VStack(alignment: .leading, spacing: 6) {
                            fila("PISADAS SUAVES /20", a.suavesHabitual.map(String.init), a.suavesAntes.map(String.init))
                            fila("CADENCIA (PASOS/MIN)", a.cadenciaHabitual.map(String.init), a.cadenciaAntes.map(String.init))
                            fila("RODILLA AL ATERRIZAR", a.rodillaHabitual.map { String(format: "%.0f°", $0) },
                                 a.rodillaAntes.map { String(format: "%.0f°", $0) })
                            Text("Trazo = recorrido del tobillo respecto a la cadera en una zancada (vista lateral). Sesión del \(s.fecha.formatted(.dateTime.day().month(.abbreviated).locale(.kntx))).")
                                .font(KX.texto(8)).foregroundStyle(KX.gris)
                        }
                    }
                }
            }

            if opciones.carga {
                Seccion(numero: "03", titulo: "CARGA · ÚLTIMAS 4 SEMANAS") {
                    let sem = semanas()
                    HStack(alignment: .bottom, spacing: 18) {
                        ForEach(sem.indices, id: \.self) { i in
                            VStack(spacing: 3) {
                                Text(String(format: "%.1f", sem[i].1)).font(KX.mono(8))
                                Rectangle().fill(i == sem.count - 1 ? KX.petroleo : KX.tinta.opacity(0.35))
                                    .frame(width: 34, height: max(2, CGFloat(sem[i].1 / max(sem.map(\.1).max() ?? 1, 1)) * 70))
                                Text(sem[i].0).font(KX.mono(7))
                            }
                        }
                    }
                    if let a = sem.dropLast().last?.1, a > 0, let b = sem.last?.1 {
                        Text(String(format: "%+.0f %% de kilómetros esta semana", (b / a - 1) * 100)).font(KX.texto(11, .medium))
                    }
                    Text("Subidas de más de 30 % de una semana a otra se repiten antes de lesionarse (Nielsen et al. 2014).")
                        .font(KX.texto(9)).foregroundStyle(KX.gris)
                }
            }

            if opciones.tecnica {
                let ult = sesiones.filter { !$0.esBasquet && $0.tecnica != nil }.prefix(6)
                if !ult.isEmpty {
                    Seccion(numero: "04", titulo: "TÉCNICA · ÚLTIMAS SESIONES") {
                        ForEach(Array(ult)) { s in
                            let t = s.tecnica!
                            Text("\(s.fecha.formatted(.dateTime.day().month(.abbreviated).locale(.kntx))) · técnica \(t.total) · impacto \(t.impacto) · rodilla \(t.rodilla) · cadencia \(t.cadencia)\(t.constancia.map { " · constancia \($0)" } ?? "")\(s.suavesDe20.map { " · suaves \($0)/20" } ?? "")")
                                .font(KX.mono(9))
                        }
                    }
                }
            }
            Spacer()
            PiePagina()
        }
        .padding(40)
        .foregroundStyle(KX.tinta)
        .background(Color.white)
    }

    private func fila(_ k: String, _ h: String?, _ a: String?) -> some View {
        HStack {
            Text(k).font(KX.mono(8)).tracking(0.6).foregroundStyle(KX.gris).frame(width: 120, alignment: .leading)
            Text(h ?? "—").font(KX.titulo(16)).frame(width: 40, alignment: .leading)
            Text(a ?? "—").font(KX.titulo(16)).foregroundStyle(KX.arcilla)
        }
    }

    private func semanas() -> [(String, Double)] {
        let cal = Calendar.current
        let hoy = cal.startOfDay(for: Date())
        return (0..<4).reversed().map { i in
            let ini = cal.date(byAdding: .day, value: -7 * (i + 1) + 1, to: hoy)!
            let fin = cal.date(byAdding: .day, value: 7, to: ini)!
            let km = sesiones.filter { !$0.esBasquet && $0.fecha >= ini && $0.fecha < fin }.map(\.distanciaM).reduce(0, +) / 1000
            return (ini.formatted(.dateTime.day().month(.abbreviated).locale(.kntx)).uppercased(), km)
        }
    }
}

private struct ComparaTrazos: View {
    let habitual: [Coordenada]
    let antes: [Coordenada]
    var body: some View {
        Canvas { ctx, size in
            let a = habitual.map { CGPoint(x: $0.lat, y: $0.lon) }, b = antes.map { CGPoint(x: $0.lat, y: $0.lon) }
            let todos = a + b
            guard let x0 = todos.map(\.x).min(), let x1 = todos.map(\.x).max(),
                  let y0 = todos.map(\.y).min(), let y1 = todos.map(\.y).max() else { return }
            let s = min(size.width * 0.9 / max(x1 - x0, 1), size.height * 0.9 / max(y1 - y0, 1))
            func p(_ q: CGPoint) -> CGPoint {
                CGPoint(x: size.width / 2 + (q.x - (x0 + x1) / 2) * s, y: size.height / 2 + (q.y - (y0 + y1) / 2) * s)
            }
            func camino(_ pts: [CGPoint]) -> Path {
                var path = Path()
                for (i, q) in pts.enumerated() { if i == 0 { path.move(to: p(q)) } else { path.addLine(to: p(q)) } }
                path.closeSubpath()
                return path
            }
            ctx.stroke(camino(a), with: .color(KX.tinta), lineWidth: 1.5)
            ctx.stroke(camino(b), with: .color(KX.arcilla), lineWidth: 2)
        }
    }
}

// MARK: Pantalla «Tú decides quién ve tu salud» (lienzo · B-Equipo)

struct SaludCompartirView: View {
    @EnvironmentObject var sesiones: Sesiones
    let cerrar: () -> Void
    @State private var opciones = OpcionesExpediente()
    @State private var archivo: URL?

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Text("SALUD · COMPARTIR")
                Spacer()
                Button("CERRAR", action: cerrar).foregroundStyle(KX.tinta)
            }
            .font(KX.mono(12)).tracking(0.5)
            .padding(.horizontal, 20).frame(height: 48)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    VStack(alignment: .leading, spacing: 4) {
                        Text("Tú decides quién ve tu salud").font(KX.titulo(36))
                        Text("Nadie entra solo por decir que es médico o fisio. Siempre eres tú quien comparte.")
                            .font(KX.texto(14)).foregroundStyle(KX.gris)
                    }

                    VStack(alignment: .leading, spacing: 10) {
                        Text("OPCIÓN 1").font(KX.mono(11)).foregroundStyle(KX.petroleo)
                        Text("Enviar PDF").font(KX.titulo(26))
                        Text("Por WhatsApp o correo. Tu fisio no necesita la app.").font(KX.texto(14)).foregroundStyle(KX.gris)
                        BotonKX(titulo: "Crear y enviar PDF", estilo: .petroleo) {
                            archivo = Expediente.pdf(sesiones: sesiones.lista, checkins: sesiones.checkins,
                                                     salud: sesiones.salud, opciones: opciones)
                        }
                    }
                    .padding(16)
                    .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))

                    VStack(alignment: .leading, spacing: 6) {
                        Text("OPCIÓN 2").font(KX.mono(11)).foregroundStyle(KX.gris)
                        Text("Código de acceso").font(KX.titulo(26)).foregroundStyle(KX.gris)
                        Text("Un código de un solo uso, que vence en 24 h y que tú apruebas, para que tu fisio vea tu estado al día desde KNTX. Necesita el servidor de KNTX: llega en una versión posterior.")
                            .font(KX.texto(13)).foregroundStyle(KX.gris)
                    }
                    .padding(16)
                    .overlay(Rectangle().stroke(KX.tinta.opacity(0.25), style: StrokeStyle(lineWidth: 1, dash: [4, 3])))

                    VStack(alignment: .leading, spacing: 4) {
                        Etiqueta("Qué se comparte", color: KX.gris)
                        Toggle("Dolor y check-ins", isOn: $opciones.dolor)
                        Toggle("Carga (km por semana)", isOn: $opciones.carga)
                        Toggle("Técnica y «qué cambió antes del dolor»", isOn: $opciones.tecnica)
                        Toggle("Mapas de tus rutas", isOn: $opciones.mapas).disabled(true)
                        Text("Datos crudos y mapas van apagados por defecto.").font(KX.texto(12)).foregroundStyle(KX.gris)
                    }
                    .font(KX.texto(15))
                    .tint(KX.petroleo)
                }
                .padding(20)
            }
        }
        .background(KX.papel.ignoresSafeArea())
        .sheet(isPresented: Binding(get: { archivo != nil }, set: { if !$0 { archivo = nil } })) {
            if let u = archivo { HojaCompartir(items: [u]) }
        }
    }
}
