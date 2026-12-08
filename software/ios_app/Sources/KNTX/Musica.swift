import Foundation
import MediaPlayer
import CoreLocation

/// Canción que sonó en Apple Music (app Música) durante la carrera.
struct CancionSonada: Codable, Sendable {
    var titulo: String
    var artista: String
    var desde: Date
    var hasta: Date
    var segundoInicial: Double   // en qué segundo de la canción ibas cuando la detectamos
}

/// El «momento musical» que va en la tarjeta para compartir.
struct MomentoMusical: Codable, Sendable {
    enum Tipo: String, Codable, Sendable { case rapido, suave, cadencia, final }
    var tipo: Tipo
    var titulo: String
    var artista: String
    var dato: String            // la cifra que lo demuestra (p. ej. «4:52 /km»)
    var detalle: String         // «km 2.4–3.1 · min 1:12 de la canción»
    var tramo: [Coordenada]?    // pedazo de ruta donde sonó (lat, lon)

    var frase: String {
        switch tipo {
        case .rapido: return "Con esta no te alcanzaban"
        case .suave: return "Ni se te oyó llegar"
        case .cadencia: return "Tus pies se sabían la letra"
        case .final: return "Te guardaste lo mejor para el final"
        }
    }
    /// El «galardón»: qué significa la frase, en palabras simples.
    var premio: String {
        switch tipo {
        case .rapido: return "TU TRAMO MÁS RÁPIDO"
        case .suave: return "TUS PISADAS MÁS SUAVES"
        case .cadencia: return "TU CADENCIA EN EL PUNTO"
        case .final: return "TU MEJOR CIERRE"
        }
    }
    var explicacion: String {
        switch tipo {
        case .rapido: return "Fue tu ritmo más rápido de toda la carrera."
        case .suave: return "Fue cuando más suave pisaste en toda la carrera."
        case .cadencia: return "Fue cuando más pasos diste justo en tu cadencia meta."
        case .final: return "Cerraste más rápido que tu promedio de la carrera."
        }
    }
}

/// Lee qué suena en la app Música mientras corres (cada 5 s; sigue con la pantalla bloqueada).
@MainActor
final class Musica: ObservableObject {
    @Published private(set) var permitido = false
    private(set) var canciones: [CancionSonada] = []
    private var tarea: Task<Void, Never>?

    init() { permitido = MPMediaLibrary.authorizationStatus() == .authorized }

    func pedirPermiso() {
        guard MPMediaLibrary.authorizationStatus() == .notDetermined else { return }
        MPMediaLibrary.requestAuthorization { estado in
            Task { @MainActor in self.permitido = estado == .authorized }
        }
    }

    func empezar() {
        canciones = []
        pedirPermiso()
        tarea?.cancel()
        tarea = Task { [weak self] in
            while !Task.isCancelled {
                self?.revisar()
                try? await Task.sleep(nanoseconds: 5_000_000_000)
            }
        }
    }

    func detener() {
        tarea?.cancel()
        tarea = nil
    }

    private func revisar() {
        guard MPMediaLibrary.authorizationStatus() == .authorized else { return }
        let reproductor = MPMusicPlayerController.systemMusicPlayer
        let ahora = Date()
        guard reproductor.playbackState == .playing, let item = reproductor.nowPlayingItem,
              let titulo = item.title else { return }
        let artista = item.artist ?? ""
        if var ultima = canciones.last, ultima.titulo == titulo, ultima.artista == artista,
           ahora.timeIntervalSince(ultima.hasta) < 20 {
            ultima.hasta = ahora
            canciones[canciones.count - 1] = ultima
        } else {
            canciones.append(CancionSonada(titulo: titulo, artista: artista, desde: ahora, hasta: ahora,
                                           segundoInicial: reproductor.currentPlaybackTime.isFinite
                                               ? reproductor.currentPlaybackTime : 0))
        }
    }

    /// Elige el momento más destacado: la canción (≥ 60 s) en la que más te despegaste de tu propio promedio.
    func momento(pisadas: [Pisada], historial: [(Date, Double, CLLocationCoordinate2D)],
                 meta: Int, duracion: TimeInterval) -> MomentoMusical? {
        let tramos = canciones.filter { $0.hasta.timeIntervalSince($0.desde) >= 60 }
        guard !tramos.isEmpty else { return nil }

        func ritmo(_ a: Date, _ b: Date) -> (Double, Double, Double)? {   // (s/km, km desde, km hasta)
            let h = historial.filter { $0.0 >= a && $0.0 <= b }
            guard let p = h.first, let u = h.last, u.1 - p.1 > 150 else { return nil }
            return (u.0.timeIntervalSince(p.0) / ((u.1 - p.1) / 1000), p.1 / 1000, u.1 / 1000)
        }
        let total = historial.last.map { ($0.1, $0.0.timeIntervalSince(historial.first!.0)) }
        let ritmoMedio: Double? = total.flatMap { $0.0 > 500 ? $0.1 / ($0.0 / 1000) : nil }
        let corriendo = pisadas.filter(\.corriendo)
        let suaveMedio = corriendo.isEmpty ? 0 : Double(corriendo.filter { !$0.fuerte }.count) / Double(corriendo.count)

        var mejor: (Double, MomentoMusical)?
        func considerar(_ puntaje: Double, _ m: MomentoMusical) {
            if puntaje > (mejor?.0 ?? 0.03) { mejor = (puntaje, m) }   // al menos 3 % mejor que tu promedio
        }
        for (i, c) in tramos.enumerated() {
            let minuto = formatoTiempo(c.segundoInicial + 30)
            let tramo = historial.filter { $0.0 >= c.desde && $0.0 <= c.hasta }
                .map { Coordenada(lat: $0.2.latitude, lon: $0.2.longitude) }
            if let r = ritmo(c.desde, c.hasta), let medio = ritmoMedio {
                let det = String(format: "km %.1f–%.1f · min %@ de la canción", r.1, r.2, minuto)
                considerar((medio - r.0) / medio, MomentoMusical(tipo: .rapido, titulo: c.titulo, artista: c.artista,
                    dato: formatoRitmo(r.0) + " /km", detalle: det, tramo: tramo))
                if i == tramos.count - 1, c.hasta.timeIntervalSince(c.desde) >= 90 {
                    let p = (medio - r.0) / medio
                    considerar(p * 0.9, MomentoMusical(tipo: .final, titulo: c.titulo, artista: c.artista,
                        dato: String(format: "%.0f %% más rápido", p * 100), detalle: det, tramo: tramo))
                }
            }
            let ps = corriendo.filter { $0.fecha >= c.desde && $0.fecha <= c.hasta }
            if ps.count >= 30 {
                let suave = Double(ps.filter { !$0.fuerte }.count) / Double(ps.count)
                if suaveMedio > 0 {
                    considerar((suave - suaveMedio) / suaveMedio, MomentoMusical(tipo: .suave, titulo: c.titulo, artista: c.artista,
                        dato: "\(Int((suave * 20).rounded())) de 20 suaves", detalle: "min \(minuto) de la canción", tramo: tramo))
                }
                let enMeta = Double(ps.filter { d in d.dt.map { abs(120 / $0 - Double(meta)) <= 3 } ?? false }.count) / Double(ps.count)
                if enMeta >= 0.5 {
                    considerar(enMeta - 0.45, MomentoMusical(tipo: .cadencia, titulo: c.titulo, artista: c.artista,
                        dato: "\(meta) pasos/min", detalle: "\(Int(enMeta * 100)) % de tus pasos en la meta · min \(minuto)", tramo: tramo))
                }
            }
        }
        return mejor?.1
    }
}
