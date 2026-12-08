import SwiftUI
import MapKit

/// Mapa en vivo: el recorrido se va dibujando mientras corres (trazo petróleo sobre mapa apagado).
struct MapaRutaView: View {
    @EnvironmentObject var ubicacion: Ubicacion
    var grande = false
    var alternar: () -> Void = {}
    @State private var camara: MapCameraPosition = .userLocation(followsHeading: false, fallback: .automatic)

    var body: some View {
        ZStack(alignment: .topLeading) {
            Map(position: $camara, interactionModes: []) {
                ForEach(Array(ubicacion.segmentos.enumerated()), id: \.offset) { _, tramo in
                    if tramo.count > 1 {
                        MapPolyline(coordinates: tramo)
                            .stroke(KX.petroleo, style: StrokeStyle(lineWidth: 5, lineCap: .round, lineJoin: .round))
                    }
                }
                UserAnnotation()
            }
            .mapStyle(.standard(elevation: .flat, emphasis: .muted,
                                pointsOfInterest: .excludingAll, showsTraffic: false))
            .mapControlVisibility(.hidden)
            .tint(KX.petroleo)

            Text(ubicacion.tieneSenal ? "TU RUTA" : "BUSCANDO GPS…")
                .font(KX.mono(10)).tracking(0.6)
                .padding(.horizontal, 8).padding(.vertical, 4)
                .background(KX.papel.opacity(0.9))
                .padding(12)

            Button(action: alternar) {
                Image(systemName: grande ? "arrow.down.right.and.arrow.up.left" : "arrow.up.left.and.arrow.down.right")
                    .font(.system(size: 15, weight: .semibold))
                    .foregroundStyle(KX.tinta)
                    .frame(width: 40, height: 40)
                    .background(KX.papel.opacity(0.95))
                    .overlay(Rectangle().stroke(KX.tinta, lineWidth: 1))
            }
            .buttonStyle(.plain)
            .padding(12)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topTrailing)
            .accessibilityLabel(grande ? "Reducir mapa" : "Agrandar mapa")
        }
        .contentShape(Rectangle())
        .onTapGesture(perform: alternar)
        .overlay(alignment: .top) { Rectangle().fill(KX.tinta).frame(height: 1) }
        .accessibilityLabel("Mapa con tu recorrido")
    }
}
