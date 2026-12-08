import Foundation
import CoreLocation

struct Coordenada: Codable, Sendable {
    var lat: Double
    var lon: Double
    var coordenada: CLLocationCoordinate2D { .init(latitude: lat, longitude: lon) }
}

/// Resumen de una carrera terminada (se guarda en el teléfono).
struct ResumenSesion: Codable, Identifiable, Sendable {
    var id = UUID()
    var fecha: Date
    var duracion: TimeInterval
    var distanciaM: Double
    var zancadas: Int
    var cadenciaMedia: Int?
    var pisadasSuaves: Int
    var pisadasTotales: Int
    /// Recorrido por tramos (nil en sesiones viejas o sin GPS).
    var ruta: [[Coordenada]]?
    /// Dolor marcado durante la carrera.
    var dolores: [MarcaDolor]?
    /// true si la app se cerró a media carrera y la sesión se recuperó del respaldo.
    var recuperada: Bool?
    /// Calificación de técnica (nil si no hubo suficientes zancadas corriendo).
    var tecnica: Tecnica?
    /// Trazo medio del tobillo respecto a la cadera (coordenadas del dibujo de la pierna).
    var trazo: [Coordenada]?
    /// "correr" (nil en sesiones viejas) o "basquet".
    var actividad: String?
    var basquet: ResumenBasquet?
    /// Nombre del CSV con los datos crudos (Archivos › En mi iPhone › KNTX).
    var archivoDatos: String?
    /// Zancadas de muestra para stickers e insignia (trazos del tobillo) y desde cuál son del último tercio.
    var zancadasTrazo: [[Coordenada]]?
    var desdeTardias: Int?
    /// Zancada media (cadera, rodilla, tobillo) × 40, para la tarjeta «una zancada, 8 instantes».
    var cicloMedio: [[Double]]?
    /// Qué cambió en los minutos antes de marcar dolor (para el expediente del fisio).
    var antesDelDolor: AntesDelDolor?
    /// Canción destacada (Apple Music) para la tarjeta de compartir.
    var momentoMusical: MomentoMusical?
    /// Récords personales que rompiste en esta sesión.
    var records: [RecordNuevo]?

    var esBasquet: Bool { actividad == "basquet" }

    var ritmoSegPorKm: Double? {
        distanciaM > 50 ? duracion / (distanciaM / 1000) : nil
    }
    /// «De cada 20 pasos, N fueron suaves»
    var suavesDe20: Int? {
        pisadasTotales >= 10 ? Int((Double(pisadasSuaves) / Double(pisadasTotales) * 20).rounded()) : nil
    }
}

struct AntesDelDolor: Codable, Sendable {
    var trazoHabitual: [Coordenada]
    var trazoAntes: [Coordenada]
    var suavesHabitual: Int?      // de cada 20
    var suavesAntes: Int?
    var cadenciaHabitual: Int?
    var cadenciaAntes: Int?
    var rodillaHabitual: Double?  // flexión al aterrizar (°)
    var rodillaAntes: Double?
    var ventana: String           // p. ej. «min 24–27»
}

struct MarcaDolor: Codable, Sendable, Equatable {
    var fecha: Date?
    var minuto: TimeInterval
    var zona: String
    var intensidad: Int      // 0–10
    var accion: String       // SEGUIR SUAVE · CAMINAR · TERMINAR
}

@MainActor
final class Sesiones: ObservableObject {
    @Published private(set) var lista: [ResumenSesion] = []
    @Published private(set) var checkins: [CheckIn] = []
    @Published var alertaPospuestaHasta: Date? {
        didSet { UserDefaults.standard.set(alertaPospuestaHasta, forKey: "kntx.alerta-pospuesta") }
    }
    private let claveCheckins = "kntx.checkins.v1"

    var salud: EvaluacionSalud { MotorSalud.evaluar(sesiones: lista, checkins: checkins) }
    var checkinPendiente: ResumenSesion? { MotorSalud.checkinPendiente(sesiones: lista, checkins: checkins) }

    func guardar(_ c: CheckIn) {
        checkins.insert(c, at: 0)
        if let d = try? JSONEncoder().encode(checkins) { UserDefaults.standard.set(d, forKey: claveCheckins) }
    }
    private let clave = "kntx.sesiones.v1"
    private let claveBorrador = "kntx.sesion-en-curso.v1"

    init() {
        alertaPospuestaHasta = UserDefaults.standard.object(forKey: "kntx.alerta-pospuesta") as? Date
        if let d = UserDefaults.standard.data(forKey: claveCheckins),
           let l = try? JSONDecoder().decode([CheckIn].self, from: d) {
            checkins = l
        }
        if let d = UserDefaults.standard.data(forKey: clave),
           let l = try? JSONDecoder().decode([ResumenSesion].self, from: d) {
            lista = l
        }
        // Si la app se cerró a media carrera, la sesión no se pierde: se recupera del respaldo.
        if let d = UserDefaults.standard.data(forKey: claveBorrador),
           var r = try? JSONDecoder().decode(ResumenSesion.self, from: d) {
            r.recuperada = true
            UserDefaults.standard.removeObject(forKey: claveBorrador)
            if r.duracion > 30 { guardar(r) }
        }
    }

    /// Meta de cadencia personal: tu cadencia habitual corriendo + 5 % (Heiderscheit 2011), entre 160 y 185.
    var metaCadencia: Int {
        let manual = UserDefaults.standard.integer(forKey: "kntx.cadenciaManual")
        if manual >= 140 { return manual }
        return metaCadenciaAuto
    }
    var metaCadenciaAuto: Int {
        let c = lista.filter { !$0.esBasquet }.compactMap(\.cadenciaMedia).filter { $0 >= 130 }.prefix(5).sorted()
        guard c.count >= 3 else { return 170 }
        return min(185, max(160, Int((Double(c[c.count / 2]) * 1.05).rounded())))
    }

    func guardar(_ r: ResumenSesion) {
        lista.insert(r, at: 0)
        if let d = try? JSONEncoder().encode(lista) {
            UserDefaults.standard.set(d, forKey: clave)
        }
    }

    private func persistir() {
        if let d = try? JSONEncoder().encode(lista) { UserDefaults.standard.set(d, forKey: clave) }
    }

    func borrar(_ id: UUID) {
        lista.removeAll { $0.id == id }
        persistir()
    }

    /// Copia de seguridad: todas las sesiones y check-ins en un JSON.
    struct Respaldo: Codable { var sesiones: [ResumenSesion]; var checkins: [CheckIn]; var fecha: Date }

    func exportarRespaldo() -> URL? {
        let r = Respaldo(sesiones: lista, checkins: checkins, fecha: Date())
        guard let d = try? JSONEncoder().encode(r) else { return nil }
        let f = DateFormatter(); f.dateFormat = "yyyyMMdd"
        let u = FileManager.default.temporaryDirectory.appendingPathComponent("KNTX_respaldo_\(f.string(from: Date())).json")
        try? d.write(to: u)
        return u
    }

    /// Restaura un respaldo sin duplicar: agrega solo las sesiones que no tienes.
    @discardableResult
    func restaurar(desde url: URL) -> Int {
        let acceso = url.startAccessingSecurityScopedResource()
        defer { if acceso { url.stopAccessingSecurityScopedResource() } }
        guard let d = try? Data(contentsOf: url),
              let r = try? JSONDecoder().decode(Respaldo.self, from: d) else { return -1 }
        let ids = Set(lista.map(\.id))
        let nuevas = r.sesiones.filter { !ids.contains($0.id) }
        lista = (lista + nuevas).sorted { $0.fecha > $1.fecha }
        let idsC = Set(checkins.map(\.id))
        checkins = (checkins + r.checkins.filter { !idsC.contains($0.id) }).sorted { $0.fecha > $1.fecha }
        persistir()
        if let dc = try? JSONEncoder().encode(checkins) { UserDefaults.standard.set(dc, forKey: claveCheckins) }
        return nuevas.count
    }

    /// Respaldo de la carrera en curso (cada pocos segundos).
    func guardarBorrador(_ r: ResumenSesion) {
        if let d = try? JSONEncoder().encode(r) {
            UserDefaults.standard.set(d, forKey: claveBorrador)
        }
    }

    func borrarBorrador() {
        UserDefaults.standard.removeObject(forKey: claveBorrador)
    }
}
