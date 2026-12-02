// Capítulo 21. Un simulador cuántico en Swift: vector de estado, puertas, medida.
// Orden de los cúbits como en Qiskit: el cúbit 0 es el bit menos significativo del índice (el carácter de la derecha).

import Foundation

// MARK: - Números complejos

public struct Complex: Equatable, CustomStringConvertible, Sendable {
    public var re: Double
    public var im: Double

    public init(_ re: Double, _ im: Double = 0) {
        self.re = re
        self.im = im
    }

    public static let zero = Complex(0)
    public static let one = Complex(1)
    public static let i = Complex(0, 1)

    /// e^{iφ}
    public static func phase(_ phi: Double) -> Complex { Complex(cos(phi), sin(phi)) }

    public static func + (a: Complex, b: Complex) -> Complex { Complex(a.re + b.re, a.im + b.im) }
    public static func - (a: Complex, b: Complex) -> Complex { Complex(a.re - b.re, a.im - b.im) }
    public static func * (a: Complex, b: Complex) -> Complex {
        Complex(a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re)
    }
    public static func * (s: Double, a: Complex) -> Complex { Complex(s * a.re, s * a.im) }
    public static prefix func - (a: Complex) -> Complex { Complex(-a.re, -a.im) }

    /// |z|²: la probabilidad, si z es una amplitud
    public var norm2: Double { re * re + im * im }

    public var description: String {
        let r = (re * 1000).rounded() / 1000, m = (im * 1000).rounded() / 1000
        if m == 0 { return "\(r)" }
        return m > 0 ? "\(r)+\(m)i" : "\(r)\(m)i"
    }
}

// MARK: - Puertas

/// Puerta de un cúbit: una matriz 2×2, [[a, b], [c, d]]
public struct Gate: Sendable {
    public let a, b, c, d: Complex
    public let name: String

    public init(_ name: String, _ a: Complex, _ b: Complex, _ c: Complex, _ d: Complex) {
        // La puerta tiene que ser unitaria (G†G = I): columnas de longitud uno y ortogonales
        let dot = Complex(a.re, -a.im) * b + Complex(c.re, -c.im) * d
        precondition(abs(a.norm2 + c.norm2 - 1) < 1e-9 && abs(b.norm2 + d.norm2 - 1) < 1e-9
                     && dot.norm2 < 1e-18, "la matriz de la puerta \(name) no es unitaria")
        self.name = name
        (self.a, self.b, self.c, self.d) = (a, b, c, d)
    }

    static let s2 = 1 / 2.0.squareRoot()
    public static let x = Gate("x", .zero, .one, .one, .zero)
    public static let y = Gate("y", .zero, -Complex.i, .i, .zero)
    public static let z = Gate("z", .one, .zero, .zero, -Complex.one)
    public static let h = Gate("h", Complex(s2), Complex(s2), Complex(s2), Complex(-s2))
    public static let s = Gate("s", .one, .zero, .zero, .i)
    public static let t = Gate("t", .one, .zero, .zero, .phase(.pi / 4))

    public static func ry(_ theta: Double) -> Gate {
        let c = cos(theta / 2), s = sin(theta / 2)
        return Gate("ry(\(theta))", Complex(c), Complex(-s), Complex(s), Complex(c))
    }

    public static func p(_ phi: Double) -> Gate {
        Gate("p(\(phi))", .one, .zero, .zero, .phase(phi))
    }
}

// MARK: - Generador de números aleatorios con semilla (para que la salida sea reproducible)

public struct SplitMix64: RandomNumberGenerator, Sendable {
    private var state: UInt64
    public init(seed: UInt64) { state = seed }
    public mutating func next() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }
}

// MARK: - Estado cuántico

public struct QuantumState: Sendable {
    public let qubits: Int
    public private(set) var amplitudes: [Complex]

    /// n cúbits en el estado |00…0⟩
    public init(qubits: Int) {
        precondition(qubits > 0 && qubits <= 30, "más de 30 cúbits no caben en memoria")
        self.qubits = qubits
        amplitudes = Array(repeating: .zero, count: 1 << qubits)
        amplitudes[0] = .one
    }

    /// Aplicar una puerta de un cúbit al cúbit `target`.
    /// Recorremos los pares de índices que solo difieren en el bit target y multiplicamos cada par por la matriz.
    public mutating func apply(_ g: Gate, to target: Int) {
        precondition((0..<qubits).contains(target), "no existe el cúbit \(target)")
        let bit = 1 << target
        for i in 0..<amplitudes.count where i & bit == 0 {
            let (a0, a1) = (amplitudes[i], amplitudes[i | bit])
            amplitudes[i] = g.a * a0 + g.b * a1
            amplitudes[i | bit] = g.c * a0 + g.d * a1
        }
    }

    /// Puerta controlada: aplicar g a target solo donde todos los controls valen 1.
    public mutating func apply(_ g: Gate, to target: Int, controls: [Int]) {
        precondition(([target] + controls).allSatisfy { (0..<qubits).contains($0) }, "no existe ese cúbit")
        precondition(!controls.contains(target), "un cúbit no puede controlarse a sí mismo")
        let bit = 1 << target
        let mask = controls.reduce(0) { $0 | (1 << $1) }
        for i in 0..<amplitudes.count where i & bit == 0 && i & mask == mask {
            let (a0, a1) = (amplitudes[i], amplitudes[i | bit])
            amplitudes[i] = g.a * a0 + g.b * a1
            amplitudes[i | bit] = g.c * a0 + g.d * a1
        }
    }

    // Nombres cortos y cómodos, como en Qiskit
    public mutating func h(_ q: Int) { apply(.h, to: q) }
    public mutating func x(_ q: Int) { apply(.x, to: q) }
    public mutating func z(_ q: Int) { apply(.z, to: q) }
    public mutating func cx(_ control: Int, _ target: Int) { apply(.x, to: target, controls: [control]) }
    public mutating func cz(_ control: Int, _ target: Int) { apply(.z, to: target, controls: [control]) }
    public mutating func ccz(_ c1: Int, _ c2: Int, _ target: Int) { apply(.z, to: target, controls: [c1, c2]) }

    /// Probabilidades de los 2ⁿ resultados: |amplitud|²
    public var probabilities: [Double] { amplitudes.map(\.norm2) }

    /// Cadena de bits para un índice: el cúbit 0 a la derecha, como en Qiskit
    public func bitstring(_ index: Int) -> String {
        let s = String(index, radix: 2)
        return String(repeating: "0", count: qubits - s.count) + s
    }

    /// Ejecutar el circuito `shots` veces y contar los resultados. El estado no se destruye:
    /// el simulador puede «mirar a escondidas»; un ordenador de verdad, no.
    public func sample(shots: Int, using rng: inout some RandomNumberGenerator) -> [String: Int] {
        precondition(shots >= 0)
        let probs = probabilities
        var counts: [String: Int] = [:]
        for _ in 0..<shots {
            var r = Double.random(in: 0..<1, using: &rng)
            var outcome = probs.count - 1      // el resto del redondeo, para el último resultado
            for (i, p) in probs.enumerated() {
                if r < p { outcome = i; break }
                r -= p
            }
            counts[bitstring(outcome), default: 0] += 1
        }
        return counts
    }

    /// Medir un cúbit: elegir 0 o 1 según las probabilidades y colapsar el estado.
    public mutating func measure(_ q: Int, using rng: inout some RandomNumberGenerator) -> Int {
        let bit = 1 << q
        precondition((0..<qubits).contains(q), "no existe el cúbit \(q)")
        var p1 = 0.0
        for i in amplitudes.indices where i & bit != 0 { p1 += amplitudes[i].norm2 }
        let result = Double.random(in: 0..<1, using: &rng) < p1 ? 1 : 0
        let scale = 1 / (result == 1 ? p1 : 1 - p1).squareRoot()
        for i in amplitudes.indices {
            amplitudes[i] = ((i & bit != 0) == (result == 1)) ? scale * amplitudes[i] : .zero
        }
        return result
    }
}
