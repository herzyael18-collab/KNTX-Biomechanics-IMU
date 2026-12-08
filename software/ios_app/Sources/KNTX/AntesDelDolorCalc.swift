import Foundation

extension AntesDelDolor {
    /// Compara los 3 minutos antes de marcar dolor contra lo habitual
    /// (tus sesiones anteriores si las hay; si no, el inicio de esta misma sesión).
    @MainActor
    static func calcular(dolor: MarcaDolor, pisadas: [Pisada], ciclos: [Ciclo],
                         inicioSesion: Date, previas: [ResumenSesion]) -> AntesDelDolor? {
        guard let fd = dolor.fecha else { return nil }
        let desde = fd.addingTimeInterval(-180)
        let pAntes = pisadas.filter { $0.corriendo && $0.fecha >= desde && $0.fecha <= fd }
        let pHab = pisadas.filter { $0.corriendo && $0.fecha < desde }
        let cAntes = ciclos.filter { $0.fecha >= desde && $0.fecha <= fd }
        let cHab = ciclos.filter { $0.fecha < desde }
        guard cAntes.count >= 5 else { return nil }

        func trazo(_ cs: [Ciclo]) -> [Coordenada] {
            var suma = [SIMD3<Double>](repeating: .zero, count: 40)
            for c in cs { for i in 0..<40 { suma[i] += c.puntos[i] } }
            return suma.map {
                let m = $0 / Double(cs.count)
                let p = PiernaView.tobillo(cadera: m.x, rodilla: m.y)
                return Coordenada(lat: Double(p.x), lon: Double(p.y))
            }
        }
        func suaves(_ p: [Pisada]) -> Int? {
            p.count >= 10 ? Int((Double(p.filter { !$0.fuerte }.count) / Double(p.count) * 20).rounded()) : nil
        }
        func cadencia(_ p: [Pisada]) -> Int? {
            let d = p.compactMap(\.dt).sorted()
            return d.count >= 10 ? Int((120 / d[d.count / 2]).rounded()) : nil
        }
        func rodilla(_ p: [Pisada]) -> Double? {
            p.count >= 10 ? p.map(\.rodillaContacto).reduce(0, +) / Double(p.count) : nil
        }

        let habitualPrevio = previas.compactMap(\.trazo).first
        let trazoHab = habitualPrevio ?? (cHab.count >= 5 ? trazo(cHab) : nil)
        guard let th = trazoHab else { return nil }
        let m0 = Int(desde.timeIntervalSince(inicioSesion) / 60), m1 = Int(fd.timeIntervalSince(inicioSesion) / 60)
        return AntesDelDolor(trazoHabitual: th, trazoAntes: trazo(cAntes),
                             suavesHabitual: suaves(pHab), suavesAntes: suaves(pAntes),
                             cadenciaHabitual: cadencia(pHab), cadenciaAntes: cadencia(pAntes),
                             rodillaHabitual: rodilla(pHab), rodillaAntes: rodilla(pAntes),
                             ventana: "MIN \(max(m0, 0))–\(m1)")
    }
}
