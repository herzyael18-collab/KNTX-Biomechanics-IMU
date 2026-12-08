import Foundation

/// Calificación de técnica de carrera (0–100), versión beta.
/// Solo usa zancadas CORRIENDO (> 130 pasos/min). Cada parte se apoya en evidencia publicada;
/// los cortes se ajustarán con la validación de KNTX (Kinovea, Bland-Altman).
///
/// • Impacto (35 %) — % de pisadas suaves. El impacto pico en la tibia es el único parámetro de
///   acelerometría ligado a lesión: 7.7 g en corredores con fractura por estrés de tibia vs 5.8 g sin ella
///   (Milner et al., 2006). Corredores sanos promedian ~6 g y se considera alto > 8 g (Crowell & Davis, 2011).
/// • Rodilla al aterrizar (25 %) — flexión al contacto inicial; ~18° con la cadencia preferida
///   (Heiderscheit et al., 2011) y ~20° como valor adecuado en análisis clínico 2D. Menos flexión = sobrezancada.
/// • Cadencia (25 %) — subir 5–10 % los pasos por minuto reduce la carga en rodilla y cadera
///   (Heiderscheit et al., 2011). Meta personal = cadencia habitual + 5 %.
/// • Constancia (15 %) — que la pisada no se endurezca al final; la fatiga puede aumentar el impacto
///   (Mizrahi et al., 2000), aunque no en todos los corredores.
struct Tecnica: Codable, Sendable, Equatable {
    var total: Int
    var impacto: Int
    var rodilla: Int
    var cadencia: Int
    var constancia: Int?     // nil si no se pudo evaluar (sesión corta o cambio de ritmo)
    var parteDebil: String
    var consejo: String

    static let minimoZancadas = 30

    static func evaluar(_ pisadas: [Pisada], metaCadencia: Int) -> Tecnica? {
        let p = pisadas.filter(\.corriendo)
        guard p.count >= minimoZancadas else { return nil }

        // Impacto: % de pisadas suaves
        let impacto = 100 * Double(p.filter { !$0.fuerte }.count) / Double(p.count)

        // Rodilla al aterrizar
        func puntosRodilla(_ k: Double) -> Double {
            if k < 12 { return max(0, 100 * (k - 2) / 10) }      // casi recta → sobrezancada
            if k > 30 { return max(0, 100 * (45 - k) / 15) }     // demasiado doblada
            return 100
        }
        let rodilla = p.map { puntosRodilla($0.rodillaContacto) }.reduce(0, +) / Double(p.count)

        // Cadencia (mediana de las zancadas corriendo)
        let dts = p.compactMap(\.dt).sorted()
        let spm = dts.isEmpty ? 0 : 120 / dts[dts.count / 2]
        let meta = Double(metaCadencia)
        let cadencia = min(100, max(0, 100 * (spm - (meta - 25)) / 22))

        // Constancia: solo se evalúa si corriste ≥ 300 zancadas (~5 min) a un ritmo de pasos parecido
        // al inicio y al final. Si cambiaste de ritmo (p. ej. caminaste y luego corriste), un impacto
        // mayor se explica por la velocidad, no por cansancio, y esta parte no cuenta.
        let tercio = p.count / 3
        func suaves(_ s: ArraySlice<Pisada>) -> Double {
            s.isEmpty ? 100 : 100 * Double(s.filter { !$0.fuerte }.count) / Double(s.count)
        }
        func medianaDt(_ s: ArraySlice<Pisada>) -> Double? {
            let d = s.compactMap(\.dt).sorted()
            return d.isEmpty ? nil : d[d.count / 2]
        }
        var constancia: Double?
        if p.count >= 300, let a = medianaDt(p.prefix(tercio)), let b = medianaDt(p.suffix(tercio)),
           abs(a - b) / a <= 0.05 {
            let caida = max(0, suaves(p.prefix(tercio)) - suaves(p.suffix(tercio)))
            constancia = max(0, 100 - 2.5 * caida)
        }

        let total = constancia.map { 0.35 * impacto + 0.25 * rodilla + 0.25 * cadencia + 0.15 * $0 }
            ?? (0.35 * impacto + 0.25 * rodilla + 0.25 * cadencia) / 0.85

        var partes: [(String, Double, String)] = [
            ("Impacto", impacto, "Pisa más suave: pasos ligeros, sin ruido al caer."),
            ("Rodilla al aterrizar", rodilla, "Aterriza con la rodilla un poco doblada y el pie debajo de ti, no por delante."),
            ("Cadencia", cadencia, "Corre a \(metaCadencia) pasos por minuto. Te pondremos el metrónomo."),
        ]
        if let c = constancia {
            partes.append(("Constancia", c, "Al final tu pisada se endureció sin cambiar de ritmo: baja un poco el ritmo en el último tramo."))
        }
        let debil = partes.min { $0.1 < $1.1 }!
        let todoBien = debil.1 >= 85

        return Tecnica(total: Int(total.rounded()),
                       impacto: Int(impacto.rounded()),
                       rodilla: Int(rodilla.rounded()),
                       cadencia: Int(cadencia.rounded()),
                       constancia: constancia.map { Int($0.rounded()) },
                       parteDebil: todoBien ? "" : debil.0,
                       consejo: todoBien ? "Repite esta carrera: pisada suave y cadencia en su punto." : debil.2)
    }
}
