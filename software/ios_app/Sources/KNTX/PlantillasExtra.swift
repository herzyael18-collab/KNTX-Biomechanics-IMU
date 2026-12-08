import SwiftUI
import AVFoundation
import UIKit

// MARK: Geometría compartida

enum Geo {
    static func ajustar(_ pts: [CGPoint], en r: CGRect, margen: CGFloat = 0.06) -> [CGPoint] {
        guard let x0 = pts.map(\.x).min(), let x1 = pts.map(\.x).max(),
              let y0 = pts.map(\.y).min(), let y1 = pts.map(\.y).max() else { return [] }
        let w = max(x1 - x0, 0.0001), h = max(y1 - y0, 0.0001)
        let s = min(r.width * (1 - 2 * margen) / w, r.height * (1 - 2 * margen) / h)
        let ox = r.midX - (x0 + w / 2) * s, oy = r.midY - (y0 + h / 2) * s
        return pts.map { CGPoint(x: $0.x * s + ox, y: $0.y * s + oy) }
    }

    static func camino(_ pts: [CGPoint], cerrar: Bool = false) -> Path {
        var p = Path()
        for (i, q) in pts.enumerated() { if i == 0 { p.move(to: q) } else { p.addLine(to: q) } }
        if cerrar { p.closeSubpath() }
        return p
    }

    /// Lat/lon → plano (norte arriba).
    static func plano(_ c: [Coordenada]) -> [CGPoint] {
        guard let lat0 = c.map(\.lat).min() else { return [] }
        let k = cos(lat0 * .pi / 180)
        return c.map { CGPoint(x: $0.lon * k, y: -$0.lat) }
    }

    /// Remuestrea una línea a n puntos repartidos por distancia.
    static func remuestrear(_ pts: [CGPoint], _ n: Int) -> [CGPoint] {
        guard pts.count > 1 else { return Array(repeating: pts.first ?? .zero, count: n) }
        var acum: [CGFloat] = [0]
        for i in 1..<pts.count { acum.append(acum[i - 1] + hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y)) }
        let total = max(acum.last!, 0.0001)
        var j = 0
        return (0..<n).map { k in
            let d = total * CGFloat(k) / CGFloat(n - 1)
            while j < acum.count - 2 && acum[j + 1] < d { j += 1 }
            let f = (d - acum[j]) / max(acum[j + 1] - acum[j], 0.0001)
            return CGPoint(x: pts[j].x + (pts[j + 1].x - pts[j].x) * f, y: pts[j].y + (pts[j + 1].y - pts[j].y) * f)
        }
    }
}

private func trazos(_ s: ResumenSesion) -> [[CGPoint]] {
    (s.zancadasTrazo ?? []).map { $0.map { CGPoint(x: $0.lat, y: $0.lon) } }
}
private func trazoMedio(_ s: ResumenSesion) -> [CGPoint] { (s.trazo ?? []).map { CGPoint(x: $0.lat, y: $0.lon) } }

// MARK: Solo huella (sticker transparente)

struct StickerHuella: View {
    let s: ResumenSesion
    let color: Color
    var numero = 1
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Canvas { ctx, size in
                let zs = trazos(s), m = trazoMedio(s)
                let aj = Geo.ajustar(zs.flatMap { $0 } + m, en: CGRect(origin: .zero, size: size))
                var i = 0
                for (n, z) in zs.enumerated() {
                    let tarde = n >= (s.desdeTardias ?? .max)
                    ctx.stroke(Geo.camino(Array(aj[i..<(i + z.count)])),
                               with: .color((tarde ? KX.trazoFoto : color).opacity(tarde ? 0.85 : 0.4)), lineWidth: 1.2)
                    i += z.count
                }
                if !m.isEmpty {
                    ctx.stroke(Geo.camino(Array(aj[i...]), cerrar: true), with: .color(color),
                               style: StrokeStyle(lineWidth: 4.5, lineCap: .round, lineJoin: .round))
                }
            }
            .frame(height: 200)
            Text("TRAZO Nº \(String(format: "%04d", numero)) · \(s.fecha.formatted(.dateTime.day().month(.twoDigits).locale(.kntx)))")
                .font(KX.mono(10, medio: true)).tracking(1.4)
            HStack(alignment: .firstTextBaseline) {
                Text(String(format: "%.2f km", s.distanciaM / 1000)).font(KX.titulo(40, bold: true))
                Spacer()
                if let t = s.tecnica { Text("TÉCNICA \(t.total)").font(KX.mono(11, medio: true)).tracking(1.2) }
            }
            Text("KNTX").font(KX.titulo(17, bold: true)).tracking(2.5)
        }
        .foregroundStyle(color)
        .frame(width: 300, height: 320)
    }
}

// MARK: Solo ruta (sticker transparente)

struct StickerRuta: View {
    let s: ResumenSesion
    let color: Color
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Canvas { ctx, size in
                let tramos = (s.ruta ?? []).map(Geo.plano)
                let todos = Geo.plano((s.ruta ?? []).flatMap { $0 })
                guard !todos.isEmpty else { return }
                let aj = Geo.ajustar(todos, en: CGRect(origin: .zero, size: size), margen: 0.04)
                var i = 0
                for t in tramos {
                    ctx.stroke(Geo.camino(Array(aj[i..<(i + t.count)])), with: .color(color),
                               style: StrokeStyle(lineWidth: 4, lineCap: .round, lineJoin: .round))
                    i += t.count
                }
            }
            .frame(height: 200)
            HStack(alignment: .top, spacing: 0) {
                cifra("DISTANCIA", String(format: "%.2f km", s.distanciaM / 1000))
                cifra("RITMO", formatoRitmo(s.ritmoSegPorKm))
                cifra("TIEMPO", formatoTiempo(s.duracion))
            }
            Text("KNTX").font(KX.titulo(17, bold: true)).tracking(2.5)
        }
        .foregroundStyle(color)
        .frame(width: 300, height: 320)
    }
    private func cifra(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(9.5, medio: true)).tracking(1.4)
            Text(v).font(KX.titulo(30, bold: true)).lineLimit(1).minimumScaleFactor(0.6)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

// MARK: Al inicio vs al final (lienzo · B-Clip)

struct TarjetaAntesDespues: View {
    let s: ResumenSesion
    var body: some View {
        let zs = trazos(s)
        let corte = s.desdeTardias ?? zs.count
        let inicio = Array(zs.prefix(min(corte, max(zs.count / 3, 1))))
        let alFinal = Array(zs.suffix(from: min(corte, zs.count)))
        VStack(alignment: .leading, spacing: 14) {
            HStack(alignment: .firstTextBaseline) {
                Text("KNTX").font(KX.titulo(20, bold: true)).tracking(1.6)
                Spacer()
                Text(s.fecha.formatted(.dateTime.day().month(.twoDigits).year().locale(.kntx))).font(KX.mono(11))
            }
            Text("Así cambió\ntu zancada").font(KX.titulo(48)).lineSpacing(-6)
            HStack(spacing: 12) {
                panel("AL INICIO", inicio, KX.tinta)
                panel("AL FINAL", alFinal, KX.petroleo)
            }
            .frame(height: 250)
            Text("Cada línea es una zancada real: el recorrido de tu tobillo visto de lado.")
                .font(KX.texto(13)).foregroundStyle(KX.gris)
            Spacer(minLength: 0)
            HStack(spacing: 0) {
                cifra("DISTANCIA", String(format: "%.2f km", s.distanciaM / 1000))
                cifra("TÉCNICA", s.tecnica.map { "\($0.total)" } ?? "—")
                cifra("PASOS SUAVES", s.suavesDe20.map { "\($0)/20" } ?? "—")
            }
            .padding(.top, 10)
            .overlay(alignment: .top) { Rectangle().fill(KX.tinta).frame(height: 1) }
        }
        .foregroundStyle(KX.tinta)
        .padding(24)
        .frame(width: 360, height: 640)
        .background(KX.papel)
    }
    private func panel(_ t: String, _ zs: [[CGPoint]], _ c: Color) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(t).font(KX.mono(11, medio: true)).foregroundStyle(c)
            Canvas { ctx, size in
                let aj = Geo.ajustar(zs.flatMap { $0 }, en: CGRect(origin: .zero, size: size))
                var i = 0
                for z in zs {
                    ctx.stroke(Geo.camino(Array(aj[i..<(i + z.count)])), with: .color(c.opacity(0.6)), lineWidth: 1.4)
                    i += z.count
                }
            }
            .overlay(Rectangle().stroke(KX.tinta.opacity(0.15)))
        }
    }
    private func cifra(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(10)).tracking(0.6).foregroundStyle(KX.gris)
            Text(v).font(KX.titulo(26))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

// MARK: Canción (Apple Music)

struct TarjetaCancion: View {
    let s: ResumenSesion
    let m: MomentoMusical
    let color: Color
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 8) {
                Image(systemName: "star.fill").font(.system(size: 13))
                    .foregroundStyle(KX.trazoFoto)
                Text(m.premio).font(KX.mono(11, medio: true)).tracking(1.4)
            }
            Text(m.frase).font(KX.titulo(46, bold: true)).lineSpacing(-6)
                .fixedSize(horizontal: false, vertical: true)
            HStack(spacing: 8) {
                Image(systemName: "music.note").font(.system(size: 16, weight: .semibold))
                VStack(alignment: .leading, spacing: 0) {
                    Text(m.titulo).font(KX.titulo(24)).lineLimit(1)
                    Text(m.artista).font(KX.mono(11)).lineLimit(1)
                }
            }
            .padding(.vertical, 8)
            .overlay(alignment: .top) { Rectangle().fill(color.opacity(0.5)).frame(height: 1) }
            .overlay(alignment: .bottom) { Rectangle().fill(color.opacity(0.5)).frame(height: 1) }
            Text(m.dato).font(KX.titulo(36))
            Text(m.explicacion).font(KX.texto(13, .medium))
            Text(m.detalle.uppercased()).font(KX.mono(9.5)).tracking(1)
            if let t = m.tramo, t.count > 1, let ruta = s.ruta {
                Canvas { ctx, size in
                    let todos = Geo.plano(ruta.flatMap { $0 } + t)
                    let aj = Geo.ajustar(todos, en: CGRect(origin: .zero, size: size), margen: 0.05)
                    let nRuta = ruta.flatMap { $0 }.count
                    ctx.stroke(Geo.camino(Array(aj[0..<nRuta])), with: .color(color.opacity(0.35)),
                               style: StrokeStyle(lineWidth: 2.5, lineCap: .round, lineJoin: .round))
                    ctx.stroke(Geo.camino(Array(aj[nRuta...])), with: .color(KX.trazoFoto),
                               style: StrokeStyle(lineWidth: 5, lineCap: .round, lineJoin: .round))
                }
                .frame(height: 90)
            }
            Text("KNTX").font(KX.titulo(17, bold: true)).tracking(2.5)
        }
        .foregroundStyle(color)
        .frame(width: 300, alignment: .leading)
        .fixedSize(horizontal: false, vertical: true)
    }
}

// MARK: Video: la ruta se convierte en tu trazo (lienzo · B-Morph)

struct CuadroMorph: View {
    let s: ResumenSesion
    let t: Double                 // segundos
    static let duracion = 5.0
    private static let n = 160

    var body: some View {
        let ruta = Geo.remuestrear(Geo.plano((s.ruta ?? []).flatMap { $0 }), Self.n)
        let medio = trazoMedio(s)
        let trazo = Geo.remuestrear(medio + (medio.first.map { [$0] } ?? []), Self.n)
        let m = Self.mezcla(t)
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("KNTX").font(KX.titulo(20, bold: true)).tracking(1.6)
                Spacer()
                Text(m < 0.5 ? "TU RUTA" : "TU TRAZO").font(KX.mono(12, medio: true)).tracking(1.4)
                    .foregroundStyle(KX.trazoFoto)
            }
            Canvas { ctx, size in
                let r = CGRect(origin: .zero, size: size)
                let a = Geo.ajustar(ruta, en: r), b = Geo.ajustar(trazo, en: r, margen: 0.14)
                guard a.count == b.count, !a.isEmpty else { return }
                let pts = zip(a, b).map { CGPoint(x: $0.x + ($1.x - $0.x) * m, y: $0.y + ($1.y - $0.y) * m) }
                ctx.stroke(Geo.camino(pts), with: .color(KX.papel),
                           style: StrokeStyle(lineWidth: 5, lineCap: .round, lineJoin: .round))
            }
            Text("Tu ruta por la ciudad y la forma de tu zancada: las dos son tuyas.")
                .font(KX.texto(13)).foregroundStyle(Color(hex: 0xB5B0A6))
            HStack(spacing: 0) {
                cifra("DISTANCIA", String(format: "%.2f km", s.distanciaM / 1000))
                cifra("RITMO", formatoRitmo(s.ritmoSegPorKm))
                cifra("TÉCNICA", s.tecnica.map { "\($0.total)" } ?? "—")
            }
            .padding(.top, 10)
            .overlay(alignment: .top) { Rectangle().fill(KX.papel).frame(height: 1) }
        }
        .foregroundStyle(KX.papel)
        .padding(24)
        .frame(width: 360, height: 640)
        .background(KX.tinta)
    }
    private func cifra(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(10)).tracking(0.6).foregroundStyle(Color(hex: 0xB5B0A6))
            Text(v).font(KX.titulo(26))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    /// 0 = ruta, 1 = trazo. Ruta 1.2 s → transforma → trazo 1.4 s → regresa (bucle).
    static func mezcla(_ t: Double) -> Double {
        let x = t.truncatingRemainder(dividingBy: duracion)
        func ez(_ v: Double) -> Double { let c = min(max(v, 0), 1); return (1 - cos(c * .pi)) / 2 }
        if x < 1.2 { return 0 }
        if x < 2.4 { return ez((x - 1.2) / 1.2) }
        if x < 3.8 { return 1 }
        return 1 - ez((x - 3.8) / 1.2)
    }
}

@MainActor
enum VideoMorph {
    /// Exporta el video (9:16, 1080×1920, 5 s en bucle) para historias.
    static func exportar(_ s: ResumenSesion, progreso: (Double) -> Void) async -> URL? {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("KNTX_ruta_y_trazo.mp4")
        try? FileManager.default.removeItem(at: url)
        guard let w = try? AVAssetWriter(outputURL: url, fileType: .mp4) else { return nil }
        let entrada = AVAssetWriterInput(mediaType: .video, outputSettings: [
            AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: 1080, AVVideoHeightKey: 1920])
        let adaptador = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: entrada, sourcePixelBufferAttributes: [
            kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB,
            kCVPixelBufferWidthKey as String: 1080, kCVPixelBufferHeightKey as String: 1920])
        w.add(entrada)
        guard w.startWriting() else { return nil }
        w.startSession(atSourceTime: .zero)
        let fps = 30, total = Int(CuadroMorph.duracion) * fps
        for f in 0..<total {
            let r = ImageRenderer(content: CuadroMorph(s: s, t: Double(f) / Double(fps)).environment(\.colorScheme, .light))
            r.scale = 3
            guard let cg = r.cgImage else { continue }
            while !entrada.isReadyForMoreMediaData { try? await Task.sleep(nanoseconds: 5_000_000) }
            if let pool = adaptador.pixelBufferPool, let pb = buffer(cg, pool) {
                adaptador.append(pb, withPresentationTime: CMTime(value: Int64(f), timescale: Int32(fps)))
            }
            progreso(Double(f + 1) / Double(total))
        }
        entrada.markAsFinished()
        await withCheckedContinuation { (c: CheckedContinuation<Void, Never>) in w.finishWriting { c.resume() } }
        return w.status == .completed ? url : nil
    }

    private static func buffer(_ img: CGImage, _ pool: CVPixelBufferPool) -> CVPixelBuffer? {
        var pb: CVPixelBuffer?
        CVPixelBufferPoolCreatePixelBuffer(nil, pool, &pb)
        guard let b = pb else { return nil }
        CVPixelBufferLockBaseAddress(b, [])
        defer { CVPixelBufferUnlockBaseAddress(b, []) }
        guard let ctx = CGContext(data: CVPixelBufferGetBaseAddress(b), width: 1080, height: 1920,
                                  bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(b),
                                  space: CGColorSpaceCreateDeviceRGB(),
                                  bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue) else { return nil }
        ctx.draw(img, in: CGRect(x: 0, y: 0, width: 1080, height: 1920))
        return b
    }
}
