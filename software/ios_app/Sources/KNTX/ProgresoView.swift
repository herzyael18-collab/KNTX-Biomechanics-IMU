import SwiftUI
import Charts

/// Progreso: tendencias con tus propias sesiones (nunca contra otros).
/// Cada punto es una sesión; las semanas se separan con franjas para no confundir dónde empieza cada una.
struct ProgresoView: View {
    @EnvironmentObject var sesiones: Sesiones
    @AppStorage("kntx.metaKmSemana") private var metaKm = 15.0
    enum Vista: String, CaseIterable { case correr = "Correr", basquet = "Básquet" }
    @State private var vista = Vista.correr

    private var carreras: [ResumenSesion] { sesiones.lista.filter { !$0.esBasquet }.reversed() }
    private var partidos: [ResumenSesion] { sesiones.lista.filter(\.esBasquet).reversed() }

    struct Semana: Identifiable { let id: Date; let km: Double; let n: Int }
    private var semanas: [Semana] {
        let cal = Calendar.current
        let actual = cal.dateInterval(of: .weekOfYear, for: Date())?.start ?? cal.startOfDay(for: Date())
        return (0..<8).reversed().map { i in
            let inicio = cal.date(byAdding: .weekOfYear, value: -i, to: actual)!
            let fin = cal.date(byAdding: .day, value: 7, to: inicio)!
            let l = sesiones.lista.filter { !$0.esBasquet && $0.fecha >= inicio && $0.fecha < fin }
            return Semana(id: inicio, km: l.map(\.distanciaM).reduce(0, +) / 1000, n: l.count)
        }
    }

    var body: some View {
        VStack(spacing: 0) {
            EncabezadoPestana(titulo: "Progreso")
            HStack(spacing: 6) {
                ForEach(Vista.allCases, id: \.self) { v in
                    Chip(texto: v.rawValue, activo: vista == v) { withAnimation(.snappy) { vista = v } }
                }
                Spacer()
            }
            .padding(.horizontal, 20).padding(.top, 14)
            ScrollView {
                VStack(alignment: .leading, spacing: 30) {
                    if vista == .correr { correr } else { basquet }
                }
                .padding(20)
                .padding(.bottom, 20)
                .id(vista)
                .transition(.opacity)
            }
        }
    }

    // MARK: Correr

    @ViewBuilder private var correr: some View {
        if carreras.isEmpty {
            Text("Tus tendencias de técnica, impacto y cadencia aparecen aquí cuando tengas algunas carreras.")
                .font(KX.texto(15)).foregroundStyle(KX.gris)
        }
        comparacion.aparecer(0)

        bloque("Kilómetros por semana", nota: "La línea punteada es tu meta (\(Int(metaKm)) km). Subir más de 30 % de una semana a otra activa un aviso de atención.") {
            graficaSemanas
        }
        .aparecer(1)

        let conTecnica = carreras.filter { $0.tecnica != nil }
        if !conTecnica.isEmpty {
            bloque("Técnica", nota: "0–100 · pisada suave, rodilla al aterrizar, cadencia y constancia. Cada punto es una carrera.") {
                serie(conTecnica.map { Punto(fecha: $0.fecha, valor: Double($0.tecnica!.total)) }, rango: 0...100)
            }
            .aparecer(2)
        }
        let conSuaves = carreras.filter { $0.suavesDe20 != nil }
        if !conSuaves.isEmpty {
            bloque("Pisadas suaves (de cada 20)", nota: nil) {
                serie(conSuaves.map { Punto(fecha: $0.fecha, valor: Double($0.suavesDe20!)) }, rango: 0...20)
            }
            .aparecer(3)
        }
        let conCadencia = carreras.filter { ($0.cadenciaMedia ?? 0) >= 130 }
        if !conCadencia.isEmpty {
            bloque("Cadencia", nota: "Tu meta actual: \(sesiones.metaCadencia) pasos/min.") {
                serie(conCadencia.map { Punto(fecha: $0.fecha, valor: Double($0.cadenciaMedia!)) }, rango: 130...200,
                      meta: Double(sesiones.metaCadencia))
            }
            .aparecer(4)
        }
    }

    private var graficaSemanas: some View {
        let ultima = semanas.last?.id
        return Chart {
            ForEach(semanas) { s in
                BarMark(x: .value("Semana", s.id, unit: .weekOfYear), y: .value("km", s.km))
                    .foregroundStyle(s.id == ultima ? KX.petroleo : KX.trazo)
            }
            RuleMark(y: .value("Meta", metaKm))
                .foregroundStyle(KX.tinta.opacity(0.45))
                .lineStyle(StrokeStyle(lineWidth: 1, dash: [4, 3]))
        }
        .chartXAxis { AxisMarks(values: .stride(by: .weekOfYear)) { _ in
            AxisValueLabel(format: .dateTime.day().month(.abbreviated).locale(.kntx)) } }
        .frame(height: 170)
    }

    /// Esta semana contra la pasada.
    private var comparacion: some View {
        let s = semanas
        let esta = s.last
        let pasada: Semana? = s.count > 1 ? s[s.count - 2] : nil
        return HStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 4) {
                Etiqueta("Esta semana", color: KX.papel.opacity(0.7))
                HStack(alignment: .firstTextBaseline, spacing: 4) {
                    Text(String(format: "%.1f", esta?.km ?? 0)).font(KX.titulo(44, bold: true))
                    Text("km").font(KX.mono(12))
                }
                Text("\(esta?.n ?? 0) CARRERAS").font(KX.mono(11)).foregroundStyle(KX.trazoFoto)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            Rectangle().fill(KX.papel.opacity(0.25)).frame(width: 1).padding(.vertical, 4)
            VStack(alignment: .leading, spacing: 4) {
                Etiqueta("La pasada", color: KX.papel.opacity(0.7))
                HStack(alignment: .firstTextBaseline, spacing: 4) {
                    Text(String(format: "%.1f", pasada?.km ?? 0)).font(KX.titulo(44, bold: true))
                    Text("km").font(KX.mono(12))
                }
                Text(cambio(esta?.km ?? 0, pasada?.km ?? 0)).font(KX.mono(11)).foregroundStyle(KX.trazoFoto)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.leading, 16)
        }
        .padding(16)
        .foregroundStyle(KX.papel)
        .background(KX.petroleo)
    }

    private func cambio(_ a: Double, _ b: Double) -> String {
        guard b > 0.1 else { return "SIN SEMANA PARA COMPARAR" }
        let p = Int(((a - b) / b * 100).rounded())
        return p >= 0 ? "ESTA VA +\(p) %" : "ESTA VA \(p) %"
    }

    // MARK: Básquet

    @ViewBuilder private var basquet: some View {
        if partidos.isEmpty {
            Text("Juega con tus sensores en modo Básquet para ver aquí tus saltos y tu cansancio por reta.")
                .font(KX.texto(15)).foregroundStyle(KX.gris)
        }
        let conSaltos = partidos.compactMap { p in p.basquet?.saltoMaxCm.map { Punto(fecha: p.fecha, valor: $0) } }
        if !conSaltos.isEmpty {
            bloque("Salto más alto (cm)", nota: "Cada punto es una sesión.") {
                serie(conSaltos, rango: 0...max(80, (conSaltos.map(\.valor).max() ?? 0) + 10))
            }
            .aparecer(0)
        }
        let media = partidos.compactMap { p in p.basquet?.alturaMediaCm.map { Punto(fecha: p.fecha, valor: $0) } }
        if !media.isEmpty {
            bloque("Altura media de salto (cm)", nota: nil) {
                serie(media, rango: 0...max(60, (media.map(\.valor).max() ?? 0) + 10))
            }
            .aparecer(1)
        }
        let cansancio = partidos.compactMap { p in p.basquet?.cambioSaltoPct.map { Punto(fecha: p.fecha, valor: $0) } }
        if !cansancio.isEmpty {
            bloque("Cansancio: cambio del salto de la primera a la última reta (%)",
                   nota: "Abajo de −8 % tu salto bajó de forma clara al final.") {
                serie(cansancio, rango: -40...20, meta: -8)
            }
            .aparecer(2)
        }
    }

    // MARK: Piezas

    struct Punto { let fecha: Date; let valor: Double }

    private func bloque<C: View>(_ t: String, nota: String?, @ViewBuilder _ c: () -> C) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Rectangle().fill(KX.tinta).frame(height: 2)
            Etiqueta(t, color: KX.petroleo)
            c()
            if let n = nota { Text(n).font(KX.texto(12)).foregroundStyle(KX.gris) }
        }
    }

    struct Franja: Identifiable { let id: Date; let fin: Date }

    /// Serie por sesión con franjas alternas por semana: se ve dónde empieza y termina cada una.
    private func serie(_ datos: [Punto], rango: ClosedRange<Double>, meta: Double? = nil) -> some View {
        let cal = Calendar.current
        let inicios = Set(datos.map { cal.dateInterval(of: .weekOfYear, for: $0.fecha)?.start ?? $0.fecha }).sorted()
        let franjas = inicios.enumerated().filter { $0.offset % 2 == 0 }
            .map { Franja(id: $0.element, fin: cal.date(byAdding: .day, value: 7, to: $0.element)!) }
        let ultimo = datos.count - 1
        return Chart {
            ForEach(franjas) { f in
                RectangleMark(xStart: .value("Inicio", f.id), xEnd: .value("Fin", f.fin))
                    .foregroundStyle(KX.niebla.opacity(0.45))
            }
            ForEach(datos.indices, id: \.self) { i in
                LineMark(x: .value("Fecha", datos[i].fecha), y: .value("Valor", datos[i].valor))
                    .foregroundStyle(KX.petroleo)
                    .lineStyle(StrokeStyle(lineWidth: 2))
                PointMark(x: .value("Fecha", datos[i].fecha), y: .value("Valor", datos[i].valor))
                    .foregroundStyle(i == ultimo ? KX.tinta : KX.petroleo)
                    .symbolSize(i == ultimo ? 70 : 34)
            }
            if let m = meta {
                RuleMark(y: .value("Meta", m))
                    .foregroundStyle(KX.tinta.opacity(0.4))
                    .lineStyle(StrokeStyle(lineWidth: 1, dash: [4, 3]))
            }
        }
        .chartYScale(domain: rango)
        .chartXAxis { AxisMarks(values: .stride(by: .weekOfYear)) { _ in
            AxisGridLine()
            AxisValueLabel(format: .dateTime.day().month(.abbreviated).locale(.kntx)) } }
        .frame(height: 160)
    }
}
