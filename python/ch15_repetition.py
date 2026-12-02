"""Capítulo 15. El código de repetición de tres cúbits.

Codificamos un cúbit lógico en tres físicos, invertimos cada uno al azar
con probabilidad p, medimos el síndrome con dos cúbits auxiliares y corregimos.
Después comprobamos que este código no puede hacer nada contra los errores de fase.
"""
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
from qiskit.circuit.library import IGate
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, pauli_error

SHOTS = 20_000
NOISE = IGate(label="noise")            # «aquí es donde pasan las desgracias»


def simulator(p: float, kind: str = "X") -> AerSimulator:
    model = NoiseModel()
    model.add_quantum_error(pauli_error([(kind, p), ("I", 1 - p)]), "noise", [0])
    model.add_quantum_error(pauli_error([(kind, p), ("I", 1 - p)]), "noise", [1])
    model.add_quantum_error(pauli_error([(kind, p), ("I", 1 - p)]), "noise", [2])
    return AerSimulator(noise_model=model, seed_simulator=15)


def bare() -> QuantumCircuit:
    """Un cúbit sin protección: |1⟩, ruido, medida."""
    qc = QuantumCircuit(1, 1)
    qc.x(0)
    qc.append(NOISE, [0])
    qc.measure(0, 0)
    return qc


def protected(plus: bool = False) -> QuantumCircuit:
    data = QuantumRegister(3, "d")
    anc = QuantumRegister(2, "a")
    syndrome = ClassicalRegister(2, "s")
    out = ClassicalRegister(1, "out")
    qc = QuantumCircuit(data, anc, syndrome, out)

    # 1. Codificación: |1⟩ → |111⟩ (o |+⟩ → (|000⟩ + |111⟩)/√2)
    qc.h(data[0]) if plus else qc.x(data[0])
    qc.cx(data[0], data[1])
    qc.cx(data[0], data[2])

    # 2. Ruido: cada cúbit puede estropearse por su cuenta
    for q in data:
        qc.append(NOISE, [q])

    # 3. Síndrome: las paridades d0⊕d1 y d1⊕d2; los datos no los medimos
    qc.cx(data[0], anc[0])
    qc.cx(data[1], anc[0])
    qc.cx(data[1], anc[1])
    qc.cx(data[2], anc[1])
    qc.measure(anc, syndrome)

    # 4. Corrección según el síndrome (s = a1 a0)
    with qc.if_test((syndrome, 0b01)):
        qc.x(data[0])                   # d0 no coincide con d1, pero d1 sí con d2
    with qc.if_test((syndrome, 0b11)):
        qc.x(data[1])                   # d1 no coincide con ninguno
    with qc.if_test((syndrome, 0b10)):
        qc.x(data[2])

    # 5. Decodificación de vuelta a un cúbit y medida
    qc.cx(data[0], data[2])
    qc.cx(data[0], data[1])
    if plus:
        qc.h(data[0])                   # |+⟩ → 0, |−⟩ → 1
    qc.measure(data[0], out)
    return qc


def error_rate(qc: QuantumCircuit, sim: AerSimulator, expected: str) -> float:
    counts = sim.run(qc, shots=SHOTS).result().get_counts()
    wrong = sum(n for key, n in counts.items() if key.split()[0] != expected)
    return wrong / SHOTS


print("   p    sin código   con código   teoría 3p²−2p³")
for p in (0.01, 0.05, 0.10, 0.20, 0.30, 0.50):
    sim = simulator(p)
    raw = error_rate(bare(), sim, "1")
    enc = error_rate(protected(), sim, "1")
    print(f"{p:5.2f}   {raw:9.4f}   {enc:7.4f}   {3 * p**2 - 2 * p**3:9.4f}")

# Error de fase: codificamos |+⟩ e invertimos la fase con una probabilidad del 10 %
sim = simulator(0.10, kind="Z")
print(f"\nerrores de fase, p = 0.10: error lógico {error_rate(protected(plus=True), sim, '0'):.4f}"
      f" (teoría para un número impar de errores de fase 3p(1−p)² + p³ = {3 * 0.1 * 0.9**2 + 0.1**3:.4f})")

# ¿Cuánto cuesta un cúbit lógico en el código de superficie?
# Modelo burdo: error del cúbit lógico por ciclo ε(d) ≈ 0.1 / Λ^((d+1)/2),
# donde Λ es cuántas veces baja el error al pasar de d a d+2 (en Willow, en 2024, Λ ≈ 2.1).
TARGET = 1e-12                          # hace falta para algoritmos con billones de operaciones
print(f"\nobjetivo: {TARGET:g} errores por cúbit lógico y ciclo")
print("   Λ   distancia d   cúbits físicos por cúbit lógico (2d²−1)")
for lam in (2, 4, 10):
    d = 3
    while 0.1 / lam ** ((d + 1) / 2) > TARGET:
        d += 2
    print(f"{lam:4}   {d:11}   {format(2 * d * d - 1, ',').replace(',', ' ')}")
