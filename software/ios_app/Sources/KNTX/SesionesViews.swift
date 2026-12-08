import SwiftUI
import MapKit

// MARK: Miniaturas

/// Tu trazo de esa sesión, chiquito (para tarjetas y galería).
struct MiniTrazo: View {
    let s: ResumenSesion
    var color: Color = KX.petroleo
    var grueso: CGFloat = 2
    var conZancadas = false
    var body: some View {
        Canvas { ctx, size in
            let r = CGRect(origin: .zero, size: size)
            let medio = (s.trazo ?? []).map { CGPoint(x: $0.lat, y: $0.lon) }
            let zs = conZancadas ? (s.zancadasTrazo ?? []).map { $0.map { CGPoint(x: $0.lat, y: $0.lon) } } : []
            let aj = Geo.ajustar(zs.flatMap { $0 } + medio, en: r, margen: 0.1)
            guard !aj.isEmpty else { return }
            var i = 0
            for (n, z) in zs.enumerated() {
                let pts = Array(aj[i..<(i + z.count)]); i += z.count
                let tarde = n >= (s.desdeTardias ?? Int.max)
                ctx.stroke(Geo.camino(pts), with: .color((tarde ? KX.petroleo : KX.trazo).opacity(tarde ? 0.7 : 0.35)),
                           lineWidth: 0.9)
            }
            if i < aj.count {
                ctx.stroke(Geo.camino(Array(aj[i...]), cerrar: true), with: .color(color),
                           style: StrokeStyle(lineWidth: grueso, lineCap: .round, lineJoin: .round))
            }
        }
    }
}

/// Tu ruta GPS, chiquita.
struct MiniRuta: View {
    let s: ResumenSesion
    var color: Color = KX.petroleo
    var grueso: CGFloat = 2
    var body: some View {
        Canvas { ctx, size in
            let tramos = (s.ruta ?? []).filter { $0.count > 1 }
            let todos = Geo.plano(tramos.flatMap { $0 })
            let aj = Geo.ajustar(todos, en: CGRect(origin: .zero, size: size), margen: 0.1)
            guard !aj.isEmpty else { return }
            var i = 0
            for t in tramos {
                ctx.stroke(Geo.camino(Array(aj[i..<(i + t.count)])), with: .color(color),
                           style: StrokeStyle(lineWidth: grueso, lineCap: .round, lineJoin: .round))
                i += t.count
            }
        }
    }
}

/// Miniatura de la tarjeta: trazo si hay, si no la ruta, y para básquet un aro.
struct MiniaturaSesion: View {
    let s: ResumenSesion
    var body: some View {
        ZStack {
            Rectangle().fill(s.esBasquet ? KX.petroleo : KX.niebla.opacity(0.55))
            if s.esBasquet {
                VStack(spacing: 2) {
                    Text(s.basquet?.saltoMaxCm.map { String(format: "%.0f", $0) } ?? "—")
                        .font(KX.titulo(24, bold: true)).foregroundStyle(KX.papel)
                    Text("CM").font(KX.mono(9)).foregroundStyle(KX.trazoFoto)
                }
            } else if s.trazo != nil {
                MiniTrazo(s: s, grueso: 2.2).padding(6)
            } else if (s.ruta ?? []).flatMap({ $0 }).count > 1 {
                MiniRuta(s: s).padding(6)
            } else {
                LogoKNTX(color: KX.trazo, punto: KX.trazo, grueso: 1.6).padding(16)
            }
        }
        .frame(width: 66, height: 66)
    }
}

// MARK: Agrupar por día

struct DiaSesiones: Identifiable {
    let id: Date
    let sesiones: [ResumenSesion]

    var titulo: String {
        let cal = Calendar.current
        if cal.isDateInToday(id) { return "Hoy" }
        if cal.isDateInYesterday(id) { return "Ayer" }
        return id.formatted(.dateTime.weekday(.wide).locale(.kntx)).capitalized
    }
    var fechaCorta: String {
        id.formatted(.dateTime.day().month(.abbreviated).locale(.kntx)).uppercased()
    }

    static func agrupar(_ l: [ResumenSesion]) -> [DiaSesiones] {
        let cal = Calendar.current
        let grupos = Dictionary(grouping: l) { cal.startOfDay(for: $0.fecha) }
        return grupos.keys.sorted(by: >).map { DiaSesiones(id: $0, sesiones: grupos[$0]!.sorted { $0.fecha > $1.fecha }) }
    }
}

/// Encabezado de un día: barra gruesa y fecha. Marca claramente dónde empieza cada día.
struct EncabezadoDia: View {
    let dia: DiaSesiones
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Rectangle().fill(KX.tinta).frame(height: 2)
            HStack(alignment: .firstTextBaseline) {
                Text(dia.titulo.uppercased()).font(KX.titulo(22, bold: true)).tracking(0.6)
                Text(dia.fechaCorta).font(KX.mono(11)).foregroundStyle(KX.gris)
                Spacer()
                Text(resumen).font(KX.mono(11)).foregroundStyle(KX.gris)
            }
        }
    }
    private var resumen: String {
        let km = dia.sesiones.filter { !$0.esBasquet }.map(\.distanciaM).reduce(0, +) / 1000
        let n = dia.sesiones.count
        var t = n == 1 ? "1 SESIÓN" : "\(n) SESIONES"
        if km > 0.05 { t += String(format: " · %.1f KM", km) }
        return t
    }
}

// MARK: Tarjeta de sesión

struct TarjetaSesion: View {
    let s: ResumenSesion
    var body: some View {
        HStack(alignment: .top, spacing: 14) {
            MiniaturaSesion(s: s)
            VStack(alignment: .leading, spacing: 8) {
                HStack(alignment: .firstTextBaseline) {
                    Text(titulo).font(KX.titulo(20)).lineLimit(1)
                    Spacer()
                    Text(s.fecha.formatted(.dateTime.hour().minute().locale(.kntx)))
                        .font(KX.mono(11)).foregroundStyle(KX.gris)
                }
                HStack(spacing: 0) {
                    if let b = s.basquet {
                        cifra("Tiempo", formatoTiempo(s.duracion))
                        cifra("Saltos", "\(b.saltos.count)")
                        cifra("Retas", "\(b.retas.count)")
                    } else {
                        cifra("Ritmo", formatoRitmo(s.ritmoSegPorKm))
                        cifra("Tiempo", formatoTiempo(s.duracion))
                        if let tc = s.tecnica { cifra("Técnica", "\(tc.total)") }
                        else if let c = s.cadenciaMedia { cifra("Cadencia", "\(c)") }
                    }
                }
                insignias
            }
            Image(systemName: "chevron.right").font(.system(size: 12, weight: .semibold))
                .foregroundStyle(KX.gris).padding(.top, 4)
        }
        .padding(14)
        .background(KX.tarjeta)
        .overlay(Rectangle().stroke(KX.tinta.opacity(0.85), lineWidth: 1))
        .contentShape(Rectangle())
    }

    private var titulo: String {
        if s.esBasquet { return "Básquet · \(s.basquet?.retas.count ?? 0) retas" }
        if s.distanciaM > 50 { return String(format: "%.2f km", s.distanciaM / 1000) }
        return "Carrera"
    }

    @ViewBuilder private var insignias: some View {
        let dolor = s.dolores?.max(by: { $0.intensidad < $1.intensidad })
        if dolor != nil || s.momentoMusical != nil || s.recuperada == true || s.suavesDe20 != nil {
            HStack(spacing: 10) {
                if let d = dolor {
                    HStack(spacing: 4) { TrianguloAviso(); Text("\(d.zona) \(d.intensidad)/10") }
                } else if !s.esBasquet, let n = s.suavesDe20 {
                    Text("\(n)/20 SUAVES")
                }
                if s.momentoMusical != nil { Label("CANCIÓN", systemImage: "music.note").labelStyle(.titleAndIcon) }
                if s.recuperada == true { Text("RECUPERADA") }
            }
            .font(KX.mono(10)).foregroundStyle(KX.gris)
        }
    }

    private func cifra(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(t.uppercased()).font(KX.mono(9)).foregroundStyle(KX.gris)
            Text(v).font(KX.titulo(19))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

/// Lista de sesiones por día, con separación clara entre días.
struct ListaPorDia: View {
    let sesiones: [ResumenSesion]
    var body: some View {
        LazyVStack(alignment: .leading, spacing: 30) {
            ForEach(Array(DiaSesiones.agrupar(sesiones).enumerated()), id: \.element.id) { i, dia in
                VStack(alignment: .leading, spacing: 10) {
                    EncabezadoDia(dia: dia)
                    ForEach(dia.sesiones) { s in
                        NavigationLink(value: s.id) { TarjetaSesion(s: s) }
                            .buttonStyle(Presionable())
                    }
                }
                .aparecer(i)
            }
        }
    }
}

// MARK: Historial completo

struct HistorialView: View {
    @EnvironmentObject var sesiones: Sesiones
    @Environment(\.dismiss) private var dismiss
    enum Filtro: String, CaseIterable { case todo = "Todo", correr = "Correr", basquet = "Básquet" }
    @State private var filtro = Filtro.todo

    private var filtradas: [ResumenSesion] {
        switch filtro {
        case .todo: return sesiones.lista
        case .correr: return sesiones.lista.filter { !$0.esBasquet }
        case .basquet: return sesiones.lista.filter(\.esBasquet)
        }
    }
    private var meses: [(Date, [ResumenSesion])] {
        let cal = Calendar.current
        let g = Dictionary(grouping: filtradas) { cal.date(from: cal.dateComponents([.year, .month], from: $0.fecha))! }
        return g.keys.sorted(by: >).map { ($0, g[$0]!) }
    }

    var body: some View {
        VStack(spacing: 0) {
            BarraVolver(titulo: "Historial", volver: { dismiss() })
            HStack(spacing: 6) {
                ForEach(Filtro.allCases, id: \.self) { f in
                    Chip(texto: f.rawValue, activo: filtro == f) {
                        withAnimation(.snappy) { filtro = f }
                    }
                }
                Spacer()
            }
            .padding(.horizontal, 20).padding(.vertical, 12)
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 36, pinnedViews: []) {
                    if filtradas.isEmpty {
                        Text("Aún no hay sesiones aquí.").font(KX.texto(15)).foregroundStyle(KX.gris)
                    }
                    ForEach(meses, id: \.0) { mes, l in
                        VStack(alignment: .leading, spacing: 18) {
                            VStack(alignment: .leading, spacing: 4) {
                                Text(mes.formatted(.dateTime.month(.wide).year().locale(.kntx)).uppercased())
                                    .font(KX.titulo(30, bold: true))
                                Text(resumenMes(l)).font(KX.mono(11)).foregroundStyle(KX.petroleo)
                            }
                            ListaPorDia(sesiones: l)
                        }
                    }
                }
                .padding(20)
                .animation(.snappy, value: filtro)
            }
        }
        .background(KX.papel.ignoresSafeArea())
        .toolbar(.hidden, for: .navigationBar)
    }

    private func resumenMes(_ l: [ResumenSesion]) -> String {
        let km = l.filter { !$0.esBasquet }.map(\.distanciaM).reduce(0, +) / 1000
        let saltos = l.compactMap { $0.basquet?.saltos.count }.reduce(0, +)
        var p = ["\(l.count) SESIONES"]
        if km > 0.05 { p.append(String(format: "%.1f KM", km)) }
        if saltos > 0 { p.append("\(saltos) SALTOS") }
        return p.joined(separator: " · ")
    }
}

// MARK: Detalle de una sesión

struct DetalleSesionView: View {
    let id: UUID
    @EnvironmentObject var sesiones: Sesiones
    @Environment(\.dismiss) private var dismiss
    @State private var compartir = false
    @State private var revelar = false
    @State private var confirmarBorrar = false
    @State private var itemsBasquet: [Any]?

    var body: some View {
        Group {
            if let s = sesiones.lista.first(where: { $0.id == id }) {
                contenido(s)
            } else {
                Color.clear.onAppear { dismiss() }
            }
        }
        .background(KX.papel.ignoresSafeArea())
        .toolbar(.hidden, for: .navigationBar)
    }

    private func numero(_ s: ResumenSesion) -> Int {
        let corridas = sesiones.lista.filter { !$0.esBasquet }
        return corridas.count - (corridas.firstIndex { $0.id == s.id } ?? 0)
    }

    private func contenido(_ s: ResumenSesion) -> some View {
        VStack(spacing: 0) {
            BarraVolver(titulo: s.esBasquet ? "Básquet" : "Carrera", volver: { dismiss() }) {
                Menu {
                    if let a = s.archivoDatos { Text("Datos: \(a)") }
                    Button(role: .destructive) { confirmarBorrar = true } label: {
                        Label("Borrar sesión", systemImage: "trash")
                    }
                } label: {
                    Image(systemName: "ellipsis").font(.system(size: 16, weight: .semibold))
                        .foregroundStyle(KX.tinta).frame(width: 40, height: 40)
                }
            }
            ScrollView {
                VStack(alignment: .leading, spacing: 26) {
                    encabezado(s).aparecer(0)
                    if let recs = s.records, !recs.isEmpty { TarjetaRecords(records: recs).aparecer(1) }
                    if (s.ruta ?? []).flatMap({ $0 }).count > 1 { mapa(s).aparecer(1) }
                    cifras(s).aparecer(2)
                    if s.trazo != nil { bloqueTrazo(s).aparecer(3) }
                    if let t = s.tecnica { bloqueTecnica(t).aparecer(4) }
                    if let b = s.basquet { bloqueBasquet(b).aparecer(3) }
                    if let m = s.momentoMusical { bloqueMusica(m).aparecer(5) }
                    if let d = s.dolores, !d.isEmpty { bloqueDolor(d).aparecer(6) }
                    if s.recuperada == true {
                        Text("RECUPERADA · LA APP SE CERRÓ A MEDIA SESIÓN").font(KX.mono(10)).foregroundStyle(KX.gris)
                    }
                    acciones(s).aparecer(7)
                }
                .padding(20)
                .padding(.bottom, 20)
            }
        }
        .fullScreenCover(isPresented: $compartir) {
            CompartirView(s: s, numero: numero(s)) { compartir = false }
        }
        .fullScreenCover(isPresented: $revelar) {
            RevelarTrazoView(r: s, datos: DatosTrazo.desde(s)) { revelar = false }
        }
        .sheet(isPresented: Binding(get: { itemsBasquet != nil }, set: { if !$0 { itemsBasquet = nil } })) {
            HojaCompartir(items: itemsBasquet ?? [])
        }
        .confirmationDialog("¿Borrar esta sesión?", isPresented: $confirmarBorrar, titleVisibility: .visible) {
            Button("Borrar", role: .destructive) {
                Haptico.firme()
                sesiones.borrar(s.id)
                dismiss()
            }
        } message: {
            Text("Se quita de tu historial y de tu progreso. El archivo de datos crudos se queda en tu iPhone.")
        }
    }

    private func encabezado(_ s: ResumenSesion) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(s.fecha.formatted(.dateTime.weekday(.wide).day().month(.wide).hour().minute().locale(.kntx)).uppercased())
                .font(KX.mono(11)).foregroundStyle(KX.gris)
            if s.esBasquet {
                Text("\(s.basquet?.saltos.count ?? 0) saltos").font(KX.titulo(56, bold: true))
            } else {
                HStack(alignment: .firstTextBaseline, spacing: 6) {
                    Text(String(format: "%.2f", s.distanciaM / 1000)).font(KX.titulo(64, bold: true))
                    Text("km").font(KX.titulo(24))
                }
            }
        }
    }

    private func mapa(_ s: ResumenSesion) -> some View {
        Map(initialPosition: .automatic) {
            ForEach(Array((s.ruta ?? []).enumerated()), id: \.offset) { _, tramo in
                if tramo.count > 1 {
                    MapPolyline(coordinates: tramo.map(\.coordenada))
                        .stroke(KX.petroleo, style: StrokeStyle(lineWidth: 4, lineCap: .round, lineJoin: .round))
                }
            }
        }
        .mapStyle(.standard(elevation: .flat, emphasis: .muted, pointsOfInterest: .excludingAll, showsTraffic: false))
        .mapControlVisibility(.hidden)
        .frame(height: 220)
        .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
    }

    private func cifras(_ s: ResumenSesion) -> some View {
        let items: [(String, String, String)] = {
            if let b = s.basquet {
                return [("Tiempo", formatoTiempo(s.duracion), ""),
                        ("Más alto", b.saltoMaxCm.map { String(format: "%.0f", $0) } ?? "—", "cm"),
                        ("Promedio", b.alturaMediaCm.map { String(format: "%.0f", $0) } ?? "—", "cm"),
                        ("Retas", "\(b.retas.count)", ""),
                        ("Impactos", "\(b.impactos)", ""),
                        ("Pasos", "\(s.zancadas * 2)", "")]
            }
            var l = [("Tiempo", formatoTiempo(s.duracion), ""),
                     ("Ritmo", formatoRitmo(s.ritmoSegPorKm), "/km"),
                     ("Cadencia", s.cadenciaMedia.map { "\($0)" } ?? "—", "p/min"),
                     ("Pasos", "\(s.zancadas * 2)", "")]
            if let n = s.suavesDe20 { l.append(("Suaves", "\(n)", "de 20")) }
            if let t = s.tecnica { l.append(("Técnica", "\(t.total)", "/100")) }
            return l
        }()
        return LazyVGrid(columns: [GridItem(.flexible(), spacing: 0), GridItem(.flexible(), spacing: 0), GridItem(.flexible(), spacing: 0)],
                         alignment: .leading, spacing: 0) {
            ForEach(items.indices, id: \.self) { i in
                VStack(alignment: .leading, spacing: 2) {
                    Etiqueta(items[i].0, color: KX.gris)
                    HStack(alignment: .firstTextBaseline, spacing: 3) {
                        Text(items[i].1).font(KX.titulo(30))
                        if !items[i].2.isEmpty { Text(items[i].2).font(KX.mono(10)).foregroundStyle(KX.gris) }
                    }
                }
                .padding(.vertical, 12)
                .frame(maxWidth: .infinity, alignment: .leading)
                .overlay(alignment: .top) { Rectangle().fill(KX.tinta.opacity(0.15)).frame(height: 1) }
            }
        }
    }

    private func bloqueTrazo(_ s: ResumenSesion) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Etiqueta("Tu trazo", color: KX.petroleo)
            MiniTrazo(s: s, color: KX.petroleo, grueso: 3, conZancadas: true)
                .frame(height: 220)
                .background(KX.niebla.opacity(0.35))
            Text("Cada línea es una zancada; la gruesa es tu trazo medio. Las de petróleo son del último tercio.")
                .font(KX.texto(12)).foregroundStyle(KX.gris)
        }
    }

    private func bloqueTecnica(_ t: Tecnica) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .firstTextBaseline) {
                Etiqueta("Técnica", color: KX.petroleo)
                Spacer()
                Text("\(t.total)").font(KX.titulo(34, bold: true))
                Text("/100").font(KX.mono(11)).foregroundStyle(KX.gris)
            }
            barra("Pisada suave", t.impacto)
            barra("Rodilla al aterrizar", t.rodilla)
            barra("Cadencia", t.cadencia)
            if let c = t.constancia { barra("Constancia", c) }
            Text(t.consejo).font(KX.texto(14, .medium)).padding(.top, 2)
        }
    }

    private func barra(_ nombre: String, _ v: Int) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            HStack {
                Text(nombre).font(KX.texto(13))
                Spacer()
                Text("\(v)").font(KX.mono(11))
            }
            GeometryReader { g in
                ZStack(alignment: .leading) {
                    Rectangle().fill(KX.grisClaro)
                    Rectangle().fill(KX.petroleo).frame(width: g.size.width * CGFloat(min(max(v, 0), 100)) / 100)
                }
            }
            .frame(height: 6)
        }
    }

    private func bloqueBasquet(_ b: ResumenBasquet) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Etiqueta("Por reta", color: KX.petroleo)
            HStack {
                Text("RETA").frame(width: 50, alignment: .leading)
                Text("MIN").frame(maxWidth: .infinity, alignment: .leading)
                Text("SALTOS").frame(maxWidth: .infinity, alignment: .leading)
                Text("ALTURA").frame(maxWidth: .infinity, alignment: .leading)
            }
            .font(KX.mono(10)).foregroundStyle(KX.gris)
            ForEach(b.retas, id: \.numero) { r in
                HStack {
                    Text("\(r.numero)").frame(width: 50, alignment: .leading)
                    Text(String(format: "%.0f", r.minutos)).frame(maxWidth: .infinity, alignment: .leading)
                    Text("\(r.saltos)").frame(maxWidth: .infinity, alignment: .leading)
                    Text(r.alturaMediaCm.map { String(format: "%.0f cm", $0) } ?? "—").frame(maxWidth: .infinity, alignment: .leading)
                }
                .font(KX.titulo(20))
                .padding(.vertical, 6)
                .overlay(alignment: .top) { Rectangle().fill(KX.tinta.opacity(0.12)).frame(height: 1) }
            }
            if let c = b.cambioSaltoPct {
                Text(c < -8 ? String(format: "Tu salto bajó %.0f %% de la primera a la última reta: señal de cansancio.", -c)
                     : String(format: "Tu salto se mantuvo (%+.0f %%) de la primera a la última reta.", c))
                    .font(KX.texto(14, .medium))
            }
        }
    }

    private func bloqueMusica(_ m: MomentoMusical) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Etiqueta("★ " + m.premio, color: KX.petroleo)
            Text("«\(m.frase)»").font(KX.titulo(28, bold: true))
            Text("♪ \(m.titulo)\(m.artista.isEmpty ? "" : " — \(m.artista)")").font(KX.texto(15, .medium))
            Text("\(m.explicacion) \(m.dato) · \(m.detalle)").font(KX.texto(13)).foregroundStyle(KX.gris)
        }
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(KX.niebla.opacity(0.45))
    }

    private func bloqueDolor(_ d: [MarcaDolor]) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 8) { TrianguloAviso(); Etiqueta("Dolor que marcaste", color: KX.arcilla) }
            ForEach(d.indices, id: \.self) { i in
                Text("Min \(Int(d[i].minuto / 60)) · \(d[i].zona) \(d[i].intensidad)/10 · \(d[i].accion.lowercased())")
                    .font(KX.texto(14))
            }
        }
    }

    private func acciones(_ s: ResumenSesion) -> some View {
        VStack(spacing: 10) {
            if s.trazo != nil {
                BotonKX(titulo: "Compartir", estilo: .petroleo) { Haptico.toque(); compartir = true }
                BotonKX(titulo: "Ver la revelación otra vez", estilo: .linea) { revelar = true }
            } else if s.esBasquet {
                BotonKX(titulo: "Compartir", estilo: .petroleo) { compartirBasquet(s) }
            }
        }
        .padding(.top, 6)
    }

    @MainActor private func compartirBasquet(_ s: ResumenSesion) {
        let r = ImageRenderer(content: TarjetaBasquetCompartir(s: s).frame(width: 1080, height: 1920).environment(\.colorScheme, .light))
        r.scale = 1
        if let img = r.uiImage { itemsBasquet = [img] }
    }
}

/// Historia para compartir una sesión de básquet.
struct TarjetaBasquetCompartir: View {
    let s: ResumenSesion
    var body: some View {
        let b = s.basquet
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text("KNTX").font(KX.titulo(64, bold: true)).tracking(10)
                Spacer()
                Text("BÁSQUET").font(KX.mono(30)).foregroundStyle(KX.trazoFoto)
            }
            Spacer()
            Text("MI SALTO MÁS ALTO").font(KX.mono(34)).foregroundStyle(KX.trazoFoto)
            HStack(alignment: .firstTextBaseline, spacing: 16) {
                Text(b?.saltoMaxCm.map { String(format: "%.0f", $0) } ?? "—").font(KX.titulo(380, bold: true))
                Text("cm").font(KX.titulo(110))
            }
            Rectangle().fill(KX.papel.opacity(0.4)).frame(height: 3).padding(.vertical, 40)
            HStack(spacing: 0) {
                dato("SALTOS", "\(b?.saltos.count ?? 0)")
                dato("RETAS", "\(b?.retas.count ?? 0)")
                dato("TIEMPO", formatoTiempo(s.duracion))
            }
            Spacer()
            Text(s.fecha.formatted(.dateTime.day().month(.wide).year().locale(.kntx)).uppercased())
                .font(KX.mono(30)).foregroundStyle(KX.trazoFoto)
        }
        .foregroundStyle(KX.papel)
        .padding(90)
        .frame(width: 1080, height: 1920)
        .background(LinearGradient(colors: [Color(hex: 0x11566A), KX.petroleoOscuro], startPoint: .top, endPoint: .bottom))
    }
    private func dato(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(t).font(KX.mono(28)).foregroundStyle(KX.trazoFoto)
            Text(v).font(KX.titulo(110, bold: true))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

// MARK: Piezas comunes

/// Barra superior con «‹» para regresar.
struct BarraVolver<Derecha: View>: View {
    let titulo: String
    let volver: () -> Void
    @ViewBuilder var derecha: () -> Derecha

    var body: some View {
        HStack(spacing: 6) {
            Button(action: volver) {
                Image(systemName: "chevron.left").font(.system(size: 17, weight: .semibold))
                    .frame(width: 40, height: 40)
            }
            .buttonStyle(.plain)
            Text(titulo.uppercased()).font(KX.titulo(24)).tracking(0.8)
            Spacer()
            derecha()
        }
        .foregroundStyle(KX.tinta)
        .padding(.horizontal, 12)
        .frame(height: 52)
        .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }
    }
}

extension BarraVolver where Derecha == EmptyView {
    init(titulo: String, volver: @escaping () -> Void) {
        self.init(titulo: titulo, volver: volver, derecha: { EmptyView() })
    }
}

struct Chip: View {
    let texto: String
    let activo: Bool
    let accion: () -> Void
    var body: some View {
        Button { Haptico.toque(); accion() } label: {
            Text(texto.uppercased()).font(KX.mono(11, medio: true))
                .padding(.horizontal, 12).frame(height: 32)
                .foregroundStyle(activo ? KX.papel : KX.tinta)
                .background(activo ? KX.tinta : .clear)
                .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
        }
        .buttonStyle(Presionable())
    }
}

extension DatosTrazo {
    /// Reconstruye el revelado con lo guardado de la sesión (para verlo otra vez).
    static func desde(_ s: ResumenSesion) -> DatosTrazo? {
        guard let zs = s.zancadasTrazo, !zs.isEmpty,
              let cm = s.cicloMedio, cm.count == 40, let t = s.trazo else { return nil }
        let medio = cm.map { SIMD3<Double>($0[0], $0[1], $0.count > 2 ? $0[2] : 0) }
        return DatosTrazo(angulos: Array(repeating: medio, count: zs.count),
                          zancadas: zs.map { $0.map { CGPoint(x: $0.lat, y: $0.lon) } },
                          desdeTardias: s.desdeTardias ?? Int(Double(zs.count) * 2 / 3),
                          medio: medio,
                          trazo: t.map { CGPoint(x: $0.lat, y: $0.lon) })
    }
}
