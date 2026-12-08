import SwiftUI

/// «Tu mes en KNTX»: historia para compartir con todo un mes.
struct ResumenMesView: View {
    @EnvironmentObject var sesiones: Sesiones
    @State private var mes: Date = Calendar.current.date(from: Calendar.current.dateComponents([.year, .month], from: Date()))!
    @State private var items: [Any]?

    private var meses: [Date] {
        let cal = Calendar.current
        let l = Set(sesiones.lista.map { cal.date(from: cal.dateComponents([.year, .month], from: $0.fecha))! })
        return l.sorted(by: >)
    }
    private var delMes: [ResumenSesion] {
        let cal = Calendar.current
        return sesiones.lista.filter { cal.isDate($0.fecha, equalTo: mes, toGranularity: .month) }
    }

    var body: some View {
        PaginaPerfil(titulo: "Tu mes") {
            if meses.isEmpty {
                Text("Cuando tengas sesiones, aquí armamos la historia de tu mes.")
                    .font(KX.texto(14)).foregroundStyle(KX.gris)
            } else {
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 6) {
                        ForEach(meses, id: \.self) { m in
                            Chip(texto: m.formatted(.dateTime.month(.abbreviated).year(.twoDigits).locale(.kntx)),
                                 activo: Calendar.current.isDate(m, equalTo: mes, toGranularity: .month)) {
                                withAnimation(.snappy) { mes = m }
                            }
                        }
                    }
                }
                GeometryReader { g in
                    TarjetaMes(mes: mes, sesiones: delMes)
                        .environment(\.colorScheme, .light)
                        .scaleEffect(g.size.width / 1080, anchor: .topLeading)
                        .frame(width: g.size.width, height: g.size.width * 1920 / 1080, alignment: .topLeading)
                }
                .aspectRatio(1080 / 1920, contentMode: .fit)
                .clipped()
                .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
                .id(mes)
                .transition(.opacity)

                BotonKX(titulo: "Compartir mi mes", estilo: .petroleo) { compartir() }
            }
        }
        .onAppear { if let m = meses.first { mes = m } }
        .sheet(isPresented: Binding(get: { items != nil }, set: { if !$0 { items = nil } })) {
            HojaCompartir(items: items ?? [])
        }
    }

    @MainActor private func compartir() {
        Haptico.toque()
        let r = ImageRenderer(content: TarjetaMes(mes: mes, sesiones: delMes).environment(\.colorScheme, .light))
        r.scale = 1
        if let img = r.uiImage { items = [img] }
    }
}

struct TarjetaMes: View {
    let mes: Date
    let sesiones: [ResumenSesion]

    private var corridas: [ResumenSesion] { sesiones.filter { !$0.esBasquet } }
    private var km: Double { corridas.map(\.distanciaM).reduce(0, +) / 1000 }
    private var horas: Double { sesiones.map(\.duracion).reduce(0, +) / 3600 }
    private var saltos: Int { sesiones.compactMap { $0.basquet?.saltos.count }.reduce(0, +) }
    private var saltoMax: Double? { sesiones.compactMap { $0.basquet?.saltoMaxCm }.max() }
    private var cancion: MomentoMusical? { sesiones.compactMap(\.momentoMusical).first }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 18) {
                LogoKNTX(color: KX.trazoFoto, punto: KX.papel, grueso: 6).frame(width: 90, height: 64)
                Text("KNTX").font(KX.titulo(64, bold: true)).tracking(12)
                Spacer()
                Text("MI MES").font(KX.mono(30)).foregroundStyle(KX.trazoFoto)
            }
            Text(mes.formatted(.dateTime.month(.wide).locale(.kntx)).uppercased())
                .font(KX.titulo(190, bold: true)).lineLimit(1).minimumScaleFactor(0.5)
                .padding(.top, 70)
            Text(mes.formatted(.dateTime.year().locale(.kntx)))
                .font(KX.mono(40)).foregroundStyle(KX.trazoFoto)

            trazos
                .frame(height: 560)
                .padding(.vertical, 30)

            HStack(spacing: 0) {
                if km > 0.05 { dato("KM", String(format: "%.1f", km)) }
                dato("SESIONES", "\(sesiones.count)")
                dato("HORAS", String(format: "%.1f", horas))
                if saltos > 0 { dato("SALTOS", "\(saltos)") }
            }
            Rectangle().fill(KX.papel.opacity(0.35)).frame(height: 3).padding(.vertical, 36)
            if let c = cancion {
                Text("★ MI CANCIÓN DEL MES").font(KX.mono(28)).foregroundStyle(KX.trazoFoto)
                Text("♪ \(c.titulo)\(c.artista.isEmpty ? "" : " — \(c.artista)")")
                    .font(KX.titulo(56, bold: true)).lineLimit(2).padding(.top, 8)
            } else if let s = saltoMax {
                Text("★ MI SALTO MÁS ALTO").font(KX.mono(28)).foregroundStyle(KX.trazoFoto)
                Text(String(format: "%.0f cm", s)).font(KX.titulo(80, bold: true)).padding(.top, 8)
            }
            Spacer(minLength: 0)
        }
        .foregroundStyle(KX.papel)
        .padding(90)
        .frame(width: 1080, height: 1920, alignment: .topLeading)
        .background(LinearGradient(colors: [Color(hex: 0x11566A), KX.petroleoOscuro], startPoint: .top, endPoint: .bottom))
    }

    /// Todos los trazos del mes encimados: el más reciente en blanco.
    private var trazos: some View {
        Canvas { ctx, size in
            let lista = corridas.compactMap { s in s.trazo.map { $0.map { CGPoint(x: $0.lat, y: $0.lon) } } }
            guard !lista.isEmpty else { return }
            let aj = Geo.ajustar(lista.flatMap { $0 }, en: CGRect(origin: .zero, size: size), margen: 0.08)
            var i = 0
            var tramos: [[CGPoint]] = []
            for t in lista { tramos.append(Array(aj[i..<(i + t.count)])); i += t.count }
            for t in tramos.dropFirst().reversed() {
                ctx.stroke(Geo.camino(t, cerrar: true), with: .color(KX.trazoFoto.opacity(0.45)),
                           style: StrokeStyle(lineWidth: 3, lineCap: .round, lineJoin: .round))
            }
            if let ultimo = tramos.first {
                ctx.stroke(Geo.camino(ultimo, cerrar: true), with: .color(KX.papel),
                           style: StrokeStyle(lineWidth: 9, lineCap: .round, lineJoin: .round))
            }
        }
    }

    private func dato(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(t).font(KX.mono(26)).foregroundStyle(KX.trazoFoto)
            Text(v).font(KX.titulo(96, bold: true)).lineLimit(1).minimumScaleFactor(0.6)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
