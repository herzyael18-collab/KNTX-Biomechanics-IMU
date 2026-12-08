import SwiftUI

/// Convierte un `d` de SVG (comandos absolutos M, L, C, Q, Z) en un Path de SwiftUI.
/// Permite usar los mismos trazos del componente «Pierna» del lienzo de diseño.
enum SVGPath {
    static func path(_ d: String) -> Path {
        var tokens: [String] = []
        var actual = ""
        for ch in d {
            if ch.isLetter {
                if !actual.isEmpty { tokens.append(actual); actual = "" }
                tokens.append(String(ch))
            } else if ch == " " || ch == "," {
                if !actual.isEmpty { tokens.append(actual); actual = "" }
            } else if ch == "-" && !actual.isEmpty {
                tokens.append(actual); actual = "-"
            } else {
                actual.append(ch)
            }
        }
        if !actual.isEmpty { tokens.append(actual) }

        var p = Path()
        var i = 0
        var cmd: Character = "M"
        func n() -> CGFloat {
            let v = i < tokens.count ? (Double(tokens[i]) ?? 0) : 0
            i += 1
            return CGFloat(v)
        }
        func punto() -> CGPoint {
            let x = n()
            let y = n()
            return CGPoint(x: x, y: y)
        }
        while i < tokens.count {
            if let c = tokens[i].first, c.isLetter {
                cmd = c
                i += 1
                if c == "Z" || c == "z" { p.closeSubpath() }
                continue
            }
            switch cmd {
            case "M":
                p.move(to: punto())
                cmd = "L"
            case "L":
                p.addLine(to: punto())
            case "C":
                let c1 = punto(), c2 = punto(), fin = punto()
                p.addCurve(to: fin, control1: c1, control2: c2)
            case "Q":
                let c1 = punto(), fin = punto()
                p.addQuadCurve(to: fin, control: c1)
            default:
                i += 1
            }
        }
        return p
    }
}
