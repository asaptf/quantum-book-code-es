// Capítulo 21. Probamos el simulador con circuitos conocidos.
import Foundation
import QSim

var rng = SplitMix64(seed: 21)

func show(_ title: String, _ counts: [String: Int]) {
    let sorted = counts.sorted { ($0.value, $1.key) > ($1.value, $0.key) }.map { "\($0.key): \($0.value)" }
    print(title, sorted.joined(separator: ", "))
}

// 1. Dos H seguidas: los caminos hacia el uno se anulan entre sí
var twoH = QuantumState(qubits: 1)
twoH.h(0)
print("tras una H:", twoH.amplitudes)
twoH.h(0)
print("tras dos H:", twoH.amplitudes)

// 2. Par de Bell
var bell = QuantumState(qubits: 2)
bell.h(0)
bell.cx(0, 1)
print("\npar de Bell, amplitudes:", bell.amplitudes)
show("par de Bell, 1000 disparos:", bell.sample(shots: 1000, using: &rng))

// 3. Medida en mitad del circuito: conocemos un cúbit y ya sabemos el otro
var agree = 0
for _ in 0..<1000 {
    var pair = QuantumState(qubits: 2)
    pair.h(0)
    pair.cx(0, 1)
    let a = pair.measure(0, using: &rng)
    let b = pair.measure(1, using: &rng)
    if a == b { agree += 1 }
}
print("los cúbits del par han coincidido \(agree) veces de 1000")

// 4. GHZ de cinco cúbits
var ghz = QuantumState(qubits: 5)
ghz.h(0)
for q in 0..<4 { ghz.cx(q, q + 1) }
show("\nGHZ-5:", ghz.sample(shots: 1000, using: &rng))

// 5. Grover con tres cúbits: buscamos 101
func grover(iterations: Int) -> QuantumState {
    var s = QuantumState(qubits: 3)
    for q in 0..<3 { s.h(q) }
    for _ in 0..<iterations {
        s.x(1); s.ccz(0, 1, 2); s.x(1)                       // oráculo: un menos delante de 101
        for q in 0..<3 { s.h(q); s.x(q) }                    // difusor:
        s.ccz(0, 1, 2)                                       // reflexión
        for q in 0..<3 { s.x(q); s.h(q) }                    // respecto a la media
    }
    return s
}
for k in 0...3 {
    let p = grover(iterations: k).probabilities[0b101]
    print("Grover, iteraciones: \(k), P(101) = \(String(format: "%.3f", p))")
}
show("Grover, 2 iteraciones, 1000 disparos:", grover(iterations: 2).sample(shots: 1000, using: &rng))

// 6. Hasta dónde llega el portátil: una capa de H sobre n cúbits
print("")
for n in [10, 16, 20, 24] {
    var big = QuantumState(qubits: n)
    let start = Date()
    for q in 0..<n { big.h(q) }
    let ms = Date().timeIntervalSince(start) * 1000
    let kb = Double(16 << n) / 1024
    let size = kb < 1024 ? "\(Int(kb)) KiB" : "\(Int(kb / 1024)) MiB"
    print("n = \(n): \(1 << n) amplitudes, \(size), capa de H en \(String(format: "%.1f", ms)) ms")
}
