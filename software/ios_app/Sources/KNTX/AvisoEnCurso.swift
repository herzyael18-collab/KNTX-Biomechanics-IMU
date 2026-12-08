import Foundation
import UserNotifications

/// Aviso fijo en la pantalla de bloqueo mientras corres o juegas.
/// Se reemplaza siempre la misma notificación (mismo id), sin sonido ni vibración.
@MainActor
enum AvisoEnCurso {
    static let id = "kntx.enCurso"

    static func pedirPermiso() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in }
    }

    static func actualizar(titulo: String, cuerpo: String) {
        let c = UNMutableNotificationContent()
        c.title = titulo
        c.body = cuerpo
        c.sound = nil
        c.interruptionLevel = .passive        // no enciende la pantalla ni suena
        c.threadIdentifier = id
        c.relevanceScore = 1
        let req = UNNotificationRequest(identifier: id, content: c, trigger: nil)
        UNUserNotificationCenter.current().add(req)
    }

    static func quitar() {
        let centro = UNUserNotificationCenter.current()
        centro.removePendingNotificationRequests(withIdentifiers: [id])
        centro.removeDeliveredNotifications(withIdentifiers: [id])
    }
}
