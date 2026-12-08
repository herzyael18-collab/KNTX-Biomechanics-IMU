import Foundation
import AVFoundation

/// «Te lo decimos al oído»: una indicación a la vez, en palabras de corredor (nunca ángulos),
/// con voz y metrónomo al ritmo de la cadencia meta.
@MainActor
final class Coach: ObservableObject {
    struct Indicacion: Equatable {
        let titulo: String
        let detalle: String
    }

    /// Voz y metrónomo se prenden y apagan por separado (Perfil › Ajustes o en vivo). Se recuerdan.
    @Published var vozActiva = UserDefaults.standard.object(forKey: "kntx.voz") as? Bool ?? true {
        didSet {
            UserDefaults.standard.set(vozActiva, forKey: "kntx.voz")
            if !vozActiva { voz.stopSpeaking(at: .word) }
        }
    }
    @Published var metronomoActivo = UserDefaults.standard.object(forKey: "kntx.metronomo") as? Bool ?? true {
        didSet {
            UserDefaults.standard.set(metronomoActivo, forKey: "kntx.metronomo")
            metronomoActivo ? reanudarMetronomo() : detenerMetronomo()
        }
    }
    /// Cada cuánto puede hablar el coach como mínimo (s).
    @Published var intervaloVoz = UserDefaults.standard.object(forKey: "kntx.intervaloVoz") as? Double ?? 40 {
        didSet { UserDefaults.standard.set(intervaloVoz, forKey: "kntx.intervaloVoz") }
    }
    @Published private(set) var indicacion = Coach.calentando
    @Published var metaCadencia = 170

    static let calentando = Indicacion(titulo: "Encuentra tu ritmo",
                                       detalle: "Corre suave los primeros minutos.")
    static let pisaSilencio = Indicacion(titulo: "Pisa en silencio",
                                         detalle: "Pasos rápidos y ligeros, al ritmo del metrónomo.")
    static let pasosCortos = Indicacion(titulo: "Pasos más cortos",
                                        detalle: "Más pasos por minuto, sin alargar la zancada.")
    static let asiVas = Indicacion(titulo: "Así, ligero",
                                   detalle: "Mantén este ritmo y esta pisada.")

    private let voz = AVSpeechSynthesizer()
    private var ultimaVoz = Date.distantPast
    private let motor = AVAudioEngine()
    private let reproductor = AVAudioPlayerNode()
    private var clic: AVAudioPCMBuffer?
    private var tareaMetronomo: Task<Void, Never>?
    private var corriendo = false

    // MARK: Sesión

    func empezar() {
        configurarAudio()
        corriendo = true
        indicacion = Self.calentando
        ultimaVoz = .distantPast
        if metronomoActivo { reanudarMetronomo() }
    }

    func pausar() {
        corriendo = false
        detenerMetronomo()
    }

    func reanudar() {
        corriendo = true
        if metronomoActivo { reanudarMetronomo() }
    }

    func terminar() {
        corriendo = false
        detenerMetronomo()
        voz.stopSpeaking(at: .word)
    }

    func decir(_ texto: String, aunqueApagada: Bool = false) {
        guard vozActiva || aunqueApagada else { return }
        configurarAudio()
        let u = AVSpeechUtterance(string: texto)
        u.voice = AVSpeechSynthesisVoice(language: "es-MX") ?? AVSpeechSynthesisVoice(language: "es-ES")
        u.rate = 0.5
        voz.speak(u)
    }

    /// Elige la indicación con las últimas 8 pisadas y la cadencia.
    func evaluar(pisadas: [Pisada], cadencia: Int?) {
        guard corriendo else { return }
        let recientes = pisadas.suffix(8)
        let nueva: Indicacion
        if recientes.count < 8 {
            nueva = Self.calentando
        } else if recientes.filter(\.fuerte).count * 2 >= recientes.count {
            nueva = Self.pisaSilencio
        } else if let c = cadencia, c >= 120, c < metaCadencia - 6 {   // solo corriendo, no caminando
            nueva = Self.pasosCortos
        } else {
            nueva = Self.asiVas
        }
        guard nueva != indicacion else { return }
        indicacion = nueva
        if nueva != Self.calentando, Date().timeIntervalSince(ultimaVoz) > intervaloVoz {
            ultimaVoz = Date()
            decir(nueva.titulo)
        }
    }

    // MARK: Audio

    private func configurarAudio() {
        let s = AVAudioSession.sharedInstance()
        try? s.setCategory(.playback, mode: .voicePrompt, options: [.mixWithOthers, .duckOthers])
        try? s.setActive(true)
        guard clic == nil,
              let formato = AVAudioFormat(standardFormatWithSampleRate: 44_100, channels: 1) else { return }
        let cuadros = AVAudioFrameCount(44_100 * 0.03)
        guard let b = AVAudioPCMBuffer(pcmFormat: formato, frameCapacity: cuadros),
              let canal = b.floatChannelData?[0] else { return }
        b.frameLength = cuadros
        for i in 0..<Int(cuadros) {
            let t = Double(i) / 44_100
            canal[i] = Float(sin(2 * .pi * 1_400 * t) * exp(-t * 120) * 0.5)
        }
        motor.attach(reproductor)
        motor.connect(reproductor, to: motor.mainMixerNode, format: formato)
        try? motor.start()
        clic = b
    }

    private func reanudarMetronomo() {
        guard corriendo, tareaMetronomo == nil else { return }
        tareaMetronomo = Task { [weak self] in
            while let self, !Task.isCancelled {
                self.tic()
                let intervalo = 60.0 / Double(max(self.metaCadencia, 120))
                try? await Task.sleep(nanoseconds: UInt64(intervalo * 1_000_000_000))
            }
        }
    }

    private func detenerMetronomo() {
        tareaMetronomo?.cancel()
        tareaMetronomo = nil
    }

    private func tic() {
        guard let c = clic else { return }
        if !motor.isRunning { try? motor.start() }
        reproductor.scheduleBuffer(c, completionHandler: nil)
        if !reproductor.isPlaying { reproductor.play() }
    }
}
