import SwiftUI

@main
struct KNTXApp: App {
    @StateObject private var ble = BLEManager()
    @StateObject private var ubicacion = Ubicacion()
    @StateObject private var coach = Coach()
    @StateObject private var sesiones = Sesiones()

    @AppStorage("kntx.apariencia") private var apariencia = Apariencia.claro.rawValue
    @Environment(\.scenePhase) private var fase
    @State private var reloj = Date()

    init() {
        KXFuentes.registrar()
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(ble)
                .environmentObject(ubicacion)
                .environmentObject(coach)
                .environmentObject(sesiones)
                .preferredColorScheme((Apariencia(rawValue: apariencia) ?? .claro).esquema(reloj))
                .onChange(of: fase) { _, f in if f == .active { reloj = Date() } }
                .task {
                    // Revisa la hora cada 5 min para el modo «Oscuro de noche».
                    while !Task.isCancelled {
                        try? await Task.sleep(nanoseconds: 300_000_000_000)
                        reloj = Date()
                    }
                }
        }
    }
}
