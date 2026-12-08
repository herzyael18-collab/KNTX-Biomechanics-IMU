import Foundation

/// Modo básquet (una pierna: la derecha, que es la de aterrizaje/apoyo del usuario).
///
/// Saltos: en el aire la tibia está en caída libre y su aceleración cae casi a 0 g; al aterrizar sube de golpe.
/// Se mide el tiempo en el aire y la altura sale de h = g·t²/8 (método de tiempo de vuelo).
/// Los aterrizajes casi siempre pasan de 8 g y el BNO085 satura ahí, por eso NO se mide qué tan fuerte
/// fue el golpe sino la cuenta de golpes y la flexión de rodilla al caer (los ángulos no se saturan).
/// Umbrales provisionales: se ajustan con los CSV de las pruebas.
struct Salto: Codable, Sendable {
    var t: TimeInterval        // segundos desde el inicio
    var vuelo: Double          // s en el aire
    var alturaCm: Double
    var rodillaMax: Double     // flexión máxima de rodilla en los 0.4 s tras aterrizar
    var reta: Int
}

struct Reta: Codable, Sendable {
    var numero: Int
    var inicio: TimeInterval
    var fin: TimeInterval
    var saltos: Int
    var alturaMediaCm: Double?
    var impactos: Int          // golpes ≥ 3 g (pasos fuertes, frenadas, aterrizajes)
    var zancadas: Int
    var minutos: Double { max((fin - inicio) / 60, 0.01) }
}

struct ResumenBasquet: Codable, Sendable {
    var saltos: [Salto]
    var retas: [Reta]
    var impactos: Int
    var impactosTope: Int      // llegaron al tope del sensor (≥ 7.8 g)
    var segundosSinDatos: Double

    var saltoMaxCm: Double? { saltos.map(\.alturaCm).max() }
    var alturaMediaCm: Double? {
        saltos.isEmpty ? nil : saltos.map(\.alturaCm).reduce(0, +) / Double(saltos.count)
    }
    /// Cambio de la altura media de salto entre la primera y la última reta (con ≥ 3 saltos cada una).
    var cambioSaltoPct: Double? {
        let validas = retas.filter { $0.saltos >= 3 && $0.alturaMediaCm != nil }
        guard validas.count >= 2, let a = validas.first?.alturaMediaCm, let b = validas.last?.alturaMediaCm, a > 0
        else { return nil }
        return (b - a) / a * 100
    }
}

@MainActor
final class AnalizadorBasquet: ObservableObject {
    @Published private(set) var saltos: [Salto] = []
    @Published private(set) var reta = 1
    @Published private(set) var impactos = 0
    @Published private(set) var ultimoSalto: Salto?

    static let umbralAire = 0.9        // g: por debajo, el pie va en el aire
    static let umbralAterrizaje = 2.0  // g
    static let vueloMin = 0.16         // s (≈ 3 cm); la fase de vuelo al correr dura ~0.1 s
    static let vueloMax = 1.0          // s (≈ 1.2 m)
    static let pausaNuevaReta = 90.0   // s sin actividad = descanso entre retas

    private var inicio = Date()
    private var inicioVuelo: Date?
    private var tolerancia = 0          // ventanas «movidas» permitidas en el aire (la pierna se recoge)
    private var ultimaActividad = Date()
    private var enDescanso = false
    private var ultimoImpacto = Date.distantPast
    private var ultimoPaquete = Date()
    private(set) var segundosSinDatos = 0.0
    private var tope = 0
    private var aterrizaje: (Date, Int)?          // para medir la rodilla después de caer
    private var retas: [Reta] = []
    private var inicioReta: TimeInterval = 0
    private var zancadasInicioReta: UInt32 = 0
    private var ultimasZancadas: UInt32 = 0
    private var impactosReta = 0

    var grabadora: Grabadora?

    func empezar() {
        inicio = Date(); ultimaActividad = Date(); ultimoPaquete = Date()
        saltos = []; reta = 1; impactos = 0; ultimoSalto = nil; tope = 0
        retas = []; inicioReta = 0; impactosReta = 0; segundosSinDatos = 0
        inicioVuelo = nil; aterrizaje = nil; enDescanso = false
        zancadasInicioReta = 0; ultimasZancadas = 0
    }

    private var ahora: TimeInterval { Date().timeIntervalSince(inicio) }

    func procesar(_ n: Telemetria) {
        let d = Date()
        let hueco = d.timeIntervalSince(ultimoPaquete)
        if hueco > 0.5 { segundosSinDatos += hueco; inicioVuelo = nil }   // se cortó el Bluetooth
        ultimoPaquete = d
        if ultimasZancadas == 0 && zancadasInicioReta == 0 { zancadasInicioReta = n.zancadas }

        // Actividad / descansos (nueva reta automática tras ≥ 90 s quieto)
        let activo = n.zancadas != ultimasZancadas || n.picoTibiaG >= 1.6
        ultimasZancadas = n.zancadas
        if activo {
            if enDescanso { nuevaReta() }
            ultimaActividad = d
        } else if !enDescanso && d.timeIntervalSince(ultimaActividad) >= Self.pausaNuevaReta {
            enDescanso = true
            cerrarReta(fin: ultimaActividad.timeIntervalSince(inicio))
        }

        // Impactos (refractario 0.26 s, como el dashboard)
        if n.picoTibiaG >= 3.0, d.timeIntervalSince(ultimoImpacto) > 0.26 {
            ultimoImpacto = d
            impactos += 1
            impactosReta += 1
            if n.picoTibiaG >= 7.8 { tope += 1 }
        }

        // Rodilla tras aterrizar
        if let at = aterrizaje, at.1 < saltos.count {
            let (t0, i) = at
            if d.timeIntervalSince(t0) <= 0.4 {
                saltos[i].rodillaMax = max(saltos[i].rodillaMax, n.rodilla)
            } else {
                ultimoSalto = saltos[i]
                aterrizaje = nil
            }
        }

        // Saltos por tiempo de vuelo.
        // Sin contramovimiento (sin agacharse) el salto es más corto y la pierna se mueve más en el aire,
        // así que se toleran hasta 2 ventanas entre 0.9 y 2 g dentro del vuelo.
        if n.picoTibiaG < Self.umbralAire {
            if inicioVuelo == nil { inicioVuelo = d.addingTimeInterval(-0.015); tolerancia = 0 }
        } else if inicioVuelo != nil, n.picoTibiaG < Self.umbralAterrizaje, tolerancia < 2 {
            tolerancia += 1
        } else {
            if let iv = inicioVuelo, n.picoTibiaG >= Self.umbralAterrizaje {
                let vuelo = d.addingTimeInterval(-0.015).timeIntervalSince(iv)
                if (Self.vueloMin...Self.vueloMax).contains(vuelo) {
                    let h = 9.81 * vuelo * vuelo / 8 * 100
                    saltos.append(Salto(t: ahora, vuelo: vuelo, alturaCm: h, rodillaMax: n.rodilla, reta: reta))
                    aterrizaje = (d, saltos.count - 1)
                    grabadora?.marcar(String(format: "salto_%.0fcm", h))
                }
            }
            inicioVuelo = nil
        }
    }

    /// Botón «Nueva reta» (o automático tras un descanso).
    func nuevaReta() {
        if !enDescanso { cerrarReta(fin: ahora) }
        enDescanso = false
        reta += 1
        inicioReta = ahora
        zancadasInicioReta = ultimasZancadas
        impactosReta = 0
        grabadora?.marcar("reta_\(reta)")
    }

    private func cerrarReta(fin: TimeInterval) {
        let s = saltos.filter { $0.reta == reta }
        retas.append(Reta(numero: reta, inicio: inicioReta, fin: max(fin, inicioReta + 1),
                          saltos: s.count,
                          alturaMediaCm: s.isEmpty ? nil : s.map(\.alturaCm).reduce(0, +) / Double(s.count),
                          impactos: impactosReta,
                          zancadas: Int(ultimasZancadas &- zancadasInicioReta)))
    }

    func terminar() -> ResumenBasquet {
        if !enDescanso { cerrarReta(fin: ahora) }
        enDescanso = true
        return ResumenBasquet(saltos: saltos, retas: retas.filter { $0.minutos > 0.2 || $0.saltos > 0 },
                              impactos: impactos, impactosTope: tope, segundosSinDatos: segundosSinDatos)
    }
}
