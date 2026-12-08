import SwiftUI
import UIKit
import CoreText

// Sistema visual KNTX · dirección B (laboratorio editorial) · paleta Petróleo.
// Marca fría; los colores cálidos son SOLO para avisos de salud.
extension Color {
    init(hex: UInt32) {
        self.init(.sRGB,
                  red: Double((hex >> 16) & 0xFF) / 255,
                  green: Double((hex >> 8) & 0xFF) / 255,
                  blue: Double(hex & 0xFF) / 255,
                  opacity: 1)
    }
}

enum KX {
    // Marca · cada color tiene su versión de día y de noche (modo oscuro).
    static let papel = Color(dia: 0xF1EFEA, noche: 0x0E1A1E)
    static let tinta = Color(dia: 0x111111, noche: 0xECEAE4)
    static let gris = Color(dia: 0x555555, noche: 0x9AA8A8)
    static let grisClaro = Color(dia: 0xD9D5CC, noche: 0x2A3A3F)
    static let petroleo = Color(dia: 0x0F4C5C, noche: 0x5FB3B3)
    static let petroleoOscuro = Color(hex: 0x0A3742)
    static let trazo = Color(hex: 0x5E9C9A)
    static let trazoFoto = Color(dia: 0x8FD0C8, noche: 0x0B3540)
    static let niebla = Color(dia: 0xCFE1DC, noche: 0x1C3338)
    /// Fondo de tarjetas sobre el papel.
    static let tarjeta = Color(dia: 0xF8F7F3, noche: 0x15252A)
    // Avisos de salud (siempre con forma + palabra)
    static let ocre = Color(dia: 0xA87A12, noche: 0xD8A945)     // Nivel 1 · Atención · círculo hueco
    static let arcilla = Color(dia: 0xC4561E, noche: 0xE57F4A)  // Nivel 2 · Dolor vigilado · triángulo
    static let rojo = Color(dia: 0xA3241B, noche: 0xE25B50)     // Nivel 3 · Consulta · cuadrado

    /// Barlow Condensed: cifras y titulares.
    static func titulo(_ size: CGFloat, bold: Bool = false) -> Font {
        .custom(bold ? "BarlowCondensed-Bold" : "BarlowCondensed-SemiBold", fixedSize: size)
    }
    /// IBM Plex Mono: etiquetas, unidades y botones.
    static func mono(_ size: CGFloat, medio: Bool = false) -> Font {
        .custom(medio ? "IBMPlexMono-SemiBold" : "IBMPlexMono-Regular", fixedSize: size)
    }
    /// Texto corrido.
    static func texto(_ size: CGFloat, _ peso: Font.Weight = .regular) -> Font {
        .system(size: size, weight: peso)
    }
}

extension Color {
    /// Color que cambia solo entre modo claro y oscuro.
    init(dia: UInt32, noche: UInt32) {
        self.init(uiColor: UIColor { rasgos in
            let h = rasgos.userInterfaceStyle == .dark ? noche : dia
            return UIColor(red: CGFloat((h >> 16) & 0xFF) / 255, green: CGFloat((h >> 8) & 0xFF) / 255,
                           blue: CGFloat(h & 0xFF) / 255, alpha: 1)
        })
    }
}

/// Apariencia elegida en Perfil › Ajustes.
enum Apariencia: String, CaseIterable, Identifiable {
    case claro, oscuro, sistema, noche
    var id: String { rawValue }
    var nombre: String {
        switch self {
        case .claro: return "Claro"
        case .oscuro: return "Oscuro"
        case .sistema: return "Como el iPhone"
        case .noche: return "Oscuro de noche"
        }
    }
    var detalle: String {
        switch self {
        case .claro: return "Siempre papel."
        case .oscuro: return "Siempre petróleo noche."
        case .sistema: return "Sigue el modo de tu iPhone."
        case .noche: return "Oscuro de 7 pm a 7 am: ideal para correr de noche."
        }
    }
    func esquema(_ ahora: Date = Date()) -> ColorScheme? {
        switch self {
        case .claro: return .light
        case .oscuro: return .dark
        case .sistema: return nil
        case .noche:
            let h = Calendar.current.component(.hour, from: ahora)
            return (h >= 19 || h < 7) ? .dark : .light
        }
    }
}

enum KXFuentes {
    @MainActor private static var listo = false

    /// Registra las fuentes incluidas en la app (Barlow Condensed e IBM Plex Mono, licencia OFL).
    @MainActor static func registrar() {
        guard !listo else { return }
        listo = true
        let urls = Bundle.module.urls(forResourcesWithExtension: "ttf", subdirectory: "Fonts") ?? []
        for url in urls {
            CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil)
        }
    }
}

/// Etiqueta en mayúsculas estilo laboratorio.
struct Etiqueta: View {
    let texto: String
    var color: Color = KX.tinta
    init(_ texto: String, color: Color = KX.tinta) { self.texto = texto; self.color = color }
    var body: some View {
        Text(texto.uppercased())
            .font(KX.mono(11))
            .tracking(0.7)
            .foregroundStyle(color)
    }
}

/// Botón rectangular de la dirección B.
struct BotonKX: View {
    enum Estilo { case tinta, petroleo, linea }
    let titulo: String
    var estilo: Estilo = .tinta
    let accion: () -> Void

    var body: some View {
        Button(action: accion) {
            Text(titulo.uppercased())
                .font(KX.mono(15, medio: true))
                .tracking(0.9)
                .frame(maxWidth: .infinity)
                .frame(height: 56)
                .foregroundStyle(estilo == .linea ? KX.tinta : KX.papel)
                .background(fondo)
                .overlay(Rectangle().stroke(estilo == .petroleo ? KX.petroleo : KX.tinta, lineWidth: 1))
        }
        .buttonStyle(.plain)
    }

    private var fondo: Color {
        switch estilo {
        case .tinta: return KX.tinta
        case .petroleo: return KX.petroleo
        case .linea: return .clear
        }
    }
}

func formatoTiempo(_ s: TimeInterval) -> String {
    let t = Int(s.rounded(.down))
    let h = t / 3600, m = (t % 3600) / 60, seg = t % 60
    return h > 0 ? String(format: "%d:%02d:%02d", h, m, seg) : String(format: "%d:%02d", m, seg)
}

func formatoRitmo(_ segPorKm: Double?) -> String {
    guard let r = segPorKm, r.isFinite, r > 0, r < 30 * 60 else { return "—:—" }
    let t = Int(r.rounded())
    return String(format: "%d:%02d", t / 60, t % 60)
}

extension Locale {
    /// Español de México para fechas y textos con formato.
    static let kntx = Locale(identifier: "es_MX")
}
