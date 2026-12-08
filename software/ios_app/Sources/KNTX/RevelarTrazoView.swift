import SwiftUI

/// Datos para el revelado: zancadas reales de la sesión convertidas en trazos del tobillo.
struct DatosTrazo {
    let angulos: [[SIMD3<Double>]]   // hasta 22 zancadas (cadera, rodilla, tobillo)
    let zancadas: [[CGPoint]]        // trazo del tobillo de cada una
    let desdeTardias: Int            // a partir de aquí se pintan en petróleo (último tercio)
    let medio: [SIMD3<Double>]
    let trazo: [CGPoint]             // trazo medio = «tu trazo de hoy»

    static func preparar(_ ciclos: [Ciclo]) -> DatosTrazo? {
        let corriendo = ciclos.filter(\.corriendo)
        let base = corriendo.count >= 10 ? corriendo : ciclos
        guard base.count >= 3 else { return nil }
        let n = min(22, base.count)
        let elegidos = (0..<n).map { base[Int(Double($0) / Double(max(n - 1, 1)) * Double(base.count - 1))] }
        let angulos = elegidos.map(\.puntos)
        func trazo(_ a: [SIMD3<Double>]) -> [CGPoint] { a.map { PiernaView.tobillo(cadera: $0.x, rodilla: $0.y) } }
        var suma = [SIMD3<Double>](repeating: .zero, count: 40)
        for c in base { for i in 0..<40 { suma[i] += c.puntos[i] } }
        let medio = suma.map { $0 / Double(base.count) }
        return DatosTrazo(angulos: angulos,
                          zancadas: angulos.map(trazo),
                          desdeTardias: Int(Double(n) * 2 / 3),
                          medio: medio,
                          trazo: trazo(medio))
    }
}

/// Revelado al terminar (lienzo · B-Revelado):
/// «Así corriste hoy» → tu pie dibuja cada zancada → «Este es tu trazo de hoy» → el resumen cae en cascada.
struct RevelarTrazoView: View {
    let r: ResumenSesion
    let datos: DatosTrazo?
    let listo: () -> Void

    @State private var inicio = Date()
    @State private var compartiendo = false

    private let tA = 1.6
    private func duracion(_ i: Int) -> Double { i < 2 ? 0.8 : (i < 5 ? 0.4 : 0.2) }
    private var tB: Double {
        guard let d = datos else { return 0 }
        return tA + (0..<d.zancadas.count).map(duracion).reduce(0, +)
    }

    var body: some View {
        TimelineView(.animation) { tl in
            let t = tl.date.timeIntervalSince(inicio)
            GeometryReader { geo in
                contenido(t: t, alto: geo.size.height)
            }
        }
        .background(KX.papel.ignoresSafeArea())
        .task(id: inicio) {
            guard !(r.records ?? []).isEmpty else { return }
            let espera = (datos == nil ? 0 : tB + 1.8) + 0.18 * 4 + 0.35
            try? await Task.sleep(nanoseconds: UInt64(espera * 1_000_000_000))
            Haptico.exito()
        }
        .fullScreenCover(isPresented: $compartiendo) {
            CompartirView(s: r) { compartiendo = false }
        }
    }

    // MARK: Fases

    private func ez(_ x: Double) -> Double { let c = min(max(x, 0), 1); return (1 - cos(c * .pi)) / 2 }

    @ViewBuilder
    private func contenido(t: Double, alto: CGFloat) -> some View {
        let fin = datos == nil || t >= tB
        let desde = t - tB
        let m = datos == nil ? 1 : ez((desde - 1.0) / 1.0)          // el trazo sube y se acomoda
        let piernaOp = datos == nil ? 0 : (t < 0.5 ? ez(t / 0.5) : (fin ? 1 - ez(desde / 0.6) : 1))
        let leyenda = !fin ? (t < tA ? "ASÍ CORRISTE HOY" : "TU PIE DIBUJA CADA ZANCADA") : "ESTE ES TU TRAZO DE HOY"
        let altoLienzo = (alto * 0.62) * (1 - m) + 230 * m
        let t0 = datos == nil ? 0 : tB + 1.8                         // arranca la cascada

        VStack(spacing: 0) {
            Text(leyenda)
                .font(KX.mono(12)).tracking(0.8)
                .frame(maxWidth: .infinity)
                .frame(height: 48)
                .opacity(datos == nil ? 0 : 1 - ez((desde - 1.6) / 0.4))

            ZStack {
                if let d = datos {
                    let a = angulosPierna(d, t: t)
                    PiernaView(cadera: a.x, rodilla: a.y, tobillo: a.z, suelo: false, apoyar: false)
                        .opacity(piernaOp)
                    lienzo(d, t: t, m: m, fin: fin)
                }
            }
            .frame(height: datos == nil ? 0 : altoLienzo)
            .contentShape(Rectangle())
            .onTapGesture { if !fin { inicio = Date().addingTimeInterval(-tB) } }

            resumen(t: t, t0: t0)
                .opacity(datos == nil || t >= t0 - 0.2 ? 1 : 0)

            Spacer(minLength: 0)

            VStack(spacing: 10) {
                HStack(spacing: 10) {
                    if r.trazo != nil {
                        BotonKX(titulo: "Compartir mi trazo", estilo: .tinta) { compartiendo = true }
                    }
                    BotonKX(titulo: "Listo", estilo: .petroleo, accion: listo)
                }
                if datos != nil {
                    Button("VOLVER A VER LA ANIMACIÓN") { inicio = Date() }
                        .font(KX.mono(12)).tracking(0.6)
                        .foregroundStyle(KX.tinta)
                }
            }
            .padding(.horizontal, 20)
            .padding(.bottom, 20)
            .opacity(aparece(t, t0, 6))
        }
    }

    private func aparece(_ t: Double, _ t0: Double, _ i: Int) -> Double {
        datos == nil ? 1 : ez((t - t0 - Double(i) * 0.18) / 0.45)
    }

    private func angulosPierna(_ d: DatosTrazo, t: Double) -> SIMD3<Double> {
        if t < tA { return interpolar(d.medio, fmod(t, 1.0)) }
        var acum = tA
        for i in d.angulos.indices {
            let dur = duracion(i)
            if t < acum + dur { return interpolar(d.angulos[i], (t - acum) / dur) }
            acum += dur
        }
        return interpolar(d.medio, fmod(t, 1.2) / 1.2)
    }

    private func interpolar(_ a: [SIMD3<Double>], _ f: Double) -> SIMD3<Double> {
        let x = min(max(f, 0), 0.9999) * Double(a.count - 1)
        let i = Int(x)
        let g = x - Double(i)
        return a[i] * (1 - g) + a[min(i + 1, a.count - 1)] * g
    }

    // MARK: Lienzo del trazo

    private func lienzo(_ d: DatosTrazo, t: Double, m: Double, fin: Bool) -> some View {
        Canvas { ctx, size in
            let pierna = PiernaView.ajuste(size)
            let todos = d.zancadas.flatMap { $0 } + d.trazo
            let caja = todos.reduce(CGRect.null) { $0.union(CGRect(origin: $1, size: .zero)) }
            let s = min(size.width * 0.78 / max(caja.width, 1), size.height * 0.78 / max(caja.height, 1), 3.2)
            let ajustado = CGAffineTransform(translationX: size.width / 2 - caja.midX * s,
                                             y: size.height / 2 - caja.midY * s).scaledBy(x: s, y: s)
            let tf = CGAffineTransform(a: pierna.a * (1 - m) + ajustado.a * m, b: 0, c: 0,
                                       d: pierna.d * (1 - m) + ajustado.d * m,
                                       tx: pierna.tx * (1 - m) + ajustado.tx * m,
                                       ty: pierna.ty * (1 - m) + ajustado.ty * m)

            func linea(_ pts: [CGPoint]) -> Path {
                var p = Path()
                for (i, q) in pts.enumerated() {
                    let v = q.applying(tf)
                    if i == 0 { p.move(to: v) } else { p.addLine(to: v) }
                }
                return p
            }

            // Zancadas ya dibujadas
            var acum = tA
            var actual: (Int, Double)?
            for i in d.zancadas.indices {
                let dur = duracion(i)
                if t >= acum + dur {
                    let tardia = i >= d.desdeTardias
                    ctx.stroke(linea(d.zancadas[i]),
                               with: .color((tardia ? KX.petroleo : KX.tinta).opacity(tardia ? 0.65 : 0.4)),
                               lineWidth: 1.2)
                } else if t >= acum && actual == nil {
                    actual = (i, (t - acum) / dur)
                }
                acum += dur
            }

            // Zancada en curso + punto del tobillo
            if let act = actual {
                let (i, f) = act
                let pts = d.zancadas[i]
                let hasta = max(1, Int(f * Double(pts.count - 1)))
                ctx.stroke(linea(Array(pts[0...hasta])), with: .color(KX.petroleo),
                           style: StrokeStyle(lineWidth: 3.5, lineCap: .round, lineJoin: .round))
                let a = interpolar(d.angulos[i], f)
                let punto = PiernaView.tobillo(cadera: a.x, rodilla: a.y).applying(tf)
                ctx.fill(Path(ellipseIn: CGRect(x: punto.x - 14, y: punto.y - 14, width: 28, height: 28)),
                         with: .color(KX.petroleo.opacity(0.15 + 0.1 * sin(t * 12))))
                let c = Path(ellipseIn: CGRect(x: punto.x - 6, y: punto.y - 6, width: 12, height: 12))
                ctx.fill(c, with: .color(KX.petroleo))
                ctx.stroke(c, with: .color(KX.papel), lineWidth: 2)
            }

            // Tu trazo de hoy
            if fin {
                ctx.stroke(linea(d.trazo + [d.trazo[0]]), with: .color(KX.petroleo),
                           style: StrokeStyle(lineWidth: 3.5, lineCap: .round, lineJoin: .round))
            }
        }
        .accessibilityLabel("Tu pie dibuja tu trazo zancada por zancada")
    }

    // MARK: Resumen en cascada

    private func resumen(t: Double, t0: Double) -> some View {
        let c = datos == nil ? 1 : ez((t - t0 - 0.2) / 1.2)
        let suaves = r.suavesDe20 ?? 0
        let suavesAnim = Int((Double(suaves) * c).rounded())
        return VStack(alignment: .leading, spacing: 16) {
            VStack(alignment: .leading, spacing: 2) {
                Text("TRAZO · \(r.fecha.formatted(.dateTime.weekday(.wide).day().month(.twoDigits).locale(.kntx)).uppercased())")
                    .font(KX.mono(11)).tracking(0.6).foregroundStyle(KX.gris)
                Text(r.distanciaM > 50
                     ? "Rodaje de \(String(format: "%.2f", r.distanciaM / 1000 * c)) km"
                     : "Sesión de \(formatoTiempo(r.duracion))")
                    .font(KX.titulo(40))
            }
            .opacity(aparece(t, t0, 0)).offset(y: (1 - aparece(t, t0, 0)) * 24)

            HStack(spacing: 0) {
                cifra("TIEMPO", formatoTiempo(r.duracion))
                cifra("RITMO", formatoRitmo(r.ritmoSegPorKm))
                cifra("PASOS", "\(Int(Double(r.zancadas * 2) * c))")
                cifra("TÉCNICA", r.tecnica.map { "\(Int(Double($0.total) * c))" } ?? "—")
            }
            .opacity(aparece(t, t0, 1)).offset(y: (1 - aparece(t, t0, 1)) * 24)

            if r.suavesDe20 != nil {
                VStack(alignment: .leading, spacing: 6) {
                    Text("DE CADA 20 PASOS, \(suavesAnim) FUERON SUAVES").font(KX.mono(11)).tracking(0.6)
                    HStack(spacing: 3) {
                        ForEach(0..<20, id: \.self) { i in
                            Rectangle().fill(i < suavesAnim ? KX.tinta : KX.grisClaro)
                        }
                    }
                    .frame(height: 18)
                }
                .opacity(aparece(t, t0, 2)).offset(y: (1 - aparece(t, t0, 2)) * 24)
            }

            VStack(alignment: .leading, spacing: 4) {
                Text("PARA LA PRÓXIMA").font(KX.mono(11)).tracking(0.6).foregroundStyle(KX.trazoFoto)
                Text(r.tecnica?.consejo ?? "Corre al menos 5 minutos seguidos para calificar tu técnica.")
                    .font(KX.titulo(22)).foregroundStyle(KX.papel)
                    .fixedSize(horizontal: false, vertical: true)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(14)
            .background(KX.tinta)
            .opacity(aparece(t, t0, 3)).offset(y: (1 - aparece(t, t0, 3)) * 24)

            if let recs = r.records, let p = recs.first {
                HStack(spacing: 10) {
                    Image(systemName: "star.fill").font(.system(size: 15))
                    VStack(alignment: .leading, spacing: 1) {
                        Text(recs.count == 1 ? "NUEVO RÉCORD" : "\(recs.count) NUEVOS RÉCORDS")
                            .font(KX.mono(10, medio: true)).tracking(0.8)
                        Text("\(p.titulo) · \(p.valor) \(p.unidad)").font(KX.titulo(22, bold: true))
                    }
                    Spacer()
                }
                .foregroundStyle(KX.papel)
                .padding(.horizontal, 14).padding(.vertical, 10)
                .background(KX.petroleo)
                .scaleEffect(0.92 + 0.08 * aparece(t, t0, 4), anchor: .leading)
                .opacity(aparece(t, t0, 4))
            }

            if let ds = r.dolores, let d = ds.max(by: { $0.intensidad < $1.intensidad }) {
                HStack(spacing: 10) {
                    TrianguloAviso()
                    Text("Dolor vigilado · \(d.zona) \(d.intensidad)/10. Mañana te preguntaremos cómo amaneciste.")
                        .font(KX.texto(13, .medium))
                }
                .opacity(aparece(t, t0, 4))
            }
        }
        .padding(.horizontal, 20)
    }

    private func cifra(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(t).font(KX.mono(10)).tracking(0.5)
            Text(v).font(KX.titulo(28)).monospacedDigit().lineLimit(1).minimumScaleFactor(0.6)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
