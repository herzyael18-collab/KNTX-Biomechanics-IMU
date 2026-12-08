import Foundation

/// Guarda cada paquete del gateway en un CSV (Archivos › En mi iPhone › KNTX).
/// Sirve para revisar y ajustar los algoritmos con datos reales.
@MainActor
final class Grabadora {
    private var archivo: FileHandle?
    private(set) var url: URL?
    private var inicio = Date()

    func empezar(actividad: String) {
        detener()
        let docs = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
        let f = DateFormatter()
        f.dateFormat = "yyyyMMdd_HHmmss"
        let u = docs.appendingPathComponent("KNTX_\(actividad)_\(f.string(from: Date())).csv")
        let encabezado = "t_tel_s,ms,mask,knee,ankle,hip,pelvis,peakTibiaG,tibiaDeg,pieDeg,steps,hz0,hz1,hz2,hz3,evento\n"
        FileManager.default.createFile(atPath: u.path, contents: encabezado.data(using: .utf8))
        archivo = try? FileHandle(forWritingTo: u)
        archivo?.seekToEndOfFile()
        url = u
        inicio = Date()
    }

    func escribir(_ linea: String, evento: String = "") {
        guard let a = archivo else { return }
        let t = String(format: "%.3f", Date().timeIntervalSince(inicio))
        if let d = "\(t),\(linea),\(evento)\n".data(using: .utf8) { a.write(d) }
    }

    /// Marca un evento (p. ej. «salto», «nueva_reta») en una línea propia.
    func marcar(_ evento: String) {
        escribir(",,,,,,,,,,,,,", evento: evento)
    }

    func detener() {
        try? archivo?.close()
        archivo = nil
    }
}
