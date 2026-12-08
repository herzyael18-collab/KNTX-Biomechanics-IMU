import SwiftUI

/// Un momento destacado de tu historia en KNTX.
struct Momento: Identifiable {
    enum Tipo { case record, cancion, trazo, primera, hito, racha }
    let id = UUID()
    let tipo: Tipo
    let fecha: Date
    let titulo: String
    let detalle: String
    let sesion: ResumenSesion?
}

enum Momentos {
    /// Recorre tus sesiones de la más vieja a la más nueva y saca los momentos.
    static func calcular(_ lista: [ResumenSesion]) -> [Momento] {
        let orden = lista.sorted { $0.fecha < $1.fecha }
        var m: [Momento] = []
        var kmAcum = 0.0
        let hitos: [Double] = [10, 25, 50, 100, 250, 500, 1000]
        var primeraCarrera = false, primerBasquet = false

        for (i, s) in orden.enumerated() {
            let antes = Array(orden[..<i])
            // Primera vez
            if s.esBasquet && !primerBasquet {
                primerBasquet = true
                m.append(Momento(tipo: .primera, fecha: s.fecha, titulo: "Tu primera reta con KNTX",
                                 detalle: "\(s.basquet?.saltos.count ?? 0) saltos medidos.", sesion: s))
            } else if !s.esBasquet && !primeraCarrera {
                primeraCarrera = true
                m.append(Momento(tipo: .primera, fecha: s.fecha, titulo: "Tu primera carrera con KNTX",
                                 detalle: s.trazo != nil ? "Aquí nació tu primer trazo." : "El inicio de todo.", sesion: s))
            }
            // Récords
            let recs = s.records ?? Records.nuevos(s, anteriores: antes)
            for r in recs {
                m.append(Momento(tipo: .record, fecha: s.fecha, titulo: "Récord: \(r.titulo.lowercased())",
                                 detalle: "\(r.valor) \(r.unidad)" + (r.antes.map { " · antes \($0)" } ?? ""), sesion: s))
            }
            // Canción ganadora
            if let c = s.momentoMusical {
                m.append(Momento(tipo: .cancion, fecha: s.fecha, titulo: "«\(c.frase)»",
                                 detalle: "♪ \(c.titulo)\(c.artista.isEmpty ? "" : " — \(c.artista)") · \(c.premio.lowercased())",
                                 sesion: s))
            }
            // Tu trazo cambió
            if let cambio = cambioTrazo(s, antes: antes) {
                m.append(Momento(tipo: .trazo, fecha: s.fecha, titulo: "Tu trazo cambió", detalle: cambio, sesion: s))
            }
            // Kilómetros acumulados
            if !s.esBasquet {
                let previo = kmAcum
                kmAcum += s.distanciaM / 1000
                if let h = hitos.first(where: { previo < $0 && kmAcum >= $0 }) {
                    m.append(Momento(tipo: .hito, fecha: s.fecha, titulo: "\(Int(h)) km con KNTX",
                                     detalle: "Kilómetros medidos con tus sensores desde el día uno.", sesion: s))
                }
            }
        }
        m.append(contentsOf: rachas(orden))
        return m.sorted { $0.fecha > $1.fecha }
    }

    /// Compara el trazo con el promedio de tus últimas 3 carreras.
    private static func cambioTrazo(_ s: ResumenSesion, antes: [ResumenSesion]) -> String? {
        guard let t = s.trazo, t.count > 5 else { return nil }
        let previos = antes.reversed().compactMap(\.trazo).filter { $0.count > 5 }.prefix(3)
        guard previos.count >= 2 else { return nil }
        let n = 40
        let a = Geo.remuestrear(t.map { CGPoint(x: $0.lat, y: $0.lon) }, n)
        var prom = [CGPoint](repeating: .zero, count: n)
        for p in previos {
            let q = Geo.remuestrear(p.map { CGPoint(x: $0.lat, y: $0.lon) }, n)
            for i in 0..<n { prom[i].x += q[i].x / CGFloat(previos.count); prom[i].y += q[i].y / CGFloat(previos.count) }
        }
        func caja(_ p: [CGPoint]) -> CGSize {
            CGSize(width: (p.map(\.x).max() ?? 0) - (p.map(\.x).min() ?? 0),
                   height: (p.map(\.y).max() ?? 0) - (p.map(\.y).min() ?? 0))
        }
        let ca = caja(a), cp = caja(prom)
        let diag = max(hypot(cp.width, cp.height), 1)
        let dif = (0..<n).map { hypot(a[$0].x - prom[$0].x, a[$0].y - prom[$0].y) }.reduce(0, +) / CGFloat(n)
        guard dif / diag > 0.08 else { return nil }
        let area = ca.width * ca.height, areaP = max(cp.width * cp.height, 1)
        if area < areaP * 0.9 { return "Más compacto que en tus últimas carreras: zancada más recogida." }
        if area > areaP * 1.1 { return "Más amplio que en tus últimas carreras: zancada más abierta." }
        return "Diferente a tus últimas carreras. Mira tu detalle para comparar."
    }

    /// Semanas seguidas con al menos una sesión (3, 5, 10, 20).
    private static func rachas(_ orden: [ResumenSesion]) -> [Momento] {
        let cal = Calendar.current
        var semanas: [Date] = []
        var primeraDe: [Date: ResumenSesion] = [:]
        for s in orden {
            let w = cal.dateInterval(of: .weekOfYear, for: s.fecha)?.start ?? s.fecha
            if semanas.last != w { semanas.append(w); primeraDe[w] = s }
        }
        var m: [Momento] = []
        var racha = 1
        for i in semanas.indices.dropFirst() {
            let esperada = cal.date(byAdding: .weekOfYear, value: 1, to: semanas[i - 1])
            racha = esperada == semanas[i] ? racha + 1 : 1
            if [3, 5, 10, 20].contains(racha), let s = primeraDe[semanas[i]] {
                m.append(Momento(tipo: .racha, fecha: s.fecha, titulo: "\(racha) semanas seguidas",
                                 detalle: "Constancia: al menos una sesión cada semana.", sesion: s))
            }
        }
        return m
    }
}

// MARK: Pantalla

struct MomentsView: View {
    @EnvironmentObject var sesiones: Sesiones
    @State private var ruta = NavigationPath()
    @State private var compartir: ResumenSesion?
    @State private var items: [Any]?

    var body: some View {
        let momentos = Momentos.calcular(sesiones.lista)
        NavigationStack(path: $ruta) {
            VStack(spacing: 0) {
                EncabezadoPestana(titulo: "Moments")
                ScrollView {
                    VStack(alignment: .leading, spacing: 0) {
                        if momentos.isEmpty {
                            VStack(alignment: .leading, spacing: 10) {
                                Text("Aquí se juntan tus mejores momentos.").font(KX.titulo(34)).lineSpacing(-4)
                                Text("Récords, tu canción ganadora, cuando tu trazo cambia, tus rachas y tus kilómetros acumulados.")
                                    .font(KX.texto(15)).foregroundStyle(KX.gris)
                            }
                        }
                        ForEach(Array(porMes(momentos).enumerated()), id: \.element.0) { i, grupo in
                            Text(grupo.0.formatted(.dateTime.month(.wide).year().locale(.kntx)).uppercased())
                                .font(KX.titulo(24, bold: true))
                                .padding(.top, i == 0 ? 0 : 26).padding(.bottom, 10)
                            ForEach(Array(grupo.1.enumerated()), id: \.element.id) { j, mo in
                                FilaMomento(m: mo, ultimo: j == grupo.1.count - 1) {
                                    if let s = mo.sesion { compartirMomento(s) }
                                }
                                .aparecer(j)
                            }
                        }
                    }
                    .padding(20)
                    .padding(.bottom, 20)
                }
            }
            .background(KX.papel.ignoresSafeArea())
            .toolbar(.hidden, for: .navigationBar)
            .navigationDestination(for: UUID.self) { id in DetalleSesionView(id: id) }
        }
        .fullScreenCover(item: $compartir) { s in
            let corridas = sesiones.lista.filter { !$0.esBasquet }
            CompartirView(s: s, numero: corridas.count - (corridas.firstIndex { $0.id == s.id } ?? 0)) { compartir = nil }
        }
        .sheet(isPresented: Binding(get: { items != nil }, set: { if !$0 { items = nil } })) {
            HojaCompartir(items: items ?? [])
        }
    }

    private func porMes(_ l: [Momento]) -> [(Date, [Momento])] {
        let cal = Calendar.current
        let g = Dictionary(grouping: l) { cal.date(from: cal.dateComponents([.year, .month], from: $0.fecha))! }
        return g.keys.sorted(by: >).map { ($0, g[$0]!.sorted { $0.fecha > $1.fecha }) }
    }

    @MainActor private func compartirMomento(_ s: ResumenSesion) {
        Haptico.toque()
        if s.esBasquet {
            let r = ImageRenderer(content: TarjetaBasquetCompartir(s: s).frame(width: 1080, height: 1920)
                .environment(\.colorScheme, .light))
            r.scale = 1
            if let img = r.uiImage { items = [img] }
        } else {
            compartir = s
        }
    }
}

/// Un momento en la línea de tiempo.
struct FilaMomento: View {
    let m: Momento
    let ultimo: Bool
    let compartir: () -> Void

    var body: some View {
        HStack(alignment: .top, spacing: 14) {
            VStack(spacing: 0) {
                icono
                if !ultimo { Rectangle().fill(KX.tinta.opacity(0.2)).frame(width: 1).frame(maxHeight: .infinity) }
            }
            .frame(width: 40)

            VStack(alignment: .leading, spacing: 6) {
                if let s = m.sesion {
                    NavigationLink(value: s.id) { texto }.buttonStyle(Presionable(escala: 0.99))
                } else {
                    texto
                }
                if m.sesion != nil {
                    Button(action: compartir) {
                        HStack(spacing: 5) {
                            Text("COMPARTIR").font(KX.mono(11, medio: true))
                            Image(systemName: "arrow.up.right").font(.system(size: 10, weight: .semibold))
                        }
                        .foregroundStyle(KX.petroleo)
                    }
                    .buttonStyle(Presionable())
                }
            }
            .padding(.bottom, 22)
        }
    }

    private var texto: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(m.fecha.formatted(.dateTime.weekday(.abbreviated).day().month(.abbreviated).locale(.kntx)).uppercased())
                .font(KX.mono(10)).foregroundStyle(KX.gris)
            Text(m.titulo).font(KX.titulo(24, bold: true)).foregroundStyle(KX.tinta)
                .multilineTextAlignment(.leading)
            Text(m.detalle).font(KX.texto(14)).foregroundStyle(KX.gris)
                .multilineTextAlignment(.leading)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    @ViewBuilder private var icono: some View {
        ZStack {
            Rectangle().fill(fondo)
            switch m.tipo {
            case .trazo:
                if let s = m.sesion { MiniTrazo(s: s, color: KX.papel, grueso: 1.6).padding(5) }
            default:
                Image(systemName: simbolo).font(.system(size: 16, weight: .semibold)).foregroundStyle(KX.papel)
            }
        }
        .frame(width: 40, height: 40)
    }

    private var simbolo: String {
        switch m.tipo {
        case .record: return "star.fill"
        case .cancion: return "music.note"
        case .trazo: return "scribble"
        case .primera: return "flag.fill"
        case .hito: return "point.topleft.down.to.point.bottomright.curvepath"
        case .racha: return "calendar"
        }
    }
    private var fondo: Color {
        switch m.tipo {
        case .record, .hito: return KX.petroleo
        case .cancion, .racha: return KX.tinta
        case .trazo, .primera: return KX.trazo
        }
    }
}
