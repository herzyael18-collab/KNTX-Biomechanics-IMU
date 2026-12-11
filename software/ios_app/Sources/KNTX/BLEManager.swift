import Foundation
import CoreBluetooth
import Combine

// Conexión BLE 5.0 con el Gateway KNTX (ESP32-S3). Protocolo: docs/protocolo-ble.md
//   Servicio  12345678-1234-5678-1234-56789abcdef0
//   TX notify 12345678-1234-5678-1234-56789abcdef1  (≈33 Hz, CSV de 14 campos)
//   RX write  12345678-1234-5678-1234-56789abcdef2  (comandos de 1 byte ASCII)

/// Un paquete TX: ms,mask,knee,ankle,hip,pelvis,peakTibiaG,tibiaDeg,pieDeg,steps,hz0,hz1,hz2,hz3
struct Telemetria {
    var ms: UInt32 = 0
    var mask: UInt8 = 0
    var rodilla: Double = 0
    var tobillo: Double = 0
    var cadera: Double = 0
    var pelvis: Double = 0
    var picoTibiaG: Double = 0
    var tibia: Double = 0
    var pie: Double = 0
    var zancadas: UInt32 = 0
    var hz: [Int] = [0, 0, 0, 0]

    init() {}

    init?(linea: String) {
        let c = linea.split(separator: ",", omittingEmptySubsequences: false)
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
        guard c.count >= 14,
              let ms = UInt32(c[0]), let mask = UInt8(c[1]),
              let knee = Double(c[2]), let ankle = Double(c[3]),
              let hip = Double(c[4]), let pelvis = Double(c[5]),
              let g = Double(c[6]), let tib = Double(c[7]), let pie = Double(c[8]),
              let steps = UInt32(c[9]) else { return nil }
        self.ms = ms; self.mask = mask
        self.rodilla = knee; self.tobillo = ankle; self.cadera = hip; self.pelvis = pelvis
        self.picoTibiaG = g; self.tibia = tib; self.zancadas = steps
        // El firmware de pruebas puede mandar el pie en 0.0: lo reconstruimos con tibia + tobillo.
        self.pie = abs(pie) < 0.05 ? tib + ankle : pie
        self.hz = (10...13).map { Int(c[$0]) ?? 0 }
    }

    func activo(_ nodo: Int) -> Bool { mask & (1 << UInt8(nodo)) != 0 }
    var sensoresActivos: Int { (0..<4).filter { activo($0) }.count }
}

enum Sensor: Int, CaseIterable, Identifiable {
    case lumbar = 0, tibia, femur, pie
    var id: Int { rawValue }
    var nombre: String {
        switch self {
        case .lumbar: return "Lumbar"
        case .tibia: return "Tibia"
        case .femur: return "Fémur"
        case .pie: return "Pie"
        }
    }
}

/// Una pisada del pie derecho (1 zancada = 2 pasos).
struct Pisada: Identifiable, Equatable {
    let id: Int
    let picoG: Double            // impacto pico en la tibia durante la zancada
    let rodillaContacto: Double  // flexión de rodilla cuando la S3 detecta la pisada (≈ contacto inicial)
    let dt: Double?              // duración de la zancada (s)
    var fecha = Date()
    var corriendo: Bool { (dt ?? 9) < 0.92 }   // > 130 pasos/min
    /// Umbral según la actividad. Caminando: RF-05 (3.0 g). Corriendo: lo normal es ~6 g
    /// y se considera impacto alto por encima de 8 g (Crowell & Davis 2011; Milner 2006).
    /// El BNO085 de la tibia satura en ±8 g (firmware SH-2), así que corriendo «fuerte» = llegó al tope (≥ 7.8 g).
    var umbral: Double { corriendo ? 7.8 : 3.0 }
    var fuerte: Bool { picoG >= umbral }
}

/// Un ciclo de zancada (cadera, rodilla, tobillo) remuestreado a 40 puntos, para dibujar el trazo.
struct Ciclo: Sendable {
    let puntos: [SIMD3<Double>]
    let corriendo: Bool
    var fecha = Date()
}

@MainActor
final class BLEManager: NSObject, ObservableObject {
    static let servicio = CBUUID(string: "12345678-1234-5678-1234-56789abcdef0")
    static let tx = CBUUID(string: "12345678-1234-5678-1234-56789abcdef1")
    static let rx = CBUUID(string: "12345678-1234-5678-1234-56789abcdef2")
    let nombreGateway = "KNTX_Gateway_S3"

    enum Estado: Equatable {
        case iniciando, buscando, conectando, conectado, sinConexion(String)
        var texto: String {
            switch self {
            case .iniciando: return "Iniciando Bluetooth…"
            case .buscando: return "Buscando tus sensores…"
            case .conectando: return "Conectando…"
            case .conectado: return "Conectado"
            case .sinConexion(let motivo): return motivo
            }
        }
    }

    // Lo que ve la pantalla (se publica a ~30 fps, no en cada paquete)
    @Published private(set) var estado: Estado = .iniciando
    @Published private(set) var t = Telemetria()          // valores suavizados para dibujar
    /// Batería (%) de cada sensor [lumbar, tibia, fémur, pie] y del gateway. nil = el gateway aún no la manda.
    @Published var bateria: [Int?] = [nil, nil, nil, nil]
    @Published var bateriaGateway: Int?
    @Published private(set) var recibiendo = false        // llegó un paquete en el último segundo
    @Published private(set) var paquetesPorSeg: Double = 0
    @Published private(set) var cadenciaSPM: Int?
    @Published private(set) var picoReciente: Double = 0
    @Published private(set) var impactosFuertes = 0
    @Published private(set) var pisadas: [Pisada] = []    // pisadas de la sesión
    @Published private(set) var ultimas: [String] = []
    @Published private(set) var listoParaComandos = false

    /// Se llama con cada paquete válido (línea cruda incluida). Lo usan la grabadora y el modo básquet.
    var alRecibir: (@MainActor (Telemetria, String) -> Void)?

    private var central: CBCentralManager!
    private var gateway: CBPeripheral?
    private var intento = 0          // invalida los temporizadores viejos de búsqueda/conexión
    private var chRX: CBCharacteristic?
    private var buffer = ""

    // Estado interno, a la velocidad de los datos
    private var crudo = Telemetria()
    /// Muestras con su tiempo para dibujar la pierna fluida (PiernaEnVivo). No afecta métricas.
    let historialPierna = HistorialPierna()
    private var suave = Telemetria()
    private var hayDatos = false
    private var ultimoPaquete = Date.distantPast
    private let alpha = 0.62
    private var cuentaVentana = 0
    private var inicioVentana = Date()
    private var picos: [(Date, Double)] = []
    private var ultimaZancada: (pasos: UInt32, ms: UInt32)?
    private var intervalos: [Double] = []
    private var picoDesdeUltimaPisada = 0.0
    private var pisadasInternas: [Pisada] = []
    private var muestrasZancada: [SIMD3<Double>] = []
    private(set) var ciclos: [Ciclo] = []
    private var ultimasInternas: [String] = []
    private var impactosInternos = 0

    override init() {
        super.init()
        central = CBCentralManager(delegate: self, queue: nil)
        Task { [weak self] in
            while true {
                try? await Task.sleep(nanoseconds: 33_000_000)
                self?.publicar()
            }
        }
    }

    // MARK: Conexión

    func buscar() {
        guard central.state == .poweredOn else { return }
        if estado == .conectado || estado == .conectando { return }
        estado = .buscando
        if let p = central.retrieveConnectedPeripherals(withServices: [Self.servicio]).first {
            conectar(p)
            return
        }
        central.scanForPeripherals(withServices: [Self.servicio], options: nil)
        // Si en 12 s no aparece, reinicia la búsqueda (a veces iOS se queda «sordo»).
        intento += 1
        let n = intento
        Task { [weak self] in
            try? await Task.sleep(nanoseconds: 12_000_000_000)
            guard let self, self.intento == n, self.estado == .buscando else { return }
            self.central.stopScan()
            self.estado = .iniciando
            self.buscar()
        }
    }

    /// Borra la conexión actual y vuelve a buscar desde cero (botón «Reintentar»).
    func reiniciar() {
        intento += 1
        central.stopScan()
        if let g = gateway { central.cancelPeripheralConnection(g) }
        gateway = nil
        listoParaComandos = false
        chRX = nil
        estado = .iniciando
        Task { [weak self] in
            try? await Task.sleep(nanoseconds: 600_000_000)
            self?.buscar()
        }
    }

    func desconectar() {
        if let g = gateway { central.cancelPeripheralConnection(g) }
    }

    private func conectar(_ p: CBPeripheral) {
        central.stopScan()
        gateway = p
        p.delegate = self
        estado = .conectando
        central.connect(p, options: nil)
        // iOS espera para siempre si el gateway no contesta: cortamos a los 8 s y volvemos a buscar.
        intento += 1
        let n = intento
        Task { [weak self] in
            try? await Task.sleep(nanoseconds: 8_000_000_000)
            guard let self, self.intento == n, self.estado == .conectando, self.gateway === p else { return }
            self.central.cancelPeripheralConnection(p)
            self.gateway = nil
            self.estado = .sinConexion("El gateway no respondió. Reintentando…")
            self.reintentar()
        }
    }

    private func reintentar() {
        listoParaComandos = false
        chRX = nil
        Task { [weak self] in
            try? await Task.sleep(nanoseconds: 1_500_000_000)
            self?.buscar()
        }
    }

    // MARK: Comandos (1 byte ASCII a RX)

    func comando(_ letra: String) {
        guard let p = gateway, let ch = chRX, let d = letra.data(using: .ascii) else { return }
        let tipo: CBCharacteristicWriteType =
            ch.properties.contains(.writeWithoutResponse) ? .withoutResponse : .withResponse
        p.writeValue(d, for: ch, type: tipo)
        guardarCruda("→ enviado \"\(letra)\"")
    }

    /// "c": recalibra giroscopios y fija 0° en N-Pose (~1.45 s en la S3).
    func calibrar() { comando("c") }
    func calibracionFuncional() { comando("f") }
    func tara() { comando("t") }

    /// Empieza una sesión limpia: contador de pasos a 0 y métricas de sesión vacías.
    func iniciarSesion() {
        comando("0")
        ultimaZancada = nil
        intervalos = []
        impactosInternos = 0
        picoDesdeUltimaPisada = 0
        pisadasInternas = []
        pisadas = []
        cadenciaSPM = nil
        muestrasZancada = []
        ciclos = []
    }

    // MARK: Datos

    private func procesar(_ data: Data) {
        guard let texto = String(data: data, encoding: .utf8) else { return }
        if texto.contains("\n") || texto.contains("\r") {
            buffer += texto
            while let fin = buffer.firstIndex(where: { $0 == "\n" || $0 == "\r" }) {
                let linea = String(buffer[..<fin])
                buffer = String(buffer[buffer.index(after: fin)...])
                if !linea.isEmpty { procesarLinea(linea) }
            }
        } else {
            procesarLinea(texto)
        }
    }

    private func procesarLinea(_ linea: String) {
        guardarCruda(linea)
        guard let n = Telemetria(linea: linea) else { return }
        alRecibir?(n, linea)
        cuentaVentana += 1
        let ahora = Date()
        ultimoPaquete = ahora

        picos.append((ahora, n.picoTibiaG))
        picos.removeAll { ahora.timeIntervalSince($0.0) > 2 }
        if n.picoTibiaG >= 3.0 { impactosInternos += 1 }
        picoDesdeUltimaPisada = max(picoDesdeUltimaPisada, n.picoTibiaG)

        muestrasZancada.append(SIMD3(n.cadera, n.rodilla, n.tobillo))
        if muestrasZancada.count > 200 { muestrasZancada.removeFirst(muestrasZancada.count - 200) }

        // Cada incremento de "steps" = 1 zancada del pie derecho = 2 pasos
        if let u = ultimaZancada, n.zancadas > u.pasos {
            let nuevas = Int(n.zancadas - u.pasos)
            var dtZancada: Double?
            if n.ms > u.ms {
                let dt = Double(n.ms - u.ms) / 1000 / Double(nuevas)
                if dt > 0.25 && dt < 3 {
                    dtZancada = dt
                    intervalos.append(dt)
                    if intervalos.count > 6 { intervalos.removeFirst() }
                }
            }
            for _ in 0..<min(nuevas, 4) {
                pisadasInternas.append(Pisada(id: pisadasInternas.count, picoG: picoDesdeUltimaPisada,
                                              rodillaContacto: n.rodilla, dt: dtZancada))
            }
            if nuevas == 1, let dt = dtZancada, (8...120).contains(muestrasZancada.count) {
                ciclos.append(Ciclo(puntos: Self.remuestrear(muestrasZancada, a: 40), corriendo: dt < 0.92))
            }
            muestrasZancada = [SIMD3(n.cadera, n.rodilla, n.tobillo)]
            picoDesdeUltimaPisada = 0
        }
        if ultimaZancada == nil || n.zancadas != ultimaZancada!.pasos {
            ultimaZancada = (n.zancadas, n.ms)
        }

        crudo = n
        historialPierna.agregar(ms: n.ms, cadera: n.cadera, rodilla: n.rodilla, tobillo: n.tobillo)
        if !hayDatos { suave = n; hayDatos = true }
    }

    static func remuestrear(_ m: [SIMD3<Double>], a n: Int) -> [SIMD3<Double>] {
        guard m.count > 1 else { return Array(repeating: m.first ?? .zero, count: n) }
        return (0..<n).map { i in
            let x = Double(i) / Double(n - 1) * Double(m.count - 1)
            let i0 = Int(x), i1 = min(i0 + 1, m.count - 1)
            let f = x - Double(i0)
            return m[i0] * (1 - f) + m[i1] * f
        }
    }

    private func suavizar(_ viejo: Double, _ nuevo: Double) -> Double {
        alpha * nuevo + (1 - alpha) * viejo
    }

    private func publicar() {
        let ahora = Date()
        recibiendo = ahora.timeIntervalSince(ultimoPaquete) < 1
        guard hayDatos else { return }
        suave.rodilla = suavizar(suave.rodilla, crudo.rodilla)
        suave.tobillo = suavizar(suave.tobillo, crudo.tobillo)
        suave.cadera = suavizar(suave.cadera, crudo.cadera)
        suave.pelvis = suavizar(suave.pelvis, crudo.pelvis)
        suave.tibia = suavizar(suave.tibia, crudo.tibia)
        suave.pie = suavizar(suave.pie, crudo.pie)
        suave.ms = crudo.ms
        suave.mask = recibiendo ? crudo.mask : 0
        suave.picoTibiaG = crudo.picoTibiaG
        suave.zancadas = crudo.zancadas
        suave.hz = crudo.hz
        t = suave

        let dt = ahora.timeIntervalSince(inicioVentana)
        if dt >= 1 {
            paquetesPorSeg = Double(cuentaVentana) / dt
            cuentaVentana = 0
            inicioVentana = ahora
        }
        picoReciente = picos.map { $0.1 }.max() ?? 0
        impactosFuertes = impactosInternos
        if intervalos.count >= 2 {
            let promedio = intervalos.reduce(0, +) / Double(intervalos.count)
            cadenciaSPM = Int((120 / promedio).rounded())
        } else {
            cadenciaSPM = nil
        }
        if pisadas.count != pisadasInternas.count { pisadas = pisadasInternas }
        ultimas = ultimasInternas
    }

    private func guardarCruda(_ s: String) {
        ultimasInternas.insert(s, at: 0)
        if ultimasInternas.count > 5 { ultimasInternas.removeLast() }
    }
}

extension BLEManager: @preconcurrency CBCentralManagerDelegate {
    func centralManagerDidUpdateState(_ c: CBCentralManager) {
        switch c.state {
        case .poweredOn: buscar()
        case .poweredOff: estado = .sinConexion("Enciende el Bluetooth")
        case .unauthorized: estado = .sinConexion("Falta el permiso de Bluetooth (Ajustes › KNTX)")
        case .unsupported: estado = .sinConexion("Este dispositivo no tiene Bluetooth LE")
        default: break
        }
    }

    func centralManager(_ c: CBCentralManager, didDiscover p: CBPeripheral,
                        advertisementData ad: [String: Any], rssi: NSNumber) {
        let nombre = (ad[CBAdvertisementDataLocalNameKey] as? String) ?? p.name ?? ""
        guard nombre.isEmpty || nombre == nombreGateway else { return }
        conectar(p)
    }

    func centralManager(_ c: CBCentralManager, didConnect p: CBPeripheral) {
        intento += 1
        estado = .conectado
        p.discoverServices([Self.servicio])
        // Conectado pero sin datos en 8 s → cortamos y reconectamos.
        let n = intento
        Task { [weak self] in
            try? await Task.sleep(nanoseconds: 8_000_000_000)
            guard let self, self.intento == n, self.estado == .conectado, !self.recibiendo else { return }
            self.central.cancelPeripheralConnection(p)
        }
    }

    func centralManager(_ c: CBCentralManager, didFailToConnect p: CBPeripheral, error: Error?) {
        estado = .sinConexion("No se pudo conectar. Reintentando…")
        reintentar()
    }

    func centralManager(_ c: CBCentralManager, didDisconnectPeripheral p: CBPeripheral, error: Error?) {
        estado = .sinConexion("Se perdió la conexión. Reintentando…")
        reintentar()
    }
}

extension BLEManager: @preconcurrency CBPeripheralDelegate {
    func peripheral(_ p: CBPeripheral, didDiscoverServices error: Error?) {
        for s in p.services ?? [] where s.uuid == Self.servicio {
            p.discoverCharacteristics([Self.tx, Self.rx], for: s)
        }
    }

    func peripheral(_ p: CBPeripheral, didDiscoverCharacteristicsFor s: CBService, error: Error?) {
        for ch in s.characteristics ?? [] {
            if ch.uuid == Self.tx { p.setNotifyValue(true, for: ch) }
            if ch.uuid == Self.rx { chRX = ch; listoParaComandos = true }
        }
    }

    func peripheral(_ p: CBPeripheral, didUpdateValueFor ch: CBCharacteristic, error: Error?) {
        if ch.uuid == Self.tx, let d = ch.value { procesar(d) }
    }
}
