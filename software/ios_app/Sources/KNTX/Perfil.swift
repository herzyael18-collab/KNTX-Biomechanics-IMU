import SwiftUI
import PhotosUI
import UniformTypeIdentifiers

// MARK: Foto de perfil

enum FotoPerfil {
    nonisolated(unsafe) static let url = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
        .appendingPathComponent("perfil.jpg")
    static func cargar() -> UIImage? { UIImage(contentsOfFile: url.path) }
    static func guardar(_ d: Data) {
        guard let img = UIImage(data: d) else { return }
        let lado: CGFloat = 600
        let s = lado / min(img.size.width, img.size.height)
        let tam = CGSize(width: img.size.width * s, height: img.size.height * s)
        let r = UIGraphicsImageRenderer(size: CGSize(width: lado, height: lado))
        let cuadrada = r.image { _ in
            img.draw(in: CGRect(x: (lado - tam.width) / 2, y: (lado - tam.height) / 2, width: tam.width, height: tam.height))
        }
        try? cuadrada.jpegData(compressionQuality: 0.85)?.write(to: url)
    }
}

struct Avatar: View {
    let nombre: String
    var foto: UIImage?
    var lado: CGFloat = 72
    var body: some View {
        ZStack {
            if let f = foto {
                Image(uiImage: f).resizable().scaledToFill()
            } else {
                Rectangle().fill(KX.petroleo)
                Text(iniciales).font(KX.titulo(lado * 0.42, bold: true)).foregroundStyle(KX.papel)
            }
        }
        .frame(width: lado, height: lado)
        .clipShape(Rectangle())
        .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
    }
    private var iniciales: String {
        let p = nombre.split(separator: " ").prefix(2).compactMap(\.first)
        return p.isEmpty ? "K" : String(p).uppercased()
    }
}

// MARK: Perfil

struct PerfilView: View {
    @EnvironmentObject var sesiones: Sesiones
    @EnvironmentObject var ble: BLEManager
    @AppStorage("kntx.nombre") private var nombre = ""
    @State private var foto = FotoPerfil.cargar()
    @State private var ruta = NavigationPath()
    @State private var compartirSalud = false

    enum Pagina: String, Hashable {
        case datos, metas, records, galeria, historial, mes, sensores, coach, avisos, apariencia, molestias, respaldo, lab
    }

    private var corridas: [ResumenSesion] { sesiones.lista.filter { !$0.esBasquet } }

    var body: some View {
        NavigationStack(path: $ruta) {
            VStack(spacing: 0) {
                EncabezadoPestana(titulo: "Perfil")
                ScrollView {
                    VStack(alignment: .leading, spacing: 28) {
                        cabecera.aparecer(0)
                        seccion("Tú", 1) {
                            fila("Mis datos", detalle: nombre.isEmpty ? "COMPLETA TU PERFIL" : nil, .datos)
                            fila("Mis metas", detalle: metasTexto, .metas)
                        }
                        seccion("Tu historia", 2) {
                            fila("Récords", .records)
                            fila("Galería de trazos", detalle: "\(corridas.filter { $0.trazo != nil }.count)", .galeria)
                            fila("Historial", detalle: "\(sesiones.lista.count)", .historial)
                            fila("Compartir mi mes", detalle: "HISTORIA", .mes)
                        }
                        seccion("Equipo", 3) {
                            fila("Mis sensores", detalle: ble.recibiendo ? "\(ble.t.sensoresActivos)/4 LISTOS" : "SIN CONEXIÓN", .sensores)
                        }
                        seccion("Ajustes", 4) {
                            fila("Coach: voz y metrónomo", .coach)
                            fila("Avisos y check-in", .avisos)
                            fila("Apariencia", detalle: (Apariencia(rawValue: apariencia) ?? .claro).nombre.uppercased(), .apariencia)
                        }
                        seccion("Salud", 5) {
                            Button { compartirSalud = true } label: {
                                filaContenido("Compartir con mi fisio o médico", detalle: "PDF")
                            }
                            .buttonStyle(Presionable(escala: 0.99))
                            fila("Historial de molestias", .molestias)
                        }
                        seccion("Datos", 6) {
                            fila("Respaldo y archivos", .respaldo)
                            fila("Laboratorio", detalle: "PRUEBAS DE SENSORES", .lab)
                        }
                        pie
                    }
                    .padding(20)
                    .padding(.bottom, 20)
                }
            }
            .background(KX.papel.ignoresSafeArea())
            .toolbar(.hidden, for: .navigationBar)
            .navigationDestination(for: Pagina.self) { p in destino(p) }
            .navigationDestination(for: UUID.self) { id in DetalleSesionView(id: id) }
            .navigationDestination(for: String.self) { _ in HistorialView() }
        }
        .onAppear { foto = FotoPerfil.cargar() }
        .fullScreenCover(isPresented: $compartirSalud) {
            SaludCompartirView { compartirSalud = false }
                .environmentObject(sesiones)
        }
    }

    @AppStorage("kntx.metaKmSemana") private var metaKm = 15.0
    @AppStorage("kntx.apariencia") private var apariencia = Apariencia.claro.rawValue
    private var metasTexto: String { "\(Int(metaKm)) KM/SEM · \(sesiones.metaCadencia) P/MIN" }

    private var cabecera: some View {
        let km = corridas.map(\.distanciaM).reduce(0, +) / 1000
        let horas = sesiones.lista.map(\.duracion).reduce(0, +) / 3600
        let desde = sesiones.lista.last?.fecha
        return VStack(alignment: .leading, spacing: 16) {
            NavigationLink(value: Pagina.datos) {
                HStack(spacing: 14) {
                    Avatar(nombre: nombre, foto: foto)
                    VStack(alignment: .leading, spacing: 4) {
                        Text(nombre.isEmpty ? "Tu nombre" : nombre).font(KX.titulo(30, bold: true))
                            .foregroundStyle(nombre.isEmpty ? KX.gris : KX.tinta)
                        if let d = desde {
                            Text("EN KNTX DESDE \(d.formatted(.dateTime.month(.wide).year().locale(.kntx)).uppercased())")
                                .font(KX.mono(10)).foregroundStyle(KX.gris)
                        }
                    }
                    Spacer()
                    Image(systemName: "chevron.right").font(.system(size: 13)).foregroundStyle(KX.gris)
                }
            }
            .buttonStyle(Presionable(escala: 0.99))
            .foregroundStyle(KX.tinta)

            HStack(spacing: 0) {
                total("Sesiones", "\(sesiones.lista.count)")
                total("Km", String(format: "%.0f", km))
                total("Horas", String(format: "%.0f", horas))
            }
            .padding(.vertical, 12)
            .overlay(alignment: .top) { Rectangle().fill(KX.tinta).frame(height: 1) }
            .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }
        }
    }

    private func total(_ t: String, _ v: String) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Etiqueta(t, color: KX.gris)
            Text(v).font(KX.titulo(34, bold: true))
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private func seccion<C: View>(_ t: String, _ i: Int, @ViewBuilder _ c: () -> C) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            Etiqueta(t, color: KX.petroleo).padding(.bottom, 4)
            c()
        }
        .aparecer(i)
    }

    private func fila(_ t: String, detalle: String? = nil, _ p: Pagina) -> some View {
        NavigationLink(value: p) { filaContenido(t, detalle: detalle) }
            .buttonStyle(Presionable(escala: 0.99))
    }

    private func filaContenido(_ t: String, detalle: String?) -> some View {
        HStack {
            Text(t).font(KX.texto(16, .medium))
            Spacer()
            if let d = detalle { Text(d).font(KX.mono(10)).foregroundStyle(KX.gris) }
            Image(systemName: "chevron.right").font(.system(size: 13))
        }
        .foregroundStyle(KX.tinta)
        .padding(.vertical, 14)
        .contentShape(Rectangle())
        .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta.opacity(0.15)).frame(height: 1) }
    }

    private var pie: some View {
        HStack(spacing: 8) {
            LogoKNTX(color: KX.gris, punto: KX.gris, grueso: 1.3).frame(width: 20, height: 14)
            Text("KNTX · FASE 2").font(KX.mono(10)).foregroundStyle(KX.gris)
        }
        .frame(maxWidth: .infinity)
        .padding(.top, 8)
    }

    @ViewBuilder private func destino(_ p: Pagina) -> some View {
        switch p {
        case .datos: MisDatosView(foto: $foto)
        case .metas: MetasView()
        case .records: RecordsView()
        case .galeria: GaleriaTrazosView()
        case .historial: HistorialView()
        case .mes: ResumenMesView()
        case .sensores: MisSensoresView()
        case .coach: AjustesCoachView()
        case .avisos: AjustesAvisosView()
        case .apariencia: AjustesAparienciaView()
        case .molestias: MolestiasView()
        case .respaldo: RespaldoView()
        case .lab: LabView().toolbar(.visible, for: .navigationBar)
        }
    }
}

/// Plantilla de pantalla secundaria del perfil.
struct PaginaPerfil<C: View>: View {
    let titulo: String
    @ViewBuilder var contenido: () -> C
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        VStack(spacing: 0) {
            BarraVolver(titulo: titulo, volver: { dismiss() })
            ScrollView {
                VStack(alignment: .leading, spacing: 22) { contenido() }
                    .padding(20)
                    .padding(.bottom, 20)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
        }
        .background(KX.papel.ignoresSafeArea())
        .toolbar(.hidden, for: .navigationBar)
    }
}

private func nota(_ t: String) -> some View {
    Text(t).font(KX.texto(13)).foregroundStyle(KX.gris).fixedSize(horizontal: false, vertical: true)
}

private struct FilaAjuste<C: View>: View {
    let titulo: String
    var detalle: String? = nil
    @ViewBuilder var control: () -> C
    var body: some View {
        HStack(spacing: 12) {
            VStack(alignment: .leading, spacing: 3) {
                Text(titulo).font(KX.texto(16, .medium))
                if let d = detalle { Text(d).font(KX.texto(12)).foregroundStyle(KX.gris) }
            }
            Spacer()
            control()
        }
        .padding(.vertical, 12)
        .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta.opacity(0.15)).frame(height: 1) }
    }
}

// MARK: Mis datos

struct MisDatosView: View {
    @Binding var foto: UIImage?
    @AppStorage("kntx.nombre") private var nombre = ""
    @AppStorage("kntx.pierna") private var pierna = "Derecha"
    @AppStorage("kntx.estatura") private var estatura = 170.0
    @AppStorage("kntx.peso") private var peso = 70.0
    @State private var elegida: PhotosPickerItem?

    var body: some View {
        PaginaPerfil(titulo: "Mis datos") {
            HStack(spacing: 16) {
                Avatar(nombre: nombre, foto: foto, lado: 96)
                PhotosPicker(selection: $elegida, matching: .images) {
                    Text(foto == nil ? "ELEGIR FOTO" : "CAMBIAR FOTO").font(KX.mono(12, medio: true))
                        .foregroundStyle(KX.petroleo)
                        .padding(.horizontal, 14).frame(height: 36)
                        .overlay(Rectangle().stroke(KX.petroleo))
                }
            }
            .onChange(of: elegida) { _, nuevo in
                guard let nuevo else { return }
                Task {
                    if let d = try? await nuevo.loadTransferable(type: Data.self) {
                        FotoPerfil.guardar(d)
                        withAnimation { foto = FotoPerfil.cargar() }
                    }
                }
            }

            VStack(alignment: .leading, spacing: 6) {
                Etiqueta("Nombre", color: KX.gris)
                TextField("¿Cómo te llamas?", text: $nombre)
                    .font(KX.titulo(28))
                    .textInputAutocapitalization(.words)
                    .padding(.vertical, 6)
                    .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta).frame(height: 1) }
            }

            VStack(alignment: .leading, spacing: 0) {
                FilaAjuste(titulo: "Pierna con sensores", detalle: "Hoy los sensores van en la derecha.") {
                    Picker("", selection: $pierna) {
                        Text("Derecha").tag("Derecha")
                        Text("Izquierda").tag("Izquierda")
                    }
                    .pickerStyle(.segmented).frame(width: 170)
                }
                FilaAjuste(titulo: "Estatura", detalle: "\(Int(estatura)) cm") {
                    Stepper("", value: $estatura, in: 120...220, step: 1).labelsHidden()
                }
                FilaAjuste(titulo: "Peso", detalle: "\(Int(peso)) kg") {
                    Stepper("", value: $peso, in: 30...160, step: 1).labelsHidden()
                }
            }
            nota("Tus datos se quedan en tu iPhone. Estatura y peso son opcionales: sirven para afinar cálculos de carga más adelante.")
        }
    }
}

// MARK: Metas

struct MetasView: View {
    @EnvironmentObject var sesiones: Sesiones
    @EnvironmentObject var coach: Coach
    @AppStorage("kntx.metaKmSemana") private var metaKm = 15.0
    @AppStorage("kntx.cadenciaManual") private var cadenciaManual = 0

    var body: some View {
        PaginaPerfil(titulo: "Mis metas") {
            VStack(alignment: .leading, spacing: 0) {
                FilaAjuste(titulo: "Kilómetros por semana", detalle: "\(Int(metaKm)) km") {
                    Stepper("", value: $metaKm, in: 5...150, step: 5).labelsHidden()
                }
                FilaAjuste(titulo: "Cadencia automática", detalle: detail(cadenciaManual == 0)) {
                    Toggle("", isOn: Binding(get: { cadenciaManual == 0 },
                                             set: { cadenciaManual = $0 ? 0 : sesiones.metaCadenciaAuto }))
                        .labelsHidden().tint(KX.petroleo)
                }
                if cadenciaManual != 0 {
                    FilaAjuste(titulo: "Cadencia meta", detalle: "\(cadenciaManual) pasos/min") {
                        Stepper("", value: $cadenciaManual, in: 150...195, step: 1).labelsHidden()
                    }
                    .transition(.opacity)
                }
            }
            .animation(.snappy, value: cadenciaManual == 0)
            .onChange(of: cadenciaManual) { _, _ in coach.metaCadencia = sesiones.metaCadencia }
            nota("La meta automática es tu cadencia habitual + 5 %: un aumento pequeño que reduce la carga en rodilla y cadera (Heiderscheit 2011). El metrónomo marca esta meta.")
            nota("Subir más de 30 % los kilómetros de una semana a otra activa un aviso de atención, sin importar tu meta.")
        }
    }

    private func detail(_ auto: Bool) -> String {
        auto ? "Ahora: \(sesiones.metaCadenciaAuto) pasos/min" : "Desactivada: tú eliges"
    }
}

// MARK: Récords

struct RecordsView: View {
    @EnvironmentObject var sesiones: Sesiones

    struct Record: Identifiable {
        let id = UUID()
        let titulo: String
        let valor: String
        let unidad: String
        let sesion: ResumenSesion
    }

    private var records: [Record] {
        let c = sesiones.lista.filter { !$0.esBasquet }
        let b = sesiones.lista.filter(\.esBasquet)
        var r: [Record] = []
        if let s = c.max(by: { $0.distanciaM < $1.distanciaM }), s.distanciaM > 50 {
            r.append(Record(titulo: "Carrera más larga", valor: String(format: "%.2f", s.distanciaM / 1000), unidad: "km", sesion: s))
        }
        if let s = c.filter({ $0.distanciaM >= 1000 && $0.ritmoSegPorKm != nil })
            .min(by: { $0.ritmoSegPorKm! < $1.ritmoSegPorKm! }) {
            r.append(Record(titulo: "Mejor ritmo (≥ 1 km)", valor: formatoRitmo(s.ritmoSegPorKm), unidad: "/km", sesion: s))
        }
        if let s = c.max(by: { $0.duracion < $1.duracion }) {
            r.append(Record(titulo: "Más tiempo corriendo", valor: formatoTiempo(s.duracion), unidad: "", sesion: s))
        }
        if let s = c.filter({ $0.tecnica != nil }).max(by: { $0.tecnica!.total < $1.tecnica!.total }) {
            r.append(Record(titulo: "Mejor técnica", valor: "\(s.tecnica!.total)", unidad: "/100", sesion: s))
        }
        if let s = c.filter({ $0.suavesDe20 != nil }).max(by: { $0.suavesDe20! < $1.suavesDe20! }) {
            r.append(Record(titulo: "Pisadas más suaves", valor: "\(s.suavesDe20!)", unidad: "de 20", sesion: s))
        }
        if let s = b.filter({ $0.basquet?.saltoMaxCm != nil }).max(by: { $0.basquet!.saltoMaxCm! < $1.basquet!.saltoMaxCm! }) {
            r.append(Record(titulo: "Salto más alto", valor: String(format: "%.0f", s.basquet!.saltoMaxCm!), unidad: "cm", sesion: s))
        }
        if let s = b.max(by: { ($0.basquet?.saltos.count ?? 0) < ($1.basquet?.saltos.count ?? 0) }), (s.basquet?.saltos.count ?? 0) > 0 {
            r.append(Record(titulo: "Más saltos en una sesión", valor: "\(s.basquet!.saltos.count)", unidad: "", sesion: s))
        }
        return r
    }

    var body: some View {
        PaginaPerfil(titulo: "Récords") {
            if records.isEmpty {
                nota("Tus récords aparecen aquí cuando tengas sesiones.")
            }
            ForEach(Array(records.enumerated()), id: \.element.id) { i, rec in
                NavigationLink(value: rec.sesion.id) {
                    HStack(alignment: .center) {
                        VStack(alignment: .leading, spacing: 4) {
                            Etiqueta(rec.titulo, color: KX.petroleo)
                            HStack(alignment: .firstTextBaseline, spacing: 4) {
                                Text(rec.valor).font(KX.titulo(44, bold: true))
                                if !rec.unidad.isEmpty { Text(rec.unidad).font(KX.mono(12)).foregroundStyle(KX.gris) }
                            }
                            Text(rec.sesion.fecha.formatted(.dateTime.day().month(.wide).year().locale(.kntx)))
                                .font(KX.mono(10)).foregroundStyle(KX.gris)
                        }
                        Spacer()
                        Image(systemName: "chevron.right").font(.system(size: 13)).foregroundStyle(KX.gris)
                    }
                    .foregroundStyle(KX.tinta)
                    .padding(.vertical, 10)
                    .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta.opacity(0.15)).frame(height: 1) }
                }
                .buttonStyle(Presionable(escala: 0.99))
                .aparecer(i)
            }
        }
    }
}

// MARK: Galería de trazos

struct GaleriaTrazosView: View {
    @EnvironmentObject var sesiones: Sesiones
    private var conTrazo: [ResumenSesion] { sesiones.lista.filter { $0.trazo != nil } }

    var body: some View {
        PaginaPerfil(titulo: "Tus trazos") {
            nota("Cada carrera deja una forma: así se mueve tu tobillo respecto a tu cadera. Míralos cambiar con el tiempo.")
            if conTrazo.isEmpty { nota("Corre con tus sensores para ver tu primer trazo.") }
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 10), count: 3), spacing: 14) {
                ForEach(Array(conTrazo.enumerated()), id: \.element.id) { i, s in
                    NavigationLink(value: s.id) {
                        VStack(spacing: 6) {
                            MiniTrazo(s: s, grueso: 2.2)
                                .aspectRatio(1, contentMode: .fit)
                                .background(i == 0 ? KX.niebla.opacity(0.7) : KX.tarjeta)
                                .overlay(Rectangle().stroke(KX.tinta.opacity(i == 0 ? 1 : 0.3), lineWidth: 1))
                            Text(s.fecha.formatted(.dateTime.day().month(.abbreviated).locale(.kntx)).uppercased())
                                .font(KX.mono(9)).foregroundStyle(KX.gris)
                        }
                    }
                    .buttonStyle(Presionable())
                    .aparecer(i)
                }
            }
        }
    }
}

// MARK: Mis sensores

struct MisSensoresView: View {
    @EnvironmentObject var ble: BLEManager
    @State private var calibrado = false

    var body: some View {
        PaginaPerfil(titulo: "Mis sensores") {
            HStack(spacing: 10) {
                Circle().fill(ble.recibiendo ? KX.petroleo : KX.grisClaro).frame(width: 10, height: 10)
                Text(ble.recibiendo ? "Conectado · \(ble.t.sensoresActivos) de 4" : ble.estado.texto)
                    .font(KX.titulo(24))
            }
            VStack(alignment: .leading, spacing: 0) {
                ForEach(Sensor.allCases) { s in
                    let on = ble.recibiendo && ble.t.activo(s.rawValue)
                    HStack {
                        Rectangle().fill(on ? KX.petroleo : .clear)
                            .overlay(Rectangle().stroke(on ? KX.petroleo : KX.tinta.opacity(0.3)))
                            .frame(width: 12, height: 12)
                        Text(s.nombre).font(KX.texto(16, .medium))
                        Text(lugar(s)).font(KX.texto(12)).foregroundStyle(KX.gris)
                        Spacer()
                        Text(on ? "ACTIVO" : "—").font(KX.mono(10)).foregroundStyle(on ? KX.petroleo : KX.gris)
                    }
                    .padding(.vertical, 12)
                    .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta.opacity(0.15)).frame(height: 1) }
                }
                HStack {
                    Text("Gateway").font(KX.texto(16, .medium))
                    Text("ESP32-S3 · lumbar").font(KX.texto(12)).foregroundStyle(KX.gris)
                    Spacer()
                    Text(ble.recibiendo ? "CONECTADO" : "—").font(KX.mono(10)).foregroundStyle(KX.gris)
                }
                .padding(.vertical, 12)
            }
            BotonKX(titulo: "Reintentar conexión", estilo: .linea) { Haptico.toque(); ble.reiniciar() }
            BotonKX(titulo: calibrado ? "Calibrado ✓" : "Recalibrar ahora", estilo: .petroleo) {
                ble.calibrar(); Haptico.exito()
                withAnimation { calibrado = true }
                Task { try? await Task.sleep(nanoseconds: 2_500_000_000); withAnimation { calibrado = false } }
            }
            .disabled(!ble.listoParaComandos).opacity(ble.listoParaComandos ? 1 : 0.35)
            nota("Para recalibrar: párate derecho y quieto, con los sensores puestos. Al empezar cada sesión se calibra solo.")

            Etiqueta("Cómo colocarlos", color: KX.petroleo).padding(.top, 8)
            PiernaView(cadera: 0, rodilla: 0, tobillo: 0, sensores: true).frame(height: 280)
            VStack(alignment: .leading, spacing: 8) {
                ForEach(Sensor.allCases) { s in
                    Text("• \(s.nombre): \(lugar(s)).").font(KX.texto(14))
                }
            }
        }
    }

    private func lugar(_ s: Sensor) -> String {
        switch s {
        case .lumbar: return "en la espalda baja, al centro"
        case .tibia: return "parte baja de la espinilla, cerca del tobillo"
        case .femur: return "al frente del muslo, a media altura"
        case .pie: return "sobre las agujetas del tenis"
        }
    }
}

struct BateriaTinta: View {
    let pct: Int?
    var body: some View {
        HStack(spacing: 5) {
            ZStack(alignment: .leading) {
                Rectangle().stroke(KX.tinta, lineWidth: 1).frame(width: 24, height: 11)
                if let p = pct {
                    Rectangle().fill(KX.petroleo).frame(width: max(1, 22 * CGFloat(p) / 100), height: 9).padding(.leading, 1)
                }
            }
            Text(pct.map { "\($0)%" } ?? "—").font(KX.mono(11)).frame(width: 36, alignment: .trailing)
        }
    }
}

// MARK: Coach

struct AjustesCoachView: View {
    @EnvironmentObject var coach: Coach
    var body: some View {
        PaginaPerfil(titulo: "Coach") {
            VStack(alignment: .leading, spacing: 0) {
                FilaAjuste(titulo: "Voz del coach", detalle: "Te dice qué ajustar, en palabras de corredor.") {
                    Toggle("", isOn: $coach.vozActiva).labelsHidden().tint(KX.petroleo)
                }
                if coach.vozActiva {
                    FilaAjuste(titulo: "Cada cuánto habla", detalle: "Como máximo una indicación cada…") {
                        Picker("", selection: $coach.intervaloVoz) {
                            Text("20 s").tag(20.0)
                            Text("40 s").tag(40.0)
                            Text("90 s").tag(90.0)
                        }
                        .pickerStyle(.segmented).frame(width: 170)
                    }
                    .transition(.opacity)
                }
                FilaAjuste(titulo: "Metrónomo", detalle: "Un clic al ritmo de tu cadencia meta.") {
                    Toggle("", isOn: $coach.metronomoActivo).labelsHidden().tint(KX.petroleo)
                }
            }
            .animation(.snappy, value: coach.vozActiva)
            BotonKX(titulo: "Probar la voz", estilo: .linea) {
                coach.decir("Así, ligero. Mantén este ritmo.", aunqueApagada: true)
            }
            nota("También puedes prender o apagar cada uno mientras corres, arriba de la pantalla en vivo.")
        }
    }
}

// MARK: Avisos

struct AjustesAvisosView: View {
    @AppStorage("kntx.horaCheckin") private var minutos = 7 * 60 + 30
    @AppStorage("kntx.avisoBloqueo") private var avisoBloqueo = true

    private var hora: Binding<Date> {
        Binding(get: {
            Calendar.current.date(bySettingHour: minutos / 60, minute: minutos % 60, second: 0, of: Date()) ?? Date()
        }, set: {
            let c = Calendar.current.dateComponents([.hour, .minute], from: $0)
            minutos = (c.hour ?? 7) * 60 + (c.minute ?? 30)
        })
    }

    var body: some View {
        PaginaPerfil(titulo: "Avisos") {
            VStack(alignment: .leading, spacing: 0) {
                FilaAjuste(titulo: "Aviso en pantalla bloqueada", detalle: "Tiempo, km y ritmo mientras corres.") {
                    Toggle("", isOn: $avisoBloqueo).labelsHidden().tint(KX.petroleo)
                }
                FilaAjuste(titulo: "Check-in de la mañana", detalle: "Después de marcar dolor, te preguntamos cómo amaneciste.") {
                    DatePicker("", selection: hora, displayedComponents: .hourAndMinute).labelsHidden()
                }
            }
            BotonKX(titulo: "Abrir permisos de KNTX", estilo: .linea) {
                if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) }
            }
            nota("Ahí puedes revisar Bluetooth, ubicación, notificaciones y Apple Music.")
        }
    }
}

// MARK: Apariencia

struct AjustesAparienciaView: View {
    @AppStorage("kntx.apariencia") private var apariencia = Apariencia.claro.rawValue
    var body: some View {
        PaginaPerfil(titulo: "Apariencia") {
            VStack(alignment: .leading, spacing: 0) {
                ForEach(Apariencia.allCases) { a in
                    Button {
                        Haptico.toque()
                        withAnimation(.easeInOut(duration: 0.35)) { apariencia = a.rawValue }
                    } label: {
                        HStack(spacing: 12) {
                            VStack(alignment: .leading, spacing: 3) {
                                Text(a.nombre).font(KX.texto(16, .medium))
                                Text(a.detalle).font(KX.texto(12)).foregroundStyle(KX.gris)
                            }
                            Spacer()
                            Image(systemName: apariencia == a.rawValue ? "checkmark.square.fill" : "square")
                                .font(.system(size: 18))
                                .foregroundStyle(apariencia == a.rawValue ? KX.petroleo : KX.gris)
                        }
                        .foregroundStyle(KX.tinta)
                        .padding(.vertical, 12)
                        .contentShape(Rectangle())
                        .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta.opacity(0.15)).frame(height: 1) }
                    }
                    .buttonStyle(Presionable(escala: 0.99))
                }
            }
            HStack(spacing: 10) {
                muestra(.light, "DÍA")
                muestra(.dark, "NOCHE")
            }
            nota("Las imágenes para compartir siempre salen con los colores de la marca, sin importar el modo.")
        }
    }

    private func muestra(_ esquema: ColorScheme, _ t: String) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Etiqueta(t, color: KX.gris)
            Text("8.42").font(KX.titulo(40, bold: true)).foregroundStyle(KX.tinta)
            Rectangle().fill(KX.petroleo).frame(height: 30)
                .overlay(Text("EMPEZAR").font(KX.mono(11, medio: true)).foregroundStyle(KX.papel))
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(KX.papel)
        .overlay(Rectangle().stroke(KX.tinta.opacity(0.3)))
        .environment(\.colorScheme, esquema)
    }
}

// MARK: Molestias

struct MolestiasView: View {
    @EnvironmentObject var sesiones: Sesiones

    struct Entrada: Identifiable {
        let id = UUID()
        let fecha: Date
        let titulo: String
        let detalle: String
        let intensidad: Int
    }

    private var entradas: [Entrada] {
        var l: [Entrada] = []
        for s in sesiones.lista {
            for d in s.dolores ?? [] {
                l.append(Entrada(fecha: d.fecha ?? s.fecha.addingTimeInterval(d.minuto),
                                 titulo: "\(d.zona) · \(d.intensidad)/10",
                                 detalle: "En carrera, min \(Int(d.minuto / 60)) · \(d.accion.lowercased())",
                                 intensidad: d.intensidad))
            }
        }
        for c in sesiones.checkins {
            l.append(Entrada(fecha: c.fecha, titulo: "\(c.zona) al despertar · \(c.dolorAlDespertar)/10",
                             detalle: [c.dueleAlCaminar ? "duele al caminar" : nil,
                                       c.unSoloPunto ? "en un solo punto" : nil,
                                       c.masQueLaSemanaPasada ? "más que la semana pasada" : nil]
                                .compactMap { $0 }.joined(separator: " · ").ifEmpty("check-in de la mañana"),
                             intensidad: c.dolorAlDespertar))
        }
        return l.sorted { $0.fecha > $1.fecha }
    }

    var body: some View {
        PaginaPerfil(titulo: "Molestias") {
            if entradas.isEmpty { nota("No has marcado molestias. Ojalá siga así.") }
            ForEach(Array(entradas.enumerated()), id: \.element.id) { i, e in
                HStack(alignment: .top, spacing: 12) {
                    FormaNivel(nivel: e.intensidad > 5 ? .consulta : .dolor).frame(width: 14, height: 14).padding(.top, 4)
                    VStack(alignment: .leading, spacing: 3) {
                        Text(e.titulo).font(KX.texto(16, .medium))
                        Text(e.detalle).font(KX.texto(13)).foregroundStyle(KX.gris)
                        Text(e.fecha.formatted(.dateTime.weekday(.abbreviated).day().month(.abbreviated).locale(.kntx)).uppercased())
                            .font(KX.mono(10)).foregroundStyle(KX.gris)
                    }
                    Spacer()
                }
                .padding(.vertical, 10)
                .overlay(alignment: .bottom) { Rectangle().fill(KX.tinta.opacity(0.15)).frame(height: 1) }
                .aparecer(i)
            }
        }
    }
}

private extension String {
    func ifEmpty(_ otro: String) -> String { isEmpty ? otro : self }
}

// MARK: Respaldo y archivos

struct RespaldoView: View {
    @EnvironmentObject var sesiones: Sesiones
    @State private var items: [Any]?
    @State private var importar = false
    @State private var mensaje: String?

    private var csvs: [URL] {
        let docs = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
        let l = (try? FileManager.default.contentsOfDirectory(at: docs, includingPropertiesForKeys: [.fileSizeKey])) ?? []
        return l.filter { $0.pathExtension.lowercased() == "csv" }.sorted { $0.lastPathComponent > $1.lastPathComponent }
    }
    private var tamano: String {
        let b = csvs.compactMap { try? $0.resourceValues(forKeys: [.fileSizeKey]).fileSize }.reduce(0, +)
        return ByteCountFormatter.string(fromByteCount: Int64(b), countStyle: .file)
    }

    var body: some View {
        PaginaPerfil(titulo: "Respaldo") {
            Etiqueta("Tus sesiones", color: KX.petroleo)
            BotonKX(titulo: "Exportar respaldo", estilo: .petroleo) {
                if let u = sesiones.exportarRespaldo() { items = [u] }
            }
            BotonKX(titulo: "Restaurar un respaldo", estilo: .linea) { importar = true }
            if let m = mensaje { Text(m).font(KX.texto(14, .medium)).foregroundStyle(KX.petroleo) }
            nota("El respaldo es un archivo .json con todas tus sesiones y check-ins. Guárdalo en Archivos o mándatelo; al restaurar solo se agregan las sesiones que no tengas.")

            Etiqueta("Datos crudos de los sensores", color: KX.petroleo).padding(.top, 10)
            Text("\(csvs.count) archivos · \(tamano)").font(KX.titulo(24))
            BotonKX(titulo: "Compartir todos los CSV", estilo: .linea) { items = csvs }
                .disabled(csvs.isEmpty).opacity(csvs.isEmpty ? 0.35 : 1)
            nota("También están en Archivos › En mi iPhone › KNTX. Sirven para ajustar los algoritmos con datos reales.")
        }
        .sheet(isPresented: Binding(get: { items != nil }, set: { if !$0 { items = nil } })) {
            HojaCompartir(items: items ?? [])
        }
        .fileImporter(isPresented: $importar, allowedContentTypes: [.json]) { res in
            if case .success(let u) = res {
                let n = sesiones.restaurar(desde: u)
                withAnimation {
                    mensaje = n < 0 ? "Ese archivo no es un respaldo de KNTX." :
                        (n == 0 ? "Ya tenías todas esas sesiones." : "Listo: se agregaron \(n) sesiones.")
                }
                if n > 0 { Haptico.exito() }
            }
        }
    }
}
