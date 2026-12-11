import SwiftUI
import QuartzCore

/// Historial de ángulos de la pierna para DIBUJAR en vivo (no afecta métricas: esas usan los datos crudos).
///  1. Coloca cada paquete en el tiempo usando el reloj del gateway (`ms`), no la hora de llegada:
///     el BLE entrega los paquetes en ráfagas y eso causaba tirones.
///  2. Limita los ángulos a rangos humanos y frena saltos imposibles (ruido de un sensor).
///  3. Al dibujar, interpola entre muestras unos milisegundos atrás y aplica un filtro One Euro.
/// Se usa solo desde el hilo principal (BLE con queue nil y el dibujo de SwiftUI).
final class HistorialPierna: @unchecked Sendable {
    private struct Muestra { var t: Double; var v: SIMD3<Double> }   // (cadera, rodilla, tobillo)

    private var muestras: [Muestra] = []
    private var desfase: Double?          // reloj local − reloj del gateway
    private var ultimoMs: UInt32?
    private var filtros = [OneEuro(), OneEuro(), OneEuro()]
    private var ultimoDibujo: Double?
    private var pose = SIMD3<Double>(0, 0, 0)

    /// Retraso de dibujo: suficiente para tener siempre dos muestras entre las cuales interpolar.
    private let retraso = 0.07
    /// Velocidad angular máxima creíble (°/s). La rodilla al esprintar ronda 1000 °/s.
    private let velocidadMax = 1600.0

    static let rangoCadera = -30.0...70.0
    static let rangoRodilla = 0.0...140.0
    static let rangoTobillo = -40.0...30.0

    func agregar(ms: UInt32, cadera: Double, rodilla: Double, tobillo: Double) {
        guard cadera.isFinite, rodilla.isFinite, tobillo.isFinite else { return }
        let ahora = CACurrentMediaTime()
        var v = SIMD3(Self.limitar(cadera, Self.rangoCadera),
                      Self.limitar(rodilla, Self.rangoRodilla),
                      Self.limitar(tobillo, Self.rangoTobillo))

        // Reloj del gateway: si se reinició o se reconectó, empezamos de nuevo.
        if let u = ultimoMs {
            if ms == u {                       // mismo instante: solo actualiza el valor
                if !muestras.isEmpty { muestras[muestras.count - 1].v = v }
                return
            }
            if ms < u {
                if u - ms < 2000 { return }    // paquete viejo/desordenado
                reiniciar()
            } else if ms - u > 1500 {          // hueco largo
                reiniciar()
            }
        }
        let tg = Double(ms) / 1000
        let o = ahora - tg
        if let d = desfase {
            // El mínimo del desfase es la latencia real; sube despacio para seguir la deriva del reloj.
            if o < d { desfase = o } else if o - d > 0.5 { desfase = o } else { desfase = d + (o - d) * 0.02 }
        } else {
            desfase = o
        }
        let t = tg + (desfase ?? o)

        // Rechazo de picos: no permitimos que un ángulo salte más de lo físicamente posible.
        if let u = ultimoMs, let ultima = muestras.last {
            let dt = max(Double(ms - u) / 1000, 0.005)
            let paso = velocidadMax * dt + 3
            for i in 0..<3 {
                let d = v[i] - ultima.v[i]
                if abs(d) > paso { v[i] = ultima.v[i] + (d > 0 ? paso : -paso) }
            }
        }

        ultimoMs = ms
        muestras.append(Muestra(t: t, v: v))
        if muestras.count > 90 { muestras.removeFirst(muestras.count - 90) }
    }

    /// Pose suavizada para el cuadro que se va a dibujar ahora.
    func poseActual() -> SIMD3<Double> {
        let ahora = CACurrentMediaTime()
        guard let primera = muestras.first, let ultima = muestras.last else { return pose }

        let tr = ahora - retraso
        let objetivo: SIMD3<Double>
        if tr <= primera.t {
            objetivo = primera.v
        } else if tr >= ultima.t {
            objetivo = ultima.v                // sin datos nuevos: se queda quieta, no inventa movimiento
        } else {
            var i = muestras.count - 1
            while i > 0 && muestras[i - 1].t > tr { i -= 1 }
            let a = muestras[i - 1], b = muestras[i]
            let f = (tr - a.t) / max(b.t - a.t, 1e-4)
            objetivo = a.v + (b.v - a.v) * f
        }

        let dt = min(max(ahora - (ultimoDibujo ?? ahora - 1.0 / 60), 1.0 / 240), 0.1)
        ultimoDibujo = ahora
        for i in 0..<3 { pose[i] = filtros[i].filtrar(objetivo[i], dt: dt) }
        return pose
    }

    private func reiniciar() {
        muestras.removeAll()
        desfase = nil
        ultimoMs = nil
    }

    static func limitar(_ x: Double, _ r: ClosedRange<Double>) -> Double {
        min(max(x, r.lowerBound), r.upperBound)
    }
}

/// Filtro One Euro (Casiez et al., CHI 2012): suaviza mucho cuando el movimiento es lento
/// y casi nada cuando es rápido, así no se siente retraso.
struct OneEuro {
    var minCorte = 1.8      // Hz en reposo
    var beta = 0.015        // cuánto abre el filtro con la velocidad (°/s)
    var corteDerivada = 1.0
    private var x: Double?
    private var dx = 0.0

    private static func alfa(_ corte: Double, _ dt: Double) -> Double {
        let tau = 1 / (2 * .pi * corte)
        return 1 / (1 + tau / dt)
    }

    mutating func filtrar(_ valor: Double, dt: Double) -> Double {
        guard let previo = x else { x = valor; return valor }
        let d = (valor - previo) / dt
        let ad = Self.alfa(corteDerivada, dt)
        dx = ad * d + (1 - ad) * dx
        let corte = minCorte + beta * abs(dx)
        let a = Self.alfa(corte, dt)
        let nuevo = a * valor + (1 - a) * previo
        x = nuevo
        return nuevo
    }
}

/// Pierna en vivo: se redibuja a la frecuencia de la pantalla (60–120 Hz) con la pose interpolada.
struct PiernaEnVivo: View {
    let historial: HistorialPierna
    var pausado = false
    var sensores = false
    var suelo = true

    var body: some View {
        TimelineView(.animation(minimumInterval: nil, paused: pausado)) { _ in
            let p = historial.poseActual()
            PiernaView(cadera: p.x, rodilla: p.y, tobillo: p.z, sensores: sensores, suelo: suelo)
        }
    }
}
