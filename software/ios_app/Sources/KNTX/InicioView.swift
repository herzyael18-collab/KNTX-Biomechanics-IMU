import SwiftUI

/// Inicio: avisos de salud, un carrusel de estado (sensores · semana · cuerpo) y tus sesiones por día.
struct InicioView: View {
    @EnvironmentObject var sesiones: Sesiones
    @EnvironmentObject var ble: BLEManager
    var actividad: Actividad = .correr
    let correr: () -> Void
    @State private var checkin: ResumenSesion?
    @State private var alerta: EvaluacionSalud?
    @State private var compartiendo = false
    @State private var ruta = NavigationPath()

    private let enInicio = 8

    private var avisoVisible: EvaluacionSalud? {
        let ev = sesiones.salud
        guard ev.nivel > .ninguno else { return nil }
        if let p = sesiones.alertaPospuestaHasta, p > Date() { return nil }
        return ev
    }

    var body: some View {
        NavigationStack(path: $ruta) {
            VStack(spacing: 0) {
                EncabezadoPestana(titulo: "Inicio")
                ScrollView {
                    VStack(alignment: .leading, spacing: 22) {
                        if let s = sesiones.checkinPendiente {
                            TarjetaCheckin(s: s) { checkin = s }.aparecer(0)
                        }
                        if let ev = avisoVisible {
                            TarjetaAviso(ev: ev) { alerta = ev }.aparecer(1)
                        }
                        CarruselEstado(correr: correr, actividad: actividad).aparecer(2)

                        if sesiones.lista.isEmpty {
                            bienvenida.aparecer(3)
                        } else {
                            Etiqueta("Tus sesiones", color: KX.gris).padding(.top, 4)
                            ListaPorDia(sesiones: Array(sesiones.lista.prefix(enInicio)))
                            if sesiones.lista.count > enInicio {
                                NavigationLink(value: "historial") {
                                    HStack {
                                        Text("VER TODO EL HISTORIAL").font(KX.mono(13, medio: true))
                                        Spacer()
                                        Text("\(sesiones.lista.count)").font(KX.mono(12)).foregroundStyle(KX.gris)
                                        Image(systemName: "arrow.right").font(.system(size: 13, weight: .semibold))
                                    }
                                    .foregroundStyle(KX.tinta)
                                    .padding(.horizontal, 16).frame(height: 54)
                                    .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
                                }
                                .buttonStyle(Presionable())
                            }
                        }
                    }
                    .padding(20)
                    .padding(.bottom, 20)
                }
            }
            .background(KX.papel.ignoresSafeArea())
            .toolbar(.hidden, for: .navigationBar)
            .navigationDestination(for: UUID.self) { id in DetalleSesionView(id: id) }
            .navigationDestination(for: String.self) { _ in HistorialView() }
        }
        .onAppear {
            // Nivel 3: se muestra solo al abrir la app (salvo que lo hayas pospuesto)
            if let ev = avisoVisible, ev.nivel == .consulta { alerta = ev }
        }
        .fullScreenCover(item: $checkin) { s in
            CheckinView(sesion: s) {
                checkin = nil
                let ev = sesiones.salud
                if ev.nivel >= .dolor {
                    Task { @MainActor in
                        try? await Task.sleep(nanoseconds: 500_000_000)
                        alerta = ev
                    }
                }
            }
            .environmentObject(sesiones)
        }
        .fullScreenCover(isPresented: Binding(get: { alerta != nil }, set: { if !$0 { alerta = nil } })) {
            if let ev = alerta {
                AlertaSaludView(ev: ev, compartir: { compartiendo = true }) {
                    sesiones.alertaPospuestaHasta = Calendar.current.startOfDay(for: Date()).addingTimeInterval(86_400 + 5 * 3600)
                    alerta = nil
                }
                .fullScreenCover(isPresented: $compartiendo) {
                    SaludCompartirView { compartiendo = false }
                        .environmentObject(sesiones)
                }
            }
        }
    }

    private var bienvenida: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("La nueva forma de moverte.")
                .font(KX.titulo(40)).lineSpacing(-4)
            Text("Ponte tus sensores y sal a correr. Al terminar te mostramos tu trazo y qué mejorar.")
                .font(KX.texto(15)).foregroundStyle(KX.gris)
            BotonKX(titulo: actividad == .basquet ? "Empezar a jugar" : "Empezar a correr", estilo: .petroleo, accion: correr)
                .padding(.top, 6)
        }
    }
}

// MARK: Carrusel de estado (desliza)

struct CarruselEstado: View {
    @EnvironmentObject var ble: BLEManager
    @EnvironmentObject var sesiones: Sesiones
    let correr: () -> Void
    let actividad: Actividad
    @State private var pagina = 0
    @AppStorage("kntx.metaKmSemana") private var metaKm = 15.0

    var body: some View {
        VStack(spacing: 10) {
            TabView(selection: $pagina) {
                sensores.tag(0)
                semana.tag(1)
                cuerpo.tag(2)
            }
            .tabViewStyle(.page(indexDisplayMode: .never))
            .frame(height: 168)
            HStack(spacing: 6) {
                ForEach(0..<3, id: \.self) { i in
                    Capsule().fill(i == pagina ? KX.tinta : KX.tinta.opacity(0.2))
                        .frame(width: i == pagina ? 18 : 6, height: 6)
                }
            }
            .animation(.snappy, value: pagina)
        }
    }

    private func marco<C: View>(_ titulo: String, @ViewBuilder _ c: () -> C) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Etiqueta(titulo, color: KX.papel.opacity(0.7))
            c()
            Spacer(minLength: 0)
        }
        .padding(16)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(KX.petroleo)
        .foregroundStyle(KX.papel)
        .padding(.horizontal, 2)
    }

    // 1 · Sensores y batería
    private var sensores: some View {
        marco("Tus sensores") {
            HStack(alignment: .firstTextBaseline) {
                Text(ble.recibiendo ? "\(ble.t.sensoresActivos) de 4 listos" : ble.estado.texto)
                    .font(KX.titulo(26, bold: true)).lineLimit(1).minimumScaleFactor(0.6)
                Spacer()
            }
            HStack(spacing: 8) {
                ForEach(Sensor.allCases) { s in
                    let on = ble.recibiendo && ble.t.activo(s.rawValue)
                    VStack(alignment: .leading, spacing: 6) {
                        Rectangle().fill(on ? KX.trazoFoto : .clear)
                            .overlay(Rectangle().stroke(KX.trazoFoto, lineWidth: 1))
                            .frame(width: 14, height: 14)
                        Text(s.nombre.uppercased()).font(KX.mono(10))
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
            }
        }
    }

    // 2 · Esta semana
    private var semana: some View {
        let cal = Calendar.current
        let inicio = cal.dateInterval(of: .weekOfYear, for: Date())?.start ?? Date()
        let esta = sesiones.lista.filter { $0.fecha >= inicio }
        let km = esta.filter { !$0.esBasquet }.map(\.distanciaM).reduce(0, +) / 1000
        let pct = metaKm > 0 ? min(km / metaKm, 1) : 0
        return marco("Esta semana") {
            HStack(alignment: .firstTextBaseline, spacing: 6) {
                Text(String(format: "%.1f", km)).font(KX.titulo(44, bold: true))
                Text("de \(Int(metaKm)) km").font(KX.mono(12)).foregroundStyle(KX.trazoFoto)
                Spacer()
                Text("\(esta.count) SESIONES").font(KX.mono(10)).foregroundStyle(KX.trazoFoto)
            }
            GeometryReader { g in
                ZStack(alignment: .leading) {
                    Rectangle().fill(KX.papel.opacity(0.2))
                    Rectangle().fill(KX.trazoFoto).frame(width: g.size.width * pct)
                }
            }
            .frame(height: 6)
        }
    }

    // 3 · Tu cuerpo (salud)
    private var cuerpo: some View {
        let ev = sesiones.salud
        return marco("Tu cuerpo") {
            if ev.nivel == .ninguno {
                Text("Sin avisos").font(KX.titulo(30, bold: true))
                Text("Tu carga va estable. Sigue escuchando a tu cuerpo.").font(KX.texto(13))
                    .foregroundStyle(KX.papel.opacity(0.8))
            } else {
                Text(ev.nivel.nombre).font(KX.titulo(30, bold: true))
                Text(ev.motivos.first?.texto ?? "").font(KX.texto(13)).lineLimit(2)
                    .foregroundStyle(KX.papel.opacity(0.85))
            }
        }
    }
}

/// Pila de batería. Sin dato: rayita.
struct Bateria: View {
    let pct: Int?
    var body: some View {
        HStack(spacing: 4) {
            ZStack(alignment: .leading) {
                Rectangle().stroke(KX.trazoFoto, lineWidth: 1).frame(width: 22, height: 10)
                if let p = pct {
                    Rectangle().fill(p <= 15 ? KX.papel : KX.trazoFoto)
                        .frame(width: max(1, 20 * CGFloat(p) / 100), height: 8).padding(.leading, 1)
                }
            }
            Text(pct.map { "\($0)%" } ?? "—").font(KX.mono(10))
        }
    }
}
