import Foundation
import UserNotifications

/// Motor de reglas de salud (lienzo · B-Reglas). KNTX observa y avisa; nunca diagnostica.
/// Reglas a validar con un profesional.
struct CheckIn: Codable, Sendable, Identifiable {
    var id = UUID()
    var fecha: Date
    var sesion: UUID           // sesión en la que se marcó el dolor
    var zona: String
    var dolorEnCarrera: Int
    var dolorAlDespertar: Int  // 0–10, en reposo
    var dueleAlCaminar: Bool
    var unSoloPunto: Bool
    var masQueLaSemanaPasada: Bool
}

enum NivelAviso: Int, Codable, Sendable, Comparable {
    case ninguno = 0, atencion = 1, dolor = 2, consulta = 3
    static func < (a: Self, b: Self) -> Bool { a.rawValue < b.rawValue }
    var nombre: String {
        switch self {
        case .ninguno: return ""
        case .atencion: return "Atención"
        case .dolor: return "Dolor vigilado"
        case .consulta: return "Consulta recomendada"
        }
    }
}

struct Motivo: Sendable, Hashable {
    let texto: String
    let regla: String
}

struct EvaluacionSalud: Sendable {
    var nivel: NivelAviso
    var motivos: [Motivo]
    var fecha: Date
}

enum MotorSalud {
    /// Evalúa con tus sesiones y check-ins (más recientes primero).
    static func evaluar(sesiones: [ResumenSesion], checkins: [CheckIn], hoy: Date = Date()) -> EvaluacionSalud {
        var nivel = NivelAviso.ninguno
        var motivos: [Motivo] = []
        let cal = Calendar.current
        func subir(_ n: NivelAviso, _ m: Motivo) {
            if n > nivel { nivel = n; motivos = [] }
            if n == nivel { motivos.append(m) }
        }

        // --- NIVEL 3 · Consulta recomendada
        let recientes = sesiones.filter { hoy.timeIntervalSince($0.fecha) < 14 * 86_400 }
        if let d = recientes.compactMap({ $0.dolores?.max { $0.intensidad < $1.intensidad } })
            .max(by: { $0.intensidad < $1.intensidad }), d.intensidad > 5 {
            subir(.consulta, Motivo(texto: "Marcaste \(d.intensidad)/10 en \(d.zona.lowercased()). El límite seguro es 5.",
                                    regla: "LÍMITE DEL MODELO DE MONITOREO DEL DOLOR"))
        }
        if let c = checkins.first, hoy.timeIntervalSince(c.fecha) < 3 * 86_400 {
            if c.dolorAlDespertar > 0 {
                subir(.consulta, Motivo(texto: "Al despertar seguía en \(c.dolorAlDespertar)/10\(c.dueleAlCaminar ? ", y te duele al caminar" : "").",
                                        regla: "DEBERÍA QUITARSE PARA LA MAÑANA SIGUIENTE"))
            }
            if c.unSoloPunto {
                subir(.consulta, Motivo(texto: "Lo sientes en un solo punto que puedes señalar con un dedo.",
                                        regla: "SEÑAL DE POSIBLE LESIÓN ÓSEA POR ESTRÉS"))
            }
            if c.masQueLaSemanaPasada {
                subir(.consulta, Motivo(texto: "Te duele más que la semana pasada.",
                                        regla: "EL DOLOR NO DEBE SUBIR SEMANA A SEMANA"))
            }
        }
        // Dolor en 3 sesiones seguidas
        let ultimas3 = Array(sesiones.prefix(3))
        if ultimas3.count == 3, ultimas3.allSatisfy({ !($0.dolores ?? []).isEmpty }) {
            subir(.consulta, Motivo(texto: "Marcaste dolor en tus últimas 3 sesiones seguidas.",
                                    regla: "DEFINICIÓN DE LESIÓN DE CARRERA · YAMATO 2015"))
        }

        // --- NIVEL 2 · Dolor vigilado
        if let s = sesiones.first, hoy.timeIntervalSince(s.fecha) < 3 * 86_400,
           let d = s.dolores?.max(by: { $0.intensidad < $1.intensidad }), (1...5).contains(d.intensidad) {
            subir(.dolor, Motivo(texto: "Marcaste \(d.intensidad)/10 en \(d.zona.lowercased()) en tu última sesión.",
                                 regla: "MODELO DE MONITOREO DEL DOLOR · SILBERNAGEL 2007"))
        }

        // --- NIVEL 1 · Atención (carga)
        func km(_ desde: Date, _ hasta: Date) -> Double {
            sesiones.filter { !$0.esBasquet && $0.fecha >= desde && $0.fecha < hasta }.map(\.distanciaM).reduce(0, +) / 1000
        }
        let hace7 = cal.date(byAdding: .day, value: -7, to: hoy)!, hace14 = cal.date(byAdding: .day, value: -14, to: hoy)!
        let estaSemana = km(hace7, hoy.addingTimeInterval(60)), anterior = km(hace14, hace7)
        if anterior >= 3, estaSemana > anterior * 1.3 {
            subir(.atencion, Motivo(texto: String(format: "Tus km subieron %.0f %% respecto a la semana anterior.", (estaSemana / anterior - 1) * 100),
                                    regla: "NIELSEN 2014 · SUBIDAS DE >30 % PRECEDEN LESIONES"))
        }
        if let ultima = sesiones.first(where: { !$0.esBasquet }), ultima.distanciaM > 0 {
            let hace30 = cal.date(byAdding: .day, value: -30, to: ultima.fecha)!
            let previa = sesiones.filter { !$0.esBasquet && $0.id != ultima.id && $0.fecha >= hace30 && $0.fecha < ultima.fecha }
                .map(\.distanciaM).max() ?? 0
            if previa > 1000, ultima.distanciaM > previa * 1.1, hoy.timeIntervalSince(ultima.fecha) < 3 * 86_400 {
                subir(.atencion, Motivo(texto: "Tu última carrera fue más de 10 % más larga que la más larga del último mes.",
                                        regla: "BERTELSEN, NIELSEN ET AL. 2025"))
            }
        }
        return EvaluacionSalud(nivel: nivel, motivos: motivos, fecha: hoy)
    }

    /// Sesión reciente con dolor a la que todavía no se le hizo el check-in de la mañana.
    static func checkinPendiente(sesiones: [ResumenSesion], checkins: [CheckIn], hoy: Date = Date()) -> ResumenSesion? {
        guard let s = sesiones.first(where: { !($0.dolores ?? []).isEmpty }),
              !checkins.contains(where: { $0.sesion == s.id }),
              hoy.timeIntervalSince(s.fecha) < 3 * 86_400 else { return nil }
        // Se pregunta a partir de las 5:00 del día siguiente
        let cal = Calendar.current
        let manana = cal.date(bySettingHour: 5, minute: 0, second: 0, of: cal.date(byAdding: .day, value: 1, to: s.fecha)!)!
        return hoy >= manana ? s : nil
    }

    /// Recordatorio local a las 7:30 del día siguiente.
    static func programarCheckin(zona: String, fecha: Date) {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { ok, _ in
            guard ok else { return }
            let c = UNMutableNotificationContent()
            c.title = "¿Cómo amaneció tu \(zona.lowercased())?"
            c.body = "30 segundos. Lo comparamos con ayer."
            let cal = Calendar.current
            var dc = cal.dateComponents([.year, .month, .day], from: cal.date(byAdding: .day, value: 1, to: fecha)!)
            let minutos = UserDefaults.standard.object(forKey: "kntx.horaCheckin") as? Int ?? (7 * 60 + 30)
            dc.hour = minutos / 60; dc.minute = minutos % 60
            UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: "kntx.checkin",
                                             content: c,
                                             trigger: UNCalendarNotificationTrigger(dateMatching: dc, repeats: false)))
        }
    }
}
