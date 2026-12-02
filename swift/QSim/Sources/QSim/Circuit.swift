// Capítulo 22. El circuito como lista de operaciones: se puede ejecutar en nuestro simulador
// o exportar a OpenQASM 3 para un procesador de IBM de verdad.
// El juego de operaciones es el nativo de los procesadores IBM Heron: rz, sx, x, cz y la medida.
// Simplificación: las medidas van solo al final del circuito, y el cúbit k siempre se mide en el bit k.

import Foundation

public extension Gate {
    /// √X: «media» puerta X
    static let sx = Gate("sx", Complex(0.5, 0.5), Complex(0.5, -0.5), Complex(0.5, -0.5), Complex(0.5, 0.5))

    /// Rotación alrededor del eje Z: diag(e^{−iθ/2}, e^{iθ/2})
    static func rz(_ theta: Double) -> Gate {
        Gate("rz(\(theta))", .phase(-theta / 2), .zero, .zero, .phase(theta / 2))
    }
}

public enum Op: Sendable {
    case rz(Double, Int)
    case sx(Int)
    case x(Int)
    case cz(Int, Int)
    case measure(qubit: Int, bit: Int)
}

public struct Circuit: Sendable {
    public let qubits: Int
    public private(set) var ops: [Op] = []

    public init(qubits: Int) { self.qubits = qubits }

    private func check(_ qs: Int...) {
        precondition(qs.allSatisfy { (0..<qubits).contains($0) }, "no existe ese cúbit")
        precondition(measurements.isEmpty, "no se admiten puertas después de una medida")
    }
    public mutating func rz(_ theta: Double, _ q: Int) { check(q); ops.append(.rz(theta, q)) }
    public mutating func sx(_ q: Int) { check(q); ops.append(.sx(q)) }
    public mutating func x(_ q: Int) { check(q); ops.append(.x(q)) }
    public mutating func cz(_ a: Int, _ b: Int) {
        check(a, b); precondition(a != b, "CZ necesita dos cúbits distintos"); ops.append(.cz(a, b))
    }
    public mutating func measure(_ q: Int, _ bit: Int) {
        precondition(q == bit && (0..<qubits).contains(q), "en este circuito el cúbit k se mide en el bit k")
        precondition(!measurements.contains { $0.qubit == q }, "el cúbit \(q) ya está medido")
        ops.append(.measure(qubit: q, bit: bit))
    }

    /// H con puertas nativas: rz(π/2) · sx · rz(π/2) (salvo una fase global)
    public mutating func h(_ q: Int) {
        rz(.pi / 2, q); sx(q); rz(.pi / 2, q)
    }

    /// CNOT = H en el objetivo, CZ, H en el objetivo
    public mutating func cx(_ control: Int, _ target: Int) {
        h(target); cz(control, target); h(target)
    }

    public var measurements: [(qubit: Int, bit: Int)] {
        ops.compactMap { if case let .measure(q, b) = $0 { (q, b) } else { nil } }
    }

    /// Ejecutar el circuito en el simulador. Las medidas van al final y bit k = cúbit k,
    /// así que podemos saltárnoslas: sample() ya lee todos los cúbits
    public func simulate() -> QuantumState {
        var s = QuantumState(qubits: qubits)
        for op in ops {
            switch op {
            case let .rz(theta, q): s.apply(.rz(theta), to: q)
            case let .sx(q): s.apply(.sx, to: q)
            case let .x(q): s.apply(.x, to: q)
            case let .cz(a, b): s.cz(a, b)
            case .measure: break
            }
        }
        return s
    }

    /// OpenQASM 3 para el procesador: el cúbit lógico k cae en el físico layout[k]
    public func qasm(layout: [Int]) -> String {
        precondition(layout.count == qubits && Set(layout).count == qubits, "layout no válido")
        let bits = (measurements.map(\.bit).max() ?? -1) + 1
        var lines = ["OPENQASM 3.0;", "include \"stdgates.inc\";", "bit[\(bits)] c;"]
        for op in ops {
            switch op {
            case let .rz(theta, q): lines.append("rz(\(theta)) $\(layout[q]);")
            case let .sx(q): lines.append("sx $\(layout[q]);")
            case let .x(q): lines.append("x $\(layout[q]);")
            case let .cz(a, b): lines.append("cz $\(layout[a]), $\(layout[b]);")
            case let .measure(q, b): lines.append("c[\(b)] = measure $\(layout[q]);")
            }
        }
        return lines.joined(separator: "\n")
    }
}
