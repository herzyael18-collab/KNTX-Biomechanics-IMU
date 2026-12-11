import SwiftUI

/// Pierna derecha realista con tenis (componente «Pierna» del lienzo, vista sagital mirando a la derecha).
/// Convención idéntica a la del Gateway S3:
///   cadera  + = muslo hacia adelante
///   rodilla + = flexión (la pierna se dobla hacia atrás)
///   tobillo + = dorsiflexión (punta del pie hacia arriba)
/// El pie se dibuja a partir de la tibia + el ángulo de tobillo, así que no depende del ángulo absoluto del pie.
struct PiernaView: View {
    var cadera: Double
    var rodilla: Double
    var tobillo: Double
    var sensores = false
    var suelo = true
    var acento: Color = KX.petroleo
    /// false = la cadera queda fija (para dibujar el trazo del tobillo respecto a la cadera).
    var apoyar = true
    /// Modo «línea» (lienzo): solo contorno de este color, sin piel.
    var contorno: Color? = nil
    var grosor: CGFloat = 1.6

    nonisolated(unsafe) private static let caja = CGRect(x: 0, y: 10, width: 340, height: 440)
    nonisolated(unsafe) private static let pivoteCadera = CGPoint(x: 150, y: 95)
    nonisolated(unsafe) private static let pivoteRodilla = CGPoint(x: 150, y: 245)
    nonisolated(unsafe) private static let pivoteTobillo = CGPoint(x: 150, y: 390)
    nonisolated(unsafe) private static let nivelSuelo: CGFloat = 409

    // Trazos tomados tal cual del diseño
    nonisolated(unsafe) private static let short = SVGPath.path("M112 54 Q150 42 188 54 L188 104 Q150 112 112 104 Z")
    nonisolated(unsafe) private static let muslo = SVGPath.path("M130 96 C124 140 128 200 138 246 L166 248 C176 210 182 150 176 96 Z")
    nonisolated(unsafe) private static let brilloMuslo = SVGPath.path("M164 160 C172 186 170 214 162 236 C166 212 167 188 160 164 Z")
    nonisolated(unsafe) private static let pierneraShort = SVGPath.path("M120 80 L182 80 L186 152 Q154 162 120 152 Z")
    nonisolated(unsafe) private static let tibia = SVGPath.path("M138 240 C122 268 124 320 142 380 L160 384 C160 340 166 290 166 246 Z")
    nonisolated(unsafe) private static let pantorrilla = SVGPath.path("M129 300 C127 322 133 346 141 366")
    nonisolated(unsafe) private static let calcetin = SVGPath.path("M140 368 L162 368 L163 392 L139 392 Z")
    nonisolated(unsafe) private static let suela = SVGPath.path("M128 416 L230 418 C234 421 231 428 223 428 L134 428 C126 428 123 420 128 416 Z")
    nonisolated(unsafe) private static let mediasuela = SVGPath.path("M126 402 L229 406 C234 410 233 417 228 418 L128 417 C124 413 123 407 126 402 Z")
    nonisolated(unsafe) private static let empeine = SVGPath.path("M130 382 C132 374 160 372 166 380 C186 384 212 392 228 404 L229 406 L126 402 C126 395 127 388 130 382 Z")
    nonisolated(unsafe) private static let talonera = SVGPath.path("M127 380 L139 376 L141 398 L126 399 Z")
    nonisolated(unsafe) private static let cuello = SVGPath.path("M133 380 C141 376 156 375 164 380")
    nonisolated(unsafe) private static let lineaLateral = SVGPath.path("M150 400 C170 392 196 395 216 404")
    nonisolated(unsafe) private static let agujetas = SVGPath.path("M174 384 L179 391 M183 387 L188 394 M192 391 L197 398")
    nonisolated(unsafe) private static let tenisContorno = SVGPath.path("M130 382 C132 374 160 372 166 380 C186 384 212 392 228 404 L232 418 C232 424 228 428 222 428 L134 428 C124 428 124 412 126 404 C126 396 127 388 130 382 Z")

    nonisolated(unsafe) private static let gradientePiel = Gradient(stops: [
        .init(color: Color(hex: 0x8A6650), location: 0),
        .init(color: Color(hex: 0xC79E82), location: 0.42),
        .init(color: Color(hex: 0xB58C71), location: 0.7),
        .init(color: Color(hex: 0x8E6A54), location: 1),
    ])
    nonisolated(unsafe) private static let gradienteTenis = Gradient(colors: [Color(hex: 0xFFFFFF), Color(hex: 0xDEDAD2)])

    var body: some View {
        // Rangos humanos: un dato con ruido ya no puede voltear el tenis ni doblar la pierna al revés.
        let cadera = HistorialPierna.limitar(self.cadera, HistorialPierna.rangoCadera)
        let rodilla = HistorialPierna.limitar(self.rodilla, HistorialPierna.rangoRodilla)
        let tobillo = HistorialPierna.limitar(self.tobillo, HistorialPierna.rangoTobillo)
        return Canvas { ctx, size in
            let caja = Self.caja
            let s = min(size.width / caja.width, size.height / caja.height)
            ctx.translateBy(x: (size.width - caja.width * s) / 2 - caja.minX * s,
                            y: (size.height - caja.height * s) / 2 - caja.minY * s)
            ctx.scaleBy(x: s, y: s)

            if suelo {
                var linea = Path()
                linea.move(to: CGPoint(x: 0, y: Self.nivelSuelo))
                linea.addLine(to: CGPoint(x: 340, y: Self.nivelSuelo))
                ctx.stroke(linea, with: .color(KX.tinta), lineWidth: 1)
            }

            // Apoyo suave: la cadera baja como máximo `caidaMax` para que el tenis toque el piso
            // en el apoyo; en el vuelo el pie se despega en lugar de arrastrar la pierna al suelo.
            if apoyar {
                ctx.translateBy(x: 0, y: Self.desplazamientoApoyo(cadera, rodilla, tobillo))
            }

            if let col = contorno {
                let st = StrokeStyle(lineWidth: grosor / s, lineJoin: .round)
                ctx.stroke(Self.short, with: .color(col), style: st)
                var m = ctx
                Self.rotar(&m, -cadera, Self.pivoteCadera)
                m.stroke(Self.muslo, with: .color(col), style: st)
                var t = m
                Self.rotar(&t, rodilla, Self.pivoteRodilla)
                t.stroke(Self.tibia, with: .color(col), style: st)
                var p = t
                Self.rotar(&p, -tobillo, Self.pivoteTobillo)
                p.stroke(Self.tenisContorno, with: .color(col), style: st)
                return
            }

            ctx.fill(Self.short, with: .color(Color(hex: 0x1A1A1A)))

            var m = ctx
            Self.rotar(&m, -cadera, Self.pivoteCadera)
            Self.piel(&m, Self.muslo)
            m.fill(Self.brilloMuslo, with: .color(.white.opacity(0.16)))
            m.fill(Self.pierneraShort, with: .color(Color(hex: 0x1A1A1A)))
            if sensores {
                m.fill(Path(CGRect(x: 130, y: 184, width: 44, height: 9)), with: .color(Color(hex: 0x2A2A2A)))
                m.fill(Path(roundedRect: CGRect(x: 144, y: 176, width: 24, height: 25), cornerRadius: 5), with: .color(KX.tinta))
            }

            var t = m
            Self.rotar(&t, rodilla, Self.pivoteRodilla)
            Self.piel(&t, Self.tibia)
            t.fill(Path(ellipseIn: CGRect(x: 155, y: 237, width: 16, height: 24)),
                   with: .color(Color(hex: 0xD4AE92).opacity(0.55)))
            t.stroke(Self.pantorrilla, with: .color(Color(hex: 0x6E4F3E).opacity(0.35)), lineWidth: 1.2)
            if sensores {
                t.fill(Path(CGRect(x: 138, y: 342, width: 28, height: 8)), with: .color(Color(hex: 0x2A2A2A)))
                t.fill(Path(roundedRect: CGRect(x: 148, y: 334, width: 20, height: 24), cornerRadius: 5), with: .color(KX.tinta))
            }
            t.fill(Self.calcetin, with: .color(Color(hex: 0xFAFAF8)))
            t.stroke(Self.calcetin, with: .color(Color(hex: 0xCFCABF)), lineWidth: 1)

            var p = t
            Self.rotar(&p, -tobillo, Self.pivoteTobillo)
            p.fill(Self.suela, with: .color(KX.tinta))
            p.fill(Self.mediasuela, with: .color(Color(hex: 0xFBFAF7)))
            p.stroke(Self.mediasuela, with: .color(KX.tinta), lineWidth: 0.8)
            let r = Self.empeine.boundingRect
            p.fill(Self.empeine, with: .linearGradient(Self.gradienteTenis,
                                                       startPoint: CGPoint(x: r.midX, y: r.minY),
                                                       endPoint: CGPoint(x: r.midX, y: r.maxY)))
            p.stroke(Self.empeine, with: .color(KX.tinta), lineWidth: 1)
            p.fill(Self.talonera, with: .color(acento))
            p.stroke(Self.cuello, with: .color(KX.tinta), lineWidth: 2.2)
            p.stroke(Self.lineaLateral, with: .color(KX.tinta.opacity(0.55)), lineWidth: 1)
            p.stroke(Self.agujetas, with: .color(KX.tinta), lineWidth: 1.4)
            if sensores {
                p.fill(Path(roundedRect: CGRect(x: 164, y: 374, width: 16, height: 11), cornerRadius: 3), with: .color(KX.tinta))
            }

            m.fill(Path(ellipseIn: CGRect(x: 147.5, y: 240.5, width: 9, height: 9)), with: .color(acento))
        }
        .accessibilityLabel("Pierna derecha en movimiento")
    }

    private static func rotar(_ c: inout GraphicsContext, _ grados: Double, _ pivote: CGPoint) {
        c.translateBy(x: pivote.x, y: pivote.y)
        c.rotate(by: .degrees(grados))
        c.translateBy(x: -pivote.x, y: -pivote.y)
    }

    private static func piel(_ c: inout GraphicsContext, _ path: Path) {
        let r = path.boundingRect
        c.fill(path, with: .linearGradient(gradientePiel,
                                           startPoint: CGPoint(x: r.minX, y: r.midY),
                                           endPoint: CGPoint(x: r.maxX, y: r.midY)))
    }

    /// Transformación del dibujo (viewBox 0 10 340 440) a un tamaño de vista.
    nonisolated static func ajuste(_ size: CGSize) -> CGAffineTransform {
        let s = min(size.width / caja.width, size.height / caja.height)
        return CGAffineTransform(translationX: (size.width - caja.width * s) / 2 - caja.minX * s,
                                 y: (size.height - caja.height * s) / 2 - caja.minY * s)
            .scaledBy(x: s, y: s)
    }

    /// Posición del tobillo (pivote 150,390) con la cadera fija: así se dibuja el trazo.
    nonisolated static func tobillo(cadera h: Double, rodilla k: Double) -> CGPoint {
        func r(_ x: Double, _ y: Double, _ cx: Double, _ cy: Double, _ d: Double) -> (Double, Double) {
            let c = cos(d * .pi / 180), s = sin(d * .pi / 180)
            return (cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c)
        }
        var q = r(150, 390, 150, 245, k)
        q = r(q.0, q.1, 150, 95, -h)
        return CGPoint(x: q.0, y: q.1)
    }

    nonisolated(unsafe) private static let bajoNeutro = puntoMasBajo(0, 0, 0)
    nonisolated private static let caidaMax: Double = 34

    /// Cuánto bajar la pierna: sigue al pie cerca del piso y se satura suavemente (tanh) cuando el pie sube.
    nonisolated private static func desplazamientoApoyo(_ h: Double, _ k: Double, _ a: Double) -> CGFloat {
        let falta = Double(bajoNeutro - puntoMasBajo(h, k, a))   // > 0: el pie está por encima del piso
        let caida = falta > 0 ? caidaMax * tanh(falta / caidaMax) : falta
        return nivelSuelo - bajoNeutro + CGFloat(caida)
    }

    /// Cinemática directa para saber qué tan abajo queda el tenis.
    nonisolated private static func puntoMasBajo(_ h: Double, _ k: Double, _ a: Double) -> CGFloat {
        func r(_ x: Double, _ y: Double, _ cx: Double, _ cy: Double, _ d: Double) -> (Double, Double) {
            let c = cos(d * .pi / 180), s = sin(d * .pi / 180)
            return (cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c)
        }
        func y(_ x0: Double, _ y0: Double) -> Double {
            var q = r(x0, y0, 150, 390, -a)
            q = r(q.0, q.1, 150, 245, k)
            q = r(q.0, q.1, 150, 95, -h)
            return q.1
        }
        return CGFloat(max(y(128, 428), y(228, 426)))
    }
}
