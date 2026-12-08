@preconcurrency import ActivityKit
import Foundation

/// Arranca, actualiza y termina la Actividad en vivo (pantalla bloqueada + Dynamic Island).
/// Si iOS no la permite, la app usa el aviso de notificación como respaldo.
@MainActor
final class ActividadEnVivo {
    static let shared = ActividadEnVivo()
    private var actividad: Activity<CarreraAtributos>?

    var activa: Bool { actividad != nil }

    @discardableResult
    func empezar(tipo: String, estado: CarreraAtributos.ContentState) -> Bool {
        cerrarViejas()
        guard ActivityAuthorizationInfo().areActivitiesEnabled else { return false }
        do {
            actividad = try Activity.request(attributes: CarreraAtributos(actividad: tipo),
                                             content: .init(state: estado, staleDate: nil),
                                             pushType: nil)
            return true
        } catch {
            actividad = nil
            return false
        }
    }

    func actualizar(_ estado: CarreraAtributos.ContentState) {
        guard let actual = actividad else { return }
        nonisolated(unsafe) let a = actual
        Task { await a.update(.init(state: estado, staleDate: nil)) }
    }

    func terminar() {
        guard let actual = actividad else { cerrarViejas(); return }
        actividad = nil
        nonisolated(unsafe) let a = actual
        Task { await a.end(nil, dismissalPolicy: .immediate) }
    }

    /// Por si la app se cerró a media carrera y quedó una actividad colgada.
    private func cerrarViejas() {
        for vieja in Activity<CarreraAtributos>.activities where vieja.id != actividad?.id {
            nonisolated(unsafe) let a = vieja
            Task { await a.end(nil, dismissalPolicy: .immediate) }
        }
    }
}
