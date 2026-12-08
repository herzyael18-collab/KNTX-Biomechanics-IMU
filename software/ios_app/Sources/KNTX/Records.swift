import SwiftUI

/// Un récord personal roto en una sesión.
struct RecordNuevo: Codable, Sendable, Hashable {
    var titulo: String      // «Carrera más larga»
    var valor: String       // «8.42»
    var unidad: String      // «km»
    var antes: String?      // valor del récord anterior, «7.10 km»
}

/// Compara una sesión contra todas las anteriores del mismo tipo.
/// Solo cuenta como récord si ya había al menos una sesión con qué comparar.
enum Records {
    static func nuevos(_ s: ResumenSesion, anteriores: [ResumenSesion]) -> [RecordNuevo] {
        let previas = anteriores.filter { $0.id != s.id && $0.esBasquet == s.esBasquet && $0.fecha < s.fecha }
        guard !previas.isEmpty, s.duracion > 60 else { return [] }
        var r: [RecordNuevo] = []

        if s.esBasquet {
            if let alto = s.basquet?.saltoMaxCm {
                let mejor = previas.compactMap { $0.basquet?.saltoMaxCm }.max()
                if let m = mejor, alto > m + 0.5 {
                    r.append(.init(titulo: "Salto más alto", valor: String(format: "%.0f", alto), unidad: "cm",
                                   antes: String(format: "%.0f cm", m)))
                }
            }
            let n = s.basquet?.saltos.count ?? 0
            if let m = previas.map({ $0.basquet?.saltos.count ?? 0 }).max(), n > m, m > 0 {
                r.append(.init(titulo: "Más saltos en una sesión", valor: "\(n)", unidad: "saltos", antes: "\(m)"))
            }
            return r
        }

        if s.distanciaM > 200, let m = previas.map(\.distanciaM).max(), m > 50, s.distanciaM > m + 10 {
            r.append(.init(titulo: "Carrera más larga", valor: String(format: "%.2f", s.distanciaM / 1000), unidad: "km",
                           antes: String(format: "%.2f km", m / 1000)))
        }
        if s.distanciaM >= 1000, let ritmo = s.ritmoSegPorKm,
           let m = previas.filter({ $0.distanciaM >= 1000 }).compactMap(\.ritmoSegPorKm).min(), ritmo < m - 1 {
            r.append(.init(titulo: "Mejor ritmo", valor: formatoRitmo(ritmo), unidad: "/km", antes: formatoRitmo(m) + " /km"))
        }
        if let t = s.tecnica?.total, let m = previas.compactMap({ $0.tecnica?.total }).max(), t > m {
            r.append(.init(titulo: "Mejor técnica", valor: "\(t)", unidad: "/100", antes: "\(m)"))
        }
        if let n = s.suavesDe20, let m = previas.compactMap(\.suavesDe20).max(), n > m {
            r.append(.init(titulo: "Pisadas más suaves", valor: "\(n)", unidad: "de 20", antes: "\(m) de 20"))
        }
        if r.isEmpty, let m = previas.map(\.duracion).max(), s.duracion > m + 30 {
            r.append(.init(titulo: "Más tiempo corriendo", valor: formatoTiempo(s.duracion), unidad: "", antes: formatoTiempo(m)))
        }
        return r
    }
}

// MARK: Vistas

/// Tarjeta «Nuevo récord» (revelado y detalle).
struct TarjetaRecords: View {
    let records: [RecordNuevo]
    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 8) {
                Image(systemName: "star.fill").font(.system(size: 13))
                Text(records.count == 1 ? "NUEVO RÉCORD" : "\(records.count) NUEVOS RÉCORDS")
                    .font(KX.mono(12, medio: true)).tracking(0.8)
            }
            ForEach(records, id: \.self) { r in
                HStack(alignment: .firstTextBaseline) {
                    Text(r.titulo).font(KX.texto(15, .medium))
                    Spacer()
                    Text(r.valor).font(KX.titulo(30, bold: true))
                    if !r.unidad.isEmpty { Text(r.unidad).font(KX.mono(11)) }
                }
                if let a = r.antes {
                    Text("Antes: \(a)").font(KX.mono(10)).opacity(0.75)
                }
            }
        }
        .foregroundStyle(KX.papel)
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(KX.petroleo)
    }
}

/// Plantilla para compartir el récord (historia 9:16).
struct TarjetaRecordCompartir: View {
    let s: ResumenSesion
    var body: some View {
        let recs = s.records ?? []
        let principal = recs.first
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 8) {
                LogoKNTX(color: KX.trazoFoto, punto: KX.papel, grueso: 2.2).frame(width: 34, height: 24)
                Text("KNTX").font(KX.titulo(22, bold: true)).tracking(3)
                Spacer()
                Text(s.fecha.formatted(.dateTime.day().month(.abbreviated).year().locale(.kntx)).uppercased())
                    .font(KX.mono(10)).foregroundStyle(KX.trazoFoto)
            }
            Spacer()
            HStack(spacing: 6) {
                Image(systemName: "star.fill").font(.system(size: 14))
                Text("NUEVO RÉCORD PERSONAL").font(KX.mono(12, medio: true)).tracking(1)
            }
            .foregroundStyle(KX.trazoFoto)
            Text(principal?.titulo.uppercased() ?? "").font(KX.titulo(30, bold: true)).padding(.top, 10)
            HStack(alignment: .firstTextBaseline, spacing: 6) {
                Text(principal?.valor ?? "").font(KX.titulo(118, bold: true)).lineLimit(1).minimumScaleFactor(0.5)
                Text(principal?.unidad ?? "").font(KX.titulo(30))
            }
            if let a = principal?.antes {
                Text("ANTES: \(a.uppercased())").font(KX.mono(11)).foregroundStyle(KX.trazoFoto)
            }
            if s.trazo != nil {
                MiniTrazo(s: s, color: KX.papel, grueso: 3)
                    .frame(height: 150).padding(.top, 26)
            }
            Spacer()
            if recs.count > 1 {
                VStack(alignment: .leading, spacing: 6) {
                    ForEach(recs.dropFirst(), id: \.self) { r in
                        HStack {
                            Text("★ " + r.titulo.uppercased()).font(KX.mono(10))
                            Spacer()
                            Text("\(r.valor) \(r.unidad)").font(KX.titulo(20, bold: true))
                        }
                    }
                }
                .padding(.top, 10)
                .overlay(alignment: .top) { Rectangle().fill(KX.papel.opacity(0.4)).frame(height: 1) }
            }
        }
        .foregroundStyle(KX.papel)
        .padding(24)
        .frame(width: 360, height: 640)
        .background(LinearGradient(colors: [Color(hex: 0x11566A), KX.petroleoOscuro], startPoint: .top, endPoint: .bottom))
    }
}
