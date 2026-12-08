import SwiftUI
import UIKit

// MARK: Geometría

private func ajustar(_ pts: [CGPoint], en r: CGRect, margen: CGFloat = 0.06) -> [CGPoint] {
    guard let x0 = pts.map(\.x).min(), let x1 = pts.map(\.x).max(),
          let y0 = pts.map(\.y).min(), let y1 = pts.map(\.y).max() else { return [] }
    let w = max(x1 - x0, 0.0001), h = max(y1 - y0, 0.0001)
    let s = min(r.width * (1 - 2 * margen) / w, r.height * (1 - 2 * margen) / h)
    let ox = r.midX - (x0 + w / 2) * s, oy = r.midY - (y0 + h / 2) * s
    return pts.map { CGPoint(x: $0.x * s + ox, y: $0.y * s + oy) }
}

private func linea(_ pts: [CGPoint], cerrar: Bool = false) -> Path {
    var p = Path()
    for (i, q) in pts.enumerated() { if i == 0 { p.move(to: q) } else { p.addLine(to: q) } }
    if cerrar { p.closeSubpath() }
    return p
}

private extension Coordenada { var punto: CGPoint { CGPoint(x: lat, y: lon) } }

/// Ruta GPS proyectada (este-oeste corregido por latitud, norte arriba).
private func puntosRuta(_ ruta: [[Coordenada]]) -> [[CGPoint]] {
    let todos = ruta.flatMap { $0 }
    guard let lat0 = todos.map(\.lat).min() else { return [] }
    let k = cos(lat0 * .pi / 180)
    return ruta.map { $0.map { CGPoint(x: $0.lon * k, y: -$0.lat) } }
}

/// Dibuja los trazos (y la ruta) de una sesión en un rectángulo, usando la misma escala para todos.
private struct DibujoTrazos: View {
    let s: ResumenSesion
    let color: Color
    let acento: Color
    var grueso: CGFloat = 3
    var body: some View {
        Canvas { ctx, size in
            let r = CGRect(origin: .zero, size: size)
            let zs = (s.zancadasTrazo ?? []).map { $0.map(\.punto) }
            let medio = (s.trazo ?? []).map(\.punto)
            let todos = zs.flatMap { $0 } + medio
            let aj = ajustar(todos, en: r)
            var i = 0
            for (n, z) in zs.enumerated() {
                let pts = Array(aj[i..<(i + z.count)]); i += z.count
                let tarde = n >= (s.desdeTardias ?? Int.max)
                ctx.stroke(linea(pts), with: .color((tarde ? acento : color).opacity(tarde ? 0.8 : 0.45)), lineWidth: 1.1)
            }
            if !medio.isEmpty {
                ctx.stroke(linea(Array(aj[i...]), cerrar: true), with: .color(color),
                           style: StrokeStyle(lineWidth: grueso, lineCap: .round, lineJoin: .round))
            }
        }
    }
}

private struct DibujoRuta: View {
    let s: ResumenSesion
    let color: Color
    var body: some View {
        Canvas { ctx, size in
            let tramos = puntosRuta(s.ruta ?? [])
            let aj = ajustar(tramos.flatMap { $0 }, en: CGRect(origin: .zero, size: size), margen: 0.04)
            var i = 0
            for t in tramos {
                ctx.stroke(linea(Array(aj[i..<(i + t.count)])), with: .color(color),
                           style: StrokeStyle(lineWidth: 3, lineCap: .round, lineJoin: .round))
                i += t.count
            }
        }
    }
}

// MARK: Plantillas

/// Sticker estilo Strava, fondo transparente: ruta + trazo + cifras.
struct StickerKNTX: View {
    let s: ResumenSesion
    let color: Color
    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 10) {
                VStack(alignment: .leading, spacing: 6) {
                    if (s.ruta ?? []).flatMap({ $0 }).count > 1 {
                        DibujoRuta(s: s, color: color)
                    } else {
                        Color.clear
                    }
                    Text("RUTA").font(KX.mono(9.5, medio: true)).tracking(1.4)
                }
                Rectangle().fill(color.opacity(0.5)).frame(width: 1)
                VStack(alignment: .leading, spacing: 6) {
                    DibujoTrazos(s: s, color: color, acento: KX.trazoFoto)
                    Text("TRAZO" + (s.tecnica.map { " · TÉCNICA \($0.total)" } ?? "")).font(KX.mono(9.5, medio: true)).tracking(1.4)
                }
            }
            .frame(height: 150)
            HStack(alignment: .top, spacing: 0) {
                cifra("DISTANCIA", String(format: "%.2f km", s.distanciaM / 1000))
                cifra("RITMO", formatoRitmo(s.ritmoSegPorKm))
                cifra("TIEMPO", formatoTiempo(s.duracion))
            }
            Text("KNTX").font(KX.titulo(17, bold: true)).tracking(2.5)
        }
        .foregroundStyle(color)
        .frame(width: 300, height: 260, alignment: .topLeading)
    }
    private func cifra(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(9.5, medio: true)).tracking(1.4)
            Text(v).font(KX.titulo(32, bold: true)).lineLimit(1).minimumScaleFactor(0.6)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

/// Insignia circular con la huella de tus zancadas.
struct InsigniaKNTX: View {
    let s: ResumenSesion
    let color: Color
    var numero: Int = 1
    var body: some View {
        VStack(spacing: 10) {
            ZStack {
                Circle().stroke(color, lineWidth: 1.5).frame(width: 224, height: 224)
                Circle().stroke(color.opacity(0.6), lineWidth: 0.8).frame(width: 176, height: 176)
                TextoCircular(texto: "KNTX · LA NUEVA FORMA DE MOVERTE · \(s.fecha.formatted(.dateTime.day().month(.twoDigits).year().locale(.kntx))) · TRAZO Nº \(String(format: "%04d", numero)) · ",
                              radio: 100, color: color)
                DibujoTrazos(s: s, color: color, acento: KX.trazoFoto, grueso: 4).frame(width: 130, height: 120)
            }
            .frame(width: 240, height: 240)
            Text(String(format: "%.2f KM", s.distanciaM / 1000)).font(KX.titulo(62, bold: true))
            Rectangle().fill(color).frame(width: 220, height: 1.5)
            HStack(spacing: 0) {
                cifra("RITMO", formatoRitmo(s.ritmoSegPorKm))
                cifra("TIEMPO", formatoTiempo(s.duracion))
                cifra("TÉCNICA", s.tecnica.map { "\($0.total)" } ?? "—")
            }
            .frame(width: 220)
        }
        .foregroundStyle(color)
        .frame(width: 300, height: 400)
    }
    private func cifra(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(10, medio: true)).tracking(1)
            Text(v).font(KX.titulo(26))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct TextoCircular: View {
    let texto: String
    let radio: CGFloat
    let color: Color
    var body: some View {
        let letras = Array(texto)
        let paso = 360.0 / Double(max(letras.count, 1))
        ZStack {
            ForEach(letras.indices, id: \.self) { i in
                Text(String(letras[i]))
                    .font(KX.mono(10.5, medio: true))
                    .foregroundStyle(color)
                    .offset(y: -radio)
                    .rotationEffect(.degrees(Double(i) * paso))
            }
        }
    }
}

/// Tarjeta vertical (historia): una zancada en 8 instantes + técnica + cifras.
struct TarjetaZancada: View {
    let s: ResumenSesion
    var body: some View {
        let ciclo = (s.cicloMedio ?? []).compactMap { $0.count == 3 ? SIMD3($0[0], $0[1], $0[2]) : nil }
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .firstTextBaseline) {
                Text("KNTX").font(KX.titulo(20, bold: true)).tracking(1.6)
                Spacer()
                Text(s.fecha.formatted(.dateTime.day().month(.twoDigits).year().locale(.kntx)) + " · CARRERA")
                    .font(KX.mono(11)).tracking(0.6)
            }
            ZStack(alignment: .bottom) {
                if ciclo.count == 40 {
                    ForEach(0..<8, id: \.self) { k in
                        let a = ciclo[k * 5]
                        PiernaView(cadera: a.x, rodilla: a.y, tobillo: a.z, suelo: false,
                                   contorno: KX.papel.opacity(0.35 + 0.65 * Double(k) / 7), grosor: 1.6)
                            .frame(width: 200, height: 300)
                            .offset(x: CGFloat(k) * 26 - 92)
                    }
                }
                Rectangle().fill(Color(hex: 0x3A3A3A)).frame(height: 1).padding(.bottom, 12)
            }
            .frame(height: 300)
            .padding(.horizontal, -24)
            .clipped()
            Text("UNA ZANCADA, 8 INSTANTES").font(KX.mono(11)).tracking(0.6).foregroundStyle(Color(hex: 0xB5B0A6))
            HStack(alignment: .bottom, spacing: 10) {
                Text(s.tecnica.map { "\($0.total)" } ?? "—").font(KX.titulo(120)).tracking(-3)
                Text("TÉCNICA\n/100").font(KX.mono(12)).padding(.bottom, 10)
            }
            Spacer(minLength: 0)
            HStack(spacing: 0) {
                cifra("DISTANCIA", String(format: "%.2f km", s.distanciaM / 1000), KX.papel)
                cifra("RITMO", formatoRitmo(s.ritmoSegPorKm) + " /km", KX.papel)
                cifra("PASOS SUAVES", s.suavesDe20.map { "\($0)/20" } ?? "—", KX.trazoFoto)
            }
            .padding(.top, 10)
            .overlay(alignment: .top) { Rectangle().fill(KX.papel).frame(height: 1) }
        }
        .foregroundStyle(KX.papel)
        .padding(24)
        .frame(width: 360, height: 640)
        .background(KX.tinta)
    }
    private func cifra(_ t: String, _ v: String, _ c: Color) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(10)).tracking(0.6).foregroundStyle(Color(hex: 0xB5B0A6))
            Text(v).font(KX.titulo(26)).foregroundStyle(c).lineLimit(1).minimumScaleFactor(0.6)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

// MARK: Pantalla de compartir

struct CompartirView: View {
    let s: ResumenSesion
    var numero: Int = 1
    let cerrar: () -> Void

    enum Plantilla: String, CaseIterable, Identifiable {
        case record, rutaTrazo, huella, ruta, insignia, historia, antesDespues, cancion, video
        var id: String { rawValue }
        var nombre: String {
            switch self {
            case .record: return "Récord"
            case .rutaTrazo: return "Ruta + trazo"
            case .huella: return "Trazo"
            case .ruta: return "Ruta"
            case .insignia: return "Insignia"
            case .historia: return "8 instantes"
            case .antesDespues: return "Inicio vs final"
            case .cancion: return "Tu canción"
            case .video: return "Video"
            }
        }
        /// Sticker con fondo transparente para pegar sobre una foto.
        var transparente: Bool { [Plantilla.rutaTrazo, .huella, .ruta, .insignia, .cancion].contains(self) }
    }
    @State private var plantilla = Plantilla.rutaTrazo
    @State private var claro = true
    @State private var compartirItems: [Any]?
    @State private var copiado = false
    @State private var exportando: Double?

    private var colorSticker: Color { claro ? .white : KX.tinta }
    private var tieneRuta: Bool { (s.ruta ?? []).flatMap { $0 }.count > 1 }

    private var disponibles: [Plantilla] {
        Plantilla.allCases.filter {
            switch $0 {
            case .ruta: return tieneRuta
            case .cancion: return s.momentoMusical != nil
            case .record: return !(s.records ?? []).isEmpty
            case .video: return tieneRuta && s.trazo != nil
            case .antesDespues: return (s.zancadasTrazo?.count ?? 0) >= 6
            default: return true
            }
        }
    }

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Text("COMPARTIR")
                Spacer()
                Button("CERRAR", action: cerrar).foregroundStyle(KX.tinta)
            }
            .font(KX.mono(12)).tracking(0.5)
            .padding(.horizontal, 20).frame(height: 48)
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }

            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 6) {
                    ForEach(disponibles) { p in
                        Button { plantilla = p } label: {
                            Text(p.nombre.uppercased()).font(KX.mono(11, medio: true))
                                .padding(.horizontal, 12).frame(height: 36)
                                .foregroundStyle(plantilla == p ? KX.papel : KX.tinta)
                                .background(plantilla == p ? KX.tinta : .clear)
                                .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
                        }
                        .buttonStyle(.plain)
                    }
                }
                .padding(.horizontal, 20)
            }
            .padding(.vertical, 14)

            ZStack {
                if plantilla.transparente {
                    LinearGradient(colors: claro ? [Color(hex: 0x3A4A4E), Color(hex: 0x14191B)]
                                                 : [Color(hex: 0xE9E5DC), Color(hex: 0xC9C3B6)],
                                   startPoint: .topLeading, endPoint: .bottomTrailing)
                }
                if plantilla == .video {
                    TimelineView(.animation) { tl in
                        CuadroMorph(s: s, t: tl.date.timeIntervalSinceReferenceDate)
                    }
                    .scaleEffect(0.62)
                } else {
                    vistaPlantilla
                        .scaleEffect([Plantilla.historia, .antesDespues, .record].contains(plantilla) ? 0.62 : 1)
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .clipped()
            .environment(\.colorScheme, .light)

            VStack(spacing: 10) {
                if plantilla.transparente {
                    Toggle(isOn: $claro) {
                        Text(claro ? "BLANCO · PARA FOTOS OSCURAS" : "TINTA · PARA FOTOS CLARAS").font(KX.mono(11))
                    }
                    .tint(KX.petroleo)
                }
                if let p = exportando {
                    ProgressView(value: p) { Text("CREANDO VIDEO…").font(KX.mono(11)) }.tint(KX.petroleo)
                }
                HStack(spacing: 10) {
                    if plantilla.transparente {
                        BotonKX(titulo: copiado ? "Copiado ✓" : "Copiar sticker", estilo: .linea) {
                            if let img = imagen(), let png = img.pngData() {
                                UIPasteboard.general.setData(png, forPasteboardType: "public.png")
                                copiado = true
                            }
                        }
                    }
                    BotonKX(titulo: "Compartir", estilo: .petroleo) { compartir() }
                        .disabled(exportando != nil)
                }
                Text(ayuda).font(KX.texto(12)).foregroundStyle(KX.gris).multilineTextAlignment(.center)
            }
            .padding(20)
        }
        .background(KX.papel.ignoresSafeArea())
        .onChange(of: plantilla) { _, _ in copiado = false }
        .onAppear { if !(s.records ?? []).isEmpty { plantilla = .record } }
        .onChange(of: claro) { _, _ in copiado = false }
        .sheet(isPresented: Binding(get: { compartirItems != nil }, set: { if !$0 { compartirItems = nil } })) {
            HojaCompartir(items: compartirItems ?? [])
        }
    }

    private var ayuda: String {
        switch plantilla {
        case .cancion: return "Pega el sticker en tu historia y agrégale «\(s.momentoMusical?.titulo ?? "")» con el sticker de música."
        case .video: return "Video de 5 s en bucle para tus historias."
        default: return plantilla.transparente ? "Copia el sticker y pégalo sobre tu foto en Instagram, como en Strava." : ""
        }
    }

    @ViewBuilder private var vistaPlantilla: some View {
        switch plantilla {
        case .record: TarjetaRecordCompartir(s: s)
        case .rutaTrazo: StickerKNTX(s: s, color: colorSticker)
        case .huella: StickerHuella(s: s, color: colorSticker, numero: numero)
        case .ruta: StickerRuta(s: s, color: colorSticker)
        case .insignia: InsigniaKNTX(s: s, color: colorSticker, numero: numero)
        case .historia: TarjetaZancada(s: s)
        case .antesDespues: TarjetaAntesDespues(s: s)
        case .cancion:
            if let m = s.momentoMusical { TarjetaCancion(s: s, m: m, color: colorSticker) }
        case .video: CuadroMorph(s: s, t: 0)
        }
    }

    private func compartir() {
        if plantilla == .video {
            exportando = 0
            Task { @MainActor in
                let url = await VideoMorph.exportar(s) { exportando = $0 }
                exportando = nil
                if let u = url { compartirItems = [u] }
            }
        } else if let img = imagen() {
            compartirItems = [img]
        }
    }

    @MainActor private func imagen() -> UIImage? {
        let r = ImageRenderer(content: vistaPlantilla.environment(\.colorScheme, .light))
        r.scale = 3
        r.isOpaque = !plantilla.transparente
        return r.uiImage
    }
}

/// Hoja de compartir de iOS (WhatsApp, Instagram, Fotos, AirDrop…).
struct HojaCompartir: UIViewControllerRepresentable {
    let items: [Any]
    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: items, applicationActivities: nil)
    }
    func updateUIViewController(_ vc: UIActivityViewController, context: Context) {}
}
