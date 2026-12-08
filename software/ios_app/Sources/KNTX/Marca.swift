import SwiftUI
import UIKit

// MARK: El trazo de la marca (el mismo del ícono)

/// Lazo del tobillo de una zancada: la firma de KNTX. Dibujado en un lienzo de 1024 × 1024.
struct TrazoMarca: Shape {
    nonisolated(unsafe) static let d = "M 742 628 C 640 668 470 676 352 650 C 290 636 250 590 250 520 C 250 420 300 330 380 322 C 470 314 540 400 610 470 C 670 530 760 585 742 628 Z"
    nonisolated(unsafe) static let contacto = CGPoint(x: 742, y: 628)

    func path(in r: CGRect) -> Path {
        SVGPath.path(Self.d).applying(Self.ajuste(r))
    }

    nonisolated static func ajuste(_ r: CGRect) -> CGAffineTransform {
        // El lazo ocupa x 250–760, y 320–676: lo centramos en el rectángulo.
        let w: CGFloat = 510, h: CGFloat = 356
        let s = min(r.width / w, r.height / h)
        return CGAffineTransform(translationX: r.midX - (250 + w / 2) * s, y: r.midY - (320 + h / 2) * s)
            .scaledBy(x: s, y: s)
    }
}

/// Ícono de la marca dibujado (para encabezados pequeños).
struct LogoKNTX: View {
    var color: Color = KX.petroleo
    var punto: Color = KX.petroleo
    var grueso: CGFloat = 2.4
    var body: some View {
        GeometryReader { geo in
            let r = CGRect(origin: .zero, size: geo.size)
            let p = TrazoMarca.contacto.applying(TrazoMarca.ajuste(r))
            ZStack(alignment: .topLeading) {
                TrazoMarca().stroke(color, style: StrokeStyle(lineWidth: grueso, lineCap: .round, lineJoin: .round))
                Circle().fill(punto).frame(width: grueso * 2.6, height: grueso * 2.6)
                    .position(p)
            }
        }
    }
}

// MARK: Animación de arranque

/// Al abrir la app: el pie dibuja el trazo, cae el punto de contacto y aparece KNTX.
struct ArranqueView: View {
    let terminar: () -> Void
    @State private var dibujo: CGFloat = 0
    @State private var punto = false
    @State private var suelo: CGFloat = 0
    @State private var marca = false
    @State private var salir = false

    var body: some View {
        ZStack {
            LinearGradient(colors: [Color(hex: 0x11566A), KX.petroleoOscuro], startPoint: .top, endPoint: .bottom)
                .ignoresSafeArea()
            VStack(spacing: 34) {
                GeometryReader { geo in
                    let r = CGRect(origin: .zero, size: geo.size)
                    let p = TrazoMarca.contacto.applying(TrazoMarca.ajuste(r))
                    ZStack(alignment: .topLeading) {
                        TrazoMarca()
                            .trim(from: 0, to: dibujo)
                            .stroke(KX.trazoFoto, style: StrokeStyle(lineWidth: 9, lineCap: .round, lineJoin: .round))
                        Circle().fill(KX.papel)
                            .frame(width: 22, height: 22)
                            .scaleEffect(punto ? 1 : 0.01)
                            .position(p)
                        Rectangle().fill(KX.papel.opacity(0.25))
                            .frame(width: geo.size.width * 1.1 * suelo, height: 1.5)
                            .position(x: geo.size.width / 2, y: p.y + 26)
                    }
                }
                .frame(width: 210, height: 150)

                VStack(spacing: 10) {
                    Text("KNTX").font(KX.titulo(64, bold: true)).tracking(14)
                        .foregroundStyle(KX.papel)
                    Text("LA NUEVA FORMA DE MOVERTE").font(KX.mono(11)).tracking(2.2)
                        .foregroundStyle(KX.trazoFoto)
                }
                .opacity(marca ? 1 : 0)
                .offset(y: marca ? 0 : 18)
            }
            .scaleEffect(salir ? 1.08 : 1)
        }
        .opacity(salir ? 0 : 1)
        .task {
            withAnimation(.easeInOut(duration: 1.05)) { dibujo = 1 }
            withAnimation(.easeOut(duration: 0.9).delay(0.2)) { suelo = 1 }
            try? await Task.sleep(nanoseconds: 1_000_000_000)
            Haptico.suave()
            withAnimation(.spring(response: 0.35, dampingFraction: 0.5)) { punto = true }
            withAnimation(.spring(response: 0.6, dampingFraction: 0.85).delay(0.12)) { marca = true }
            try? await Task.sleep(nanoseconds: 1_050_000_000)
            withAnimation(.easeIn(duration: 0.4)) { salir = true }
            try? await Task.sleep(nanoseconds: 400_000_000)
            terminar()
        }
    }
}

// MARK: Sensaciones (háptica y botones que responden)

enum Haptico {
    @MainActor static func toque() { UISelectionFeedbackGenerator().selectionChanged() }
    @MainActor static func suave() { UIImpactFeedbackGenerator(style: .soft).impactOccurred() }
    @MainActor static func firme() { UIImpactFeedbackGenerator(style: .medium).impactOccurred() }
    @MainActor static func exito() { UINotificationFeedbackGenerator().notificationOccurred(.success) }
}

/// Botón que se hunde un poco al tocarlo.
struct Presionable: ButtonStyle {
    var escala: CGFloat = 0.97
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? escala : 1)
            .opacity(configuration.isPressed ? 0.85 : 1)
            .animation(.spring(response: 0.25, dampingFraction: 0.7), value: configuration.isPressed)
    }
}

/// Entrada escalonada: cada tarjeta sube y aparece un poco después de la anterior.
struct Aparecer: ViewModifier {
    let indice: Int
    @State private var visible = false
    func body(content: Content) -> some View {
        content
            .opacity(visible ? 1 : 0)
            .offset(y: visible ? 0 : 14)
            .onAppear {
                withAnimation(.spring(response: 0.5, dampingFraction: 0.85).delay(Double(min(indice, 8)) * 0.05)) {
                    visible = true
                }
            }
    }
}

extension View {
    func aparecer(_ i: Int = 0) -> some View { modifier(Aparecer(indice: i)) }
}
