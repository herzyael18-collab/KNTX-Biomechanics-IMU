import SwiftUI
import UIKit

/// Flujo de una carrera:
/// sensores → «Párate derecho y quieto» (calibración automática) → «¡Empieza!» → en vivo → resumen.
struct CarreraFlujoView: View {
    @EnvironmentObject var ble: BLEManager
    @EnvironmentObject var ubicacion: Ubicacion
    @EnvironmentObject var coach: Coach
    @EnvironmentObject var sesiones: Sesiones
    var actividad: Actividad = .correr
    let cerrar: () -> Void

    enum Fase: Equatable { case sensores, quieto, calibrando, empieza, enVivo, resumen }
    @State private var fase: Fase = .sensores
    @State private var progreso: Double = 0
    @State private var reloj = Cronometro()
    @State private var resumen: ResumenSesion?
    @State private var dolores: [MarcaDolor] = []
    @State private var datosTrazo: DatosTrazo?
    @StateObject private var analizador = AnalizadorBasquet()
    @StateObject private var musica = Musica()
    @State private var grabadora = Grabadora()
    @State private var inicioSesion = Date()
    @State private var avisoCal: String?
    @State private var intentosCal = 0

    var body: some View {
        ZStack {
            KX.papel.ignoresSafeArea()
            switch fase {
            case .sensores: sensores
            case .quieto, .calibrando: quieto
            case .empieza: empieza
            case .enVivo:
                if actividad == .basquet {
                    BasquetEnVivoView(analizador: analizador, reloj: $reloj, terminar: terminar)
                } else {
                    EnVivoView(reloj: $reloj, dolores: $dolores, terminar: terminar)
                }
            case .resumen:
                if let r = resumen {
                    if actividad == .basquet {
                        BasquetInformeView(r: r, listo: cerrar)
                    } else {
                        RevelarTrazoView(r: r, datos: datosTrazo, listo: cerrar)
                    }
                }
            }
        }
        .onAppear {
            UIApplication.shared.isIdleTimerDisabled = true
            ubicacion.pedirPermiso()
            ble.buscar()
        }
        .onDisappear {
            UIApplication.shared.isIdleTimerDisabled = false
            AvisoEnCurso.quitar()
            ActividadEnVivo.shared.terminar()
            musica.detener()
            coach.terminar()
            ubicacion.detener()
            grabadora.detener()
            ble.alRecibir = nil
        }
    }

    // MARK: 1 · Sensores

    private var listos: Bool { ble.recibiendo && ble.t.sensoresActivos == 4 }

    private var sensores: some View {
        VStack(alignment: .leading, spacing: 0) {
            barraSuperior(izq: "PREPARACIÓN", der: "1 / 2")
            VStack(alignment: .leading, spacing: 8) {
                Text(listos ? "Tus sensores están listos" : "Enciende tus sensores")
                    .font(KX.titulo(40)).lineSpacing(-4)
                Text(listos
                     ? "Colócalos como en la imagen y ponte en tu punto de salida."
                     : "Buscamos los 4 sensores de tu pierna. Acércate el teléfono si tarda.")
                    .font(KX.texto(15)).foregroundStyle(KX.gris)
            }
            .padding(20)

            PiernaView(cadera: 0, rodilla: 0, tobillo: 0, sensores: true)
                .frame(height: 260)
                .padding(.horizontal, 40)

            HStack(spacing: 6) {
                ForEach(Sensor.allCases) { s in
                    let on = ble.recibiendo && ble.t.activo(s.rawValue)
                    VStack(spacing: 6) {
                        Rectangle()
                            .fill(on ? KX.petroleo : Color.clear)
                            .overlay(Rectangle().stroke(on ? KX.petroleo : KX.tinta.opacity(0.3)))
                            .frame(width: 14, height: 14)
                        Text(s.nombre.uppercased()).font(KX.mono(10))
                            .foregroundStyle(on ? KX.tinta : KX.gris)
                    }
                    .frame(maxWidth: .infinity)
                }
            }
            .padding(.horizontal, 20)
            .padding(.top, 16)

            if !ble.recibiendo {
                VStack(spacing: 10) {
                    Text(ble.estado.texto)
                        .font(KX.mono(12)).foregroundStyle(KX.gris)
                    Button { ble.reiniciar() } label: {
                        Text("REINTENTAR CONEXIÓN").font(KX.mono(12, medio: true))
                            .foregroundStyle(KX.petroleo)
                            .padding(.horizontal, 14).padding(.vertical, 8)
                            .overlay(Rectangle().stroke(KX.petroleo))
                    }
                }
                .frame(maxWidth: .infinity)
                .padding(.top, 14)
            }

            Spacer()
            HStack(spacing: 10) {
                BotonKX(titulo: "Cancelar", estilo: .linea, accion: cerrar)
                BotonKX(titulo: "Continuar", estilo: .petroleo) {
                    fase = .quieto
                    progreso = 0
                    coach.decir("Párate derecho y quieto.")
                }
                .disabled(!listos)
                .opacity(listos ? 1 : 0.35)
            }
            .padding(.horizontal, 20)
            .padding(.bottom, 26)
        }
    }

    // MARK: 2 · Párate derecho y quieto (calibración)

    private var quieto: some View {
        VStack(alignment: .leading, spacing: 0) {
            barraSuperior(izq: "CALIBRACIÓN", der: "2 / 2")
            VStack(alignment: .leading, spacing: 8) {
                Text("Párate derecho\ny quieto").font(KX.titulo(48)).lineSpacing(-6)
                if let a = avisoCal, fase == .quieto || intentosCal > 0 {
                    Text(a).font(KX.texto(15, .semibold)).foregroundStyle(KX.tinta)
                        .transition(.opacity.combined(with: .move(edge: .top)))
                } else {
                    Text(fase == .calibrando
                         ? "No te muevas. Estamos ajustando tus sensores."
                         : "Piernas rectas, peso en los dos pies, mirada al frente.")
                        .font(KX.texto(15)).foregroundStyle(KX.gris)
                }
            }
            .padding(20)

            PiernaView(cadera: 0, rodilla: 0, tobillo: 0, sensores: true)
                .frame(height: 280)
                .padding(.horizontal, 40)

            VStack(alignment: .leading, spacing: 8) {
                GeometryReader { g in
                    ZStack(alignment: .leading) {
                        Rectangle().fill(KX.tinta.opacity(0.1))
                        Rectangle().fill(KX.petroleo).frame(width: g.size.width * progreso)
                    }
                }
                .frame(height: 8)
                Text(fase == .calibrando ? "CALIBRANDO…" : "TOCA CUANDO ESTÉS EN POSICIÓN")
                    .font(KX.mono(11)).foregroundStyle(KX.gris)
            }
            .padding(.horizontal, 20)
            .padding(.top, 20)

            Spacer()
            if fase == .quieto {
                BotonKX(titulo: intentosCal > 0 ? "Calibrar así" : "Estoy listo", estilo: .petroleo, accion: calibrar)
                    .padding(.horizontal, 20)
                    .padding(.bottom, 26)
            }
        }
    }

    /// 2 s quieto → "c" → la S3 tarda ~1.45 s en fijar 0° → reiniciar pasos → ¡Empieza!
    /// Antes de mandar "c" revisamos 2 s que de verdad estés quieto; después, que la pierna quede en 0°.
    /// Si te moviste, se repite sola (hasta 3 veces); luego puedes calibrar sin la revisión.
    private func calibrar() {
        fase = .calibrando
        // Solo el primer intento revisa movimiento y señal; si algo falla, el siguiente pasa directo.
        // (Al recibir "c" el gateway pausa los datos ~1.5 s mientras calibra: eso NO es pérdida de señal.)
        let estricto = intentosCal == 0
        Task { @MainActor in
            let total = 3.8
            let paso = 0.05
            var t = 0.0
            var enviado = false
            var minR = Double.infinity, maxR = -Double.infinity
            var minC = Double.infinity, maxC = -Double.infinity
            var movio = false
            var sinDatos = false
            var sinDatosSeg = 0.0
            while t < total {
                try? await Task.sleep(nanoseconds: UInt64(paso * 1_000_000_000))
                t += paso
                progreso = min(t / total, 1)
                if estricto && !enviado {
                    sinDatosSeg = ble.recibiendo ? 0 : sinDatosSeg + paso
                    if sinDatosSeg > 1.2 { sinDatos = true; break }
                    if t < 2.0, ble.recibiendo {
                        let x = ble.t
                        minR = min(minR, x.rodilla); maxR = max(maxR, x.rodilla)
                        minC = min(minC, x.cadera); maxC = max(maxC, x.cadera)
                        if t > 0.5, maxR - minR > 12 || maxC - minC > 12 { movio = true; break }
                    }
                }
                if !enviado && t >= 2.0 {
                    enviado = true
                    ble.calibrar()
                }
            }
            if sinDatos || movio {
                intentosCal += 1
                Haptico.firme()
                progreso = 0
                fase = .quieto
                if sinDatos {
                    avisoCal = "No llegaron datos de los sensores. Toca «Calibrar así» para seguir de todos modos."
                    return
                }
                avisoCal = "Te moviste un poco. Una vez más: quieto 4 segundos."
                coach.decir("Te moviste. Otra vez.")
                try? await Task.sleep(nanoseconds: 1_400_000_000)
                if fase == .quieto { calibrar() }
                return
            }
            intentosCal = 0
            avisoCal = nil
            ble.iniciarSesion()
            UINotificationFeedbackGenerator().notificationOccurred(.success)
            fase = .empieza
            coach.decir("Calibrado. Empieza.")
            try? await Task.sleep(nanoseconds: 1_400_000_000)
            reloj = Cronometro()
            reloj.iniciar()
            inicioSesion = Date()
            grabadora.empezar(actividad: actividad.rawValue)
            let g = grabadora
            let a = analizador
            let esBasquet = actividad == .basquet
            ble.alRecibir = { n, linea in
                g.escribir(linea)
                if esBasquet { a.procesar(n) }
            }
            if esBasquet {
                analizador.grabadora = grabadora
                analizador.empezar()
            } else {
                ubicacion.iniciar()
                musica.empezar()
                coach.metaCadencia = sesiones.metaCadencia
                coach.empezar()
            }
            dolores = []
            fase = .enVivo
            if UserDefaults.standard.object(forKey: "kntx.avisoBloqueo") as? Bool ?? true {
                if !ActividadEnVivo.shared.empezar(tipo: actividad.rawValue, estado: estadoEnVivo()) {
                    AvisoEnCurso.pedirPermiso()
                }
            }
            actualizarAviso()
            // Cada 5 s: aviso en la pantalla de bloqueo. Cada 10 s: respaldo (si iOS cierra la app, no se pierde).
            var vuelta = 0
            while fase == .enVivo {
                try? await Task.sleep(nanoseconds: 5_000_000_000)
                guard fase == .enVivo else { break }
                actualizarAviso()
                vuelta += 1
                if vuelta % 2 == 0 { sesiones.guardarBorrador(armarResumen()) }
            }
        }
    }

    // MARK: 3 · ¡Empieza!

    private var empieza: some View {
        VStack(spacing: 10) {
            Spacer()
            Text("CALIBRADO").font(KX.mono(13)).foregroundStyle(KX.trazoFoto)
            Text("¡EMPIEZA!").font(KX.titulo(96, bold: true)).foregroundStyle(KX.papel)
            Spacer()
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(KX.petroleo.ignoresSafeArea())
    }

    // MARK: Terminar

    /// Estado para la Actividad en vivo.
    private func estadoEnVivo() -> CarreraAtributos.ContentState {
        let ultimas = ble.pisadas.suffix(20)
        let suaves: Int? = ultimas.count >= 10 ? Int((Double(ultimas.filter { !$0.fuerte }.count) / Double(ultimas.count) * 20).rounded()) : nil
        return CarreraAtributos.ContentState(
            inicio: Date().addingTimeInterval(-reloj.transcurrido),
            pausado: !reloj.enMarcha,
            transcurrido: reloj.transcurrido,
            km: ubicacion.distanciaM / 1000,
            ritmo: formatoRitmo(ubicacion.ritmoSegPorKm),
            cadencia: ble.cadenciaSPM,
            suaves: suaves,
            saltos: actividad == .basquet ? analizador.saltos.count : nil,
            saltoMax: actividad == .basquet ? analizador.saltos.map(\.alturaCm).max().map { Int($0.rounded()) } : nil)
    }

    private func actualizarAviso() {
        guard UserDefaults.standard.object(forKey: "kntx.avisoBloqueo") as? Bool ?? true else { return }
        if ActividadEnVivo.shared.activa {
            ActividadEnVivo.shared.actualizar(estadoEnVivo())
            return
        }
        let estado = reloj.enMarcha ? "" : " · En pausa"
        let tiempo = formatoTiempo(reloj.transcurrido)
        if actividad == .basquet {
            let saltos = analizador.saltos
            let maximo = saltos.map(\.alturaCm).max() ?? 0
            var cuerpo = "\(saltos.count) saltos · Reta \(analizador.reta)"
            if maximo > 0 { cuerpo += " · máx \(Int(maximo.rounded())) cm" }
            AvisoEnCurso.actualizar(titulo: "KNTX · Básquet \(tiempo)\(estado)", cuerpo: cuerpo)
        } else {
            let km = String(format: "%.2f km", ubicacion.distanciaM / 1000)
            var partes = [km, "\(formatoRitmo(ubicacion.ritmoSegPorKm)) /km"]
            if let c = ble.cadenciaSPM, c > 0 { partes.append("\(c) pasos/min") }
            let ultimas = ble.pisadas.suffix(20)
            if ultimas.count >= 10 {
                partes.append("\(ultimas.filter { !$0.fuerte }.count) de \(ultimas.count) suaves")
            }
            AvisoEnCurso.actualizar(titulo: "KNTX · Corriendo \(tiempo)\(estado)",
                                    cuerpo: partes.joined(separator: " · "))
        }
    }

    private func terminar() {
        AvisoEnCurso.quitar()
        ActividadEnVivo.shared.terminar()
        reloj.pausar()
        coach.terminar()
        ubicacion.detener()
        ble.alRecibir = nil
        grabadora.detener()
        musica.detener()
        var r = armarResumen()
        r.archivoDatos = grabadora.url?.lastPathComponent
        if actividad == .basquet {
            r.actividad = Actividad.basquet.rawValue
            r.basquet = analizador.terminar()
            r.distanciaM = 0
            r.tecnica = nil
            r.cadenciaMedia = nil
        } else {
            r.actividad = Actividad.correr.rawValue
            datosTrazo = DatosTrazo.preparar(ble.ciclos)
            if let d = datosTrazo {
                func c(_ p: [CGPoint]) -> [Coordenada] { p.map { Coordenada(lat: Double($0.x), lon: Double($0.y)) } }
                r.trazo = c(d.trazo)
                r.zancadasTrazo = d.zancadas.map(c)
                r.desdeTardias = d.desdeTardias
                r.cicloMedio = d.medio.map { [$0.x, $0.y, $0.z] }
            }
            r.momentoMusical = musica.momento(pisadas: ble.pisadas, historial: ubicacion.historial,
                                              meta: coach.metaCadencia, duracion: r.duracion)
            if let dolor = r.dolores?.max(by: { $0.intensidad < $1.intensidad }) {
                r.antesDelDolor = AntesDelDolor.calcular(dolor: dolor, pisadas: ble.pisadas, ciclos: ble.ciclos,
                                                         inicioSesion: inicioSesion,
                                                         previas: sesiones.lista.filter { !$0.esBasquet })
            }
        }
        sesiones.borrarBorrador()
        r.records = Records.nuevos(r, anteriores: sesiones.lista)
        if r.duracion > 30 { sesiones.guardar(r) }
        if let d = r.dolores?.max(by: { $0.intensidad < $1.intensidad }) {
            MotorSalud.programarCheckin(zona: d.zona, fecha: r.fecha)
        }
        resumen = r
        fase = .resumen
    }

    private func armarResumen() -> ResumenSesion {
        let p = ble.pisadas
        return ResumenSesion(fecha: Date(),
                             duracion: reloj.transcurrido,
                             distanciaM: ubicacion.distanciaM,
                             zancadas: Int(ble.t.zancadas),
                             cadenciaMedia: cadenciaMedia(),
                             pisadasSuaves: p.filter { !$0.fuerte }.count,
                             pisadasTotales: p.count,
                             ruta: ubicacion.segmentos
                                .map { $0.map { Coordenada(lat: $0.latitude, lon: $0.longitude) } }
                                .filter { !$0.isEmpty },
                             dolores: dolores.isEmpty ? nil : dolores,
                             tecnica: Tecnica.evaluar(p, metaCadencia: coach.metaCadencia))
    }

    private func cadenciaMedia() -> Int? {
        let min = reloj.transcurrido / 60
        guard min > 0.5, ble.t.zancadas > 4 else { return nil }
        return Int((Double(ble.t.zancadas) * 2 / min).rounded())
    }

    private func barraSuperior(izq: String, der: String) -> some View {
        HStack {
            Text(izq)
            Spacer()
            Text(der)
        }
        .font(KX.mono(12)).tracking(0.5)
        .padding(.horizontal, 20)
        .frame(height: 48)
        .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }
    }
}

enum Actividad: String, CaseIterable, Identifiable {
    case correr, basquet
    var id: String { rawValue }
    var nombre: String { self == .correr ? "Correr" : "Básquet" }
}

/// Cronómetro con pausa.
struct Cronometro {
    private var acumulado: TimeInterval = 0
    private var desde: Date?

    var enMarcha: Bool { desde != nil }
    var transcurrido: TimeInterval {
        acumulado + (desde.map { Date().timeIntervalSince($0) } ?? 0)
    }

    mutating func iniciar() { if desde == nil { desde = Date() } }
    mutating func pausar() {
        if let d = desde { acumulado += Date().timeIntervalSince(d) }
        desde = nil
    }
}
