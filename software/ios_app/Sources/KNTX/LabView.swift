import SwiftUI

// Ajustes › Laboratorio: pantalla técnica SOLO para pruebas (paquetes, Hz, ángulos, g).
// El atleta nunca ve esto en su flujo normal.
struct LabView: View {
    @EnvironmentObject var ble: BLEManager

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                encabezado
                conexion
                if ble.estado == .conectado {
                    sensores
                    angulos
                    impactoYPasos
                    comandos
                }
                if !ble.ultimas.isEmpty { paquetes }
            }
            .padding(20)
        }
        .background(KX.papel.ignoresSafeArea())
        .foregroundStyle(KX.tinta)
    }

    // MARK: Encabezado y conexión

    private var encabezado: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text("LABORATORIO").font(KX.titulo(40)).tracking(2)
            Text("PRUEBAS DE SENSORES · SOLO DESARROLLO")
                .font(KX.mono(11)).tracking(1.5)
                .foregroundStyle(KX.petroleo)
        }
    }

    private var conexion: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 10) {
                Circle()
                    .fill(ble.estado == .conectado ? KX.petroleo : KX.trazo.opacity(0.5))
                    .frame(width: 12, height: 12)
                Text(ble.estado.texto).font(.system(size: 17, weight: .semibold))
                Spacer()
                if ble.estado == .conectado {
                    Text(String(format: "%.0f paq/s", ble.paquetesPorSeg))
                        .font(KX.mono(12)).foregroundStyle(KX.petroleoOscuro)
                }
            }
            Text(ble.nombreGateway).font(KX.mono(12)).foregroundStyle(KX.tinta.opacity(0.6))
            botonPrincipal(ble.estado == .conectado ? "DESCONECTAR" : "BUSCAR GATEWAY") {
                if ble.estado == .conectado { ble.desconectar() } else { ble.buscar() }
            }
        }
        .padding(16)
        .background(KX.niebla.opacity(0.6))
        .overlay(alignment: .leading) { Rectangle().fill(KX.petroleo).frame(width: 4) }
    }

    // MARK: Sensores (máscara + Hz)

    private var sensores: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                etiqueta("SENSORES")
                Spacer()
                Text("\(Sensor.allCases.filter { ble.t.activo($0.rawValue) }.count)/4")
                    .font(KX.mono(12)).foregroundStyle(KX.petroleo)
            }
            HStack(spacing: 8) {
                ForEach(Sensor.allCases) { s in
                    let on = ble.t.activo(s.rawValue)
                    VStack(spacing: 4) {
                        Text(s.nombre.uppercased()).font(KX.mono(10))
                        Text(on ? "\(ble.t.hz[s.rawValue])" : "—").font(KX.titulo(22))
                        Text("Hz").font(KX.mono(9)).opacity(0.6)
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 10)
                    .background(on ? KX.petroleo : Color.clear)
                    .foregroundStyle(on ? KX.papel : KX.tinta.opacity(0.4))
                    .overlay(RoundedRectangle(cornerRadius: 4)
                        .stroke(on ? KX.petroleo : KX.tinta.opacity(0.2)))
                    .clipShape(RoundedRectangle(cornerRadius: 4))
                }
            }
        }
    }

    // MARK: Ángulos

    private var angulos: some View {
        VStack(alignment: .leading, spacing: 8) {
            etiqueta("ÁNGULOS")
            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
                dato("RODILLA", ble.t.rodilla, "°")
                dato("TOBILLO", ble.t.tobillo, "°")
                dato("CADERA", ble.t.cadera, "°")
                dato("PELVIS", ble.t.pelvis, "°")
                dato("TIBIA", ble.t.tibia, "°", chico: true)
                dato("PIE", ble.t.pie, "°", chico: true)
            }
        }
    }

    // MARK: Impacto y pasos

    private var impactoYPasos: some View {
        LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
            VStack(alignment: .leading, spacing: 4) {
                Text("IMPACTO TIBIA").font(KX.mono(10)).foregroundStyle(KX.petroleo)
                HStack(alignment: .firstTextBaseline, spacing: 3) {
                    Text(String(format: "%.2f", ble.picoReciente)).font(KX.titulo(32))
                    Text("g").font(KX.mono(12))
                }
                Text("≥ 3.0 g: \(ble.impactosFuertes)").font(KX.mono(10)).opacity(0.7)
            }
            .tarjeta()
            VStack(alignment: .leading, spacing: 4) {
                Text("ZANCADAS").font(KX.mono(10)).foregroundStyle(KX.petroleo)
                Text("\(ble.t.zancadas)").font(KX.titulo(32))
                Text(ble.cadenciaSPM.map { "\($0) pasos/min" } ?? "cadencia —")
                    .font(KX.mono(10)).opacity(0.7)
            }
            .tarjeta()
        }
    }

    // MARK: Comandos

    private var comandos: some View {
        VStack(alignment: .leading, spacing: 10) {
            etiqueta("CALIBRACIÓN")
            botonPrincipal("CALIBRAR (C)") { ble.calibrar() }
                .disabled(!ble.listoParaComandos)
            HStack(spacing: 8) {
                botonSecundario("TARA 0°") { ble.tara() }
                botonSecundario("FUNCIONAL 3D") { ble.calibracionFuncional() }
                botonSecundario("PASOS A 0") { ble.iniciarSesion() }
            }
            .disabled(!ble.listoParaComandos)
        }
    }

    // MARK: Paquetes crudos

    private var paquetes: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("ÚLTIMOS PAQUETES").font(KX.mono(11)).tracking(1.5).opacity(0.7)
            ForEach(Array(ble.ultimas.enumerated()), id: \.offset) { _, s in
                Text(s).font(KX.mono(10)).lineLimit(2)
            }
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(KX.tinta)
        .foregroundStyle(KX.trazoFoto)
    }

    // MARK: Piezas

    private func dato(_ nombre: String, _ valor: Double, _ unidad: String, chico: Bool = false) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(nombre).font(KX.mono(10)).foregroundStyle(KX.petroleo)
            HStack(alignment: .firstTextBaseline, spacing: 2) {
                Text(String(format: "%.1f", valor)).font(KX.titulo(chico ? 24 : 32))
                Text(unidad).font(KX.mono(12))
            }
        }
        .tarjeta()
    }

    private func etiqueta(_ s: String) -> some View {
        Text(s).font(KX.mono(11)).tracking(1.5).foregroundStyle(KX.tinta.opacity(0.6))
    }

    private func botonPrincipal(_ titulo: String, _ accion: @escaping () -> Void) -> some View {
        Button(action: accion) {
            Text(titulo)
                .font(KX.titulo(18)).tracking(1.5)
                .frame(maxWidth: .infinity)
                .padding(.vertical, 14)
                .background(KX.petroleo)
                .foregroundStyle(KX.papel)
                .clipShape(RoundedRectangle(cornerRadius: 4))
        }
    }

    private func botonSecundario(_ titulo: String, _ accion: @escaping () -> Void) -> some View {
        Button(action: accion) {
            Text(titulo)
                .font(KX.mono(11))
                .frame(maxWidth: .infinity)
                .padding(.vertical, 10)
                .foregroundStyle(KX.petroleo)
                .overlay(RoundedRectangle(cornerRadius: 4).stroke(KX.petroleo))
        }
    }
}

private extension View {
    func tarjeta() -> some View {
        self
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(12)
            .background(Color.white.opacity(0.6))
            .overlay(RoundedRectangle(cornerRadius: 4).stroke(KX.tinta.opacity(0.12)))
    }
}
