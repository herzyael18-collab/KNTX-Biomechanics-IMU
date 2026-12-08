import Foundation
import CoreLocation

/// GPS del teléfono para distancia y ritmo en exterior.
@MainActor
final class Ubicacion: NSObject, ObservableObject {
    @Published private(set) var distanciaM: Double = 0
    @Published private(set) var ritmoSegPorKm: Double?     // de los últimos ~30 s
    @Published private(set) var permitido = false
    /// Tramos del recorrido (se abre uno nuevo al reanudar después de una pausa).
    @Published private(set) var segmentos: [[CLLocationCoordinate2D]] = []
    @Published private(set) var tieneSenal = false

    private let lm = CLLocationManager()
    private var activo = false
    private var ultima: CLLocation?
    private var muestras: [(Date, Double)] = []             // (tiempo, distancia acumulada)
    /// Toda la carrera: (momento, distancia acumulada, coordenada) — para saber dónde sonó cada canción.
    private(set) var historial: [(Date, Double, CLLocationCoordinate2D)] = []
    private var sesionFondo: CLBackgroundActivitySession?   // sigue grabando con la pantalla bloqueada

    override init() {
        super.init()
        lm.delegate = self
        lm.activityType = .fitness
        lm.desiredAccuracy = kCLLocationAccuracyBest
        lm.distanceFilter = 3
        actualizarPermiso(lm.authorizationStatus)
    }

    func pedirPermiso() {
        if lm.authorizationStatus == .notDetermined { lm.requestWhenInUseAuthorization() }
    }

    func iniciar() {
        distanciaM = 0
        ritmoSegPorKm = nil
        ultima = nil
        muestras = []
        segmentos = [[]]
        historial = []
        tieneSenal = false
        activo = true
        pedirPermiso()
        lm.allowsBackgroundLocationUpdates = true
        lm.pausesLocationUpdatesAutomatically = false
        lm.showsBackgroundLocationIndicator = true
        sesionFondo = CLBackgroundActivitySession()
        lm.startUpdatingLocation()
    }

    func pausar() { activo = false; ultima = nil }
    func reanudar() { activo = true; segmentos.append([]) }

    func detener() {
        activo = false
        lm.stopUpdatingLocation()
        lm.allowsBackgroundLocationUpdates = false
        sesionFondo?.invalidate()
        sesionFondo = nil
    }

    private func actualizarPermiso(_ s: CLAuthorizationStatus) {
        permitido = s == .authorizedWhenInUse || s == .authorizedAlways
    }

    private func agregar(_ loc: CLLocation) {
        guard activo, loc.horizontalAccuracy >= 0, loc.horizontalAccuracy < 25 else { return }
        if let u = ultima {
            let d = loc.distance(from: u)
            // ignora saltos imposibles para alguien corriendo (> 10 m/s)
            if d / max(loc.timestamp.timeIntervalSince(u.timestamp), 0.1) < 10 {
                distanciaM += d
            }
        }
        ultima = loc
        tieneSenal = true
        if segmentos.isEmpty { segmentos = [[]] }
        segmentos[segmentos.count - 1].append(loc.coordinate)
        let ahora = Date()
        historial.append((ahora, distanciaM, loc.coordinate))
        muestras.append((ahora, distanciaM))
        muestras.removeAll { ahora.timeIntervalSince($0.0) > 30 }
        if let primera = muestras.first, distanciaM - primera.1 > 20 {
            let seg = ahora.timeIntervalSince(primera.0)
            ritmoSegPorKm = seg / ((distanciaM - primera.1) / 1000)
        }
    }
}

extension Ubicacion: @preconcurrency CLLocationManagerDelegate {
    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        for l in locations { agregar(l) }
    }

    func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        actualizarPermiso(manager.authorizationStatus)
    }
}
