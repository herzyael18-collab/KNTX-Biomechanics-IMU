import ActivityKit
import Foundation

// ⚠️ Este archivo está duplicado en Sources/KNTX y Sources/KNTXWidget: deben ser idénticos.
/// Datos de la Actividad en vivo (pantalla bloqueada y Dynamic Island).
struct CarreraAtributos: ActivityAttributes, Sendable {
    struct ContentState: Codable, Hashable, Sendable {
        /// Momento en que «empezó» el reloj, ya descontando pausas (el reloj corre solo).
        var inicio: Date
        var pausado: Bool
        var transcurrido: Double
        var km: Double
        var ritmo: String
        var cadencia: Int?
        var suaves: Int?
        var saltos: Int?
        var saltoMax: Int?
    }
    /// "correr" o "basquet"
    var actividad: String
}
