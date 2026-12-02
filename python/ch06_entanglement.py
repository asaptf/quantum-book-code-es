"""Capítulo 6. Entrelazamiento.

1. Par de Bell: los cúbits siempre coinciden.
2. El orden de los bits en Qiskit: el cúbit 0 va a la derecha.
3. El entrelazamiento no es telepatía: Bob no ve lo que ha hecho Alice.
4. El juego CHSH: el equipo cuántico gana más veces de lo que puede cualquier equipo clásico.
"""
from math import pi

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=11)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


def bell() -> QuantumCircuit:
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    return qc


# --- 1. Par de Bell -------------------------------------------------------
qc = bell()
qc.measure_all()
print("par de Bell:", run(qc))

# --- 2. El orden de los bits ---------------------------------------------
order = QuantumCircuit(2)
order.x(0)                       # un uno solo en el cúbit 0
order.measure_all()
print("X en el cúbit 0:", run(order))

# --- 3. Sin señal --------------------------------------------------------
# Alice (cúbit 0) mide tal cual o «en otra base» (una H antes de
# medir). Bob (cúbit 1) siempre mide tal cual y solo mira su bit.
for alice_basis in ["Z", "X"]:
    qc = bell()
    if alice_basis == "X":
        qc.h(0)
    qc.measure_all()
    bob = {"0": 0, "1": 0}
    for bits, n in run(qc, shots=20_000).items():
        bob[bits[0]] += n            # el bit de Bob es el carácter de la izquierda (cúbit 1)
    print(f"Alice mide en la base {alice_basis}: Bob ve {bob}")

# --- 4. El juego CHSH ----------------------------------------------------
# El árbitro le da a Alice un bit x y a Bob un bit y. Sin hablar entre ellos, responden con los bits a y b.
# Ganan si a XOR b == x AND y.
ALICE = {0: 0.0, 1: pi / 4}          # ángulo del «polarizador» de Alice para x = 0, 1
BOB = {0: pi / 8, 1: -pi / 8}        # ángulo de Bob para y = 0, 1
SHOTS = 5_000

wins = total = 0
for x in (0, 1):
    for y in (0, 1):
        qc = bell()
        qc.ry(-2 * ALICE[x], 0)       # giramos para medir con el ángulo que toca
        qc.ry(-2 * BOB[y], 1)
        qc.measure_all()
        for bits, n in run(qc, shots=SHOTS).items():
            b, a = int(bits[0]), int(bits[1])
            if (a ^ b) == (x & y):
                wins += n
        total += SHOTS
print(f"\nCHSH, estrategia cuántica:   {wins / total:.3f}")

# La mejor estrategia clásica: los dos responden siempre 0. Solo pierden cuando x = y = 1.
classical = sum(1 for x in (0, 1) for y in (0, 1) if (0 ^ 0) == (x & y)) / 4
print(f"CHSH, la mejor clásica:      {classical:.3f}")
