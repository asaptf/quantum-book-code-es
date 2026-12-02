"""Capítulo 7. Interferencia.

1. Un interferómetro con un solo cúbit: H, fase, H. Probabilidad de cero = cos²(φ/2).
2. El detector de bombas de Elitzur–Vaidman: saber que la bomba funciona sin hacerla estallar.
3. Cinco cúbits, 32 caminos: con las fases bien puestas queda una sola respuesta.
4. Los mismos 32 caminos con fases al azar: ruido.
5. Fuga de «qué camino»: la interferencia desaparece aunque nadie haya medido nada.
"""
import cmath
import random
from math import cos, pi

from qiskit import QuantumCircuit
from qiskit.circuit.library import DiagonalGate
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=7)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


# --- 1. Interferómetro con un cúbit --------------------------------------
print("fase φ   P(0) en simulador    teoría cos²(φ/2)")
for k in range(5):
    phi = k * pi / 4
    qc = QuantumCircuit(1)
    qc.h(0)               # partimos el «haz» en dos caminos
    qc.p(phi, 0)          # retrasamos uno de los caminos una fase φ
    qc.h(0)               # juntamos los caminos otra vez
    qc.measure_all()
    p0 = run(qc, shots=4000).get("0", 0) / 4000
    print(f"{45 * k:>4}°   {p0:.3f}                {cos(phi / 2) ** 2:.3f}")

# --- 2. La bomba de Elitzur–Vaidman --------------------------------------
# El camino 1 lo tapa la bomba: si el fotón va por ahí, la bomba lo «mide» y estalla.
# El bit c0 dice si ha saltado la bomba; el bit c1, qué detector ha hecho clic a la salida.
def bomb_test(live: bool) -> dict:
    qc = QuantumCircuit(1, 2)
    qc.h(0)
    if live:
        qc.measure(0, 0)  # bomba de verdad = medida en mitad del circuito
    qc.h(0)
    qc.measure(0, 1)
    return run(qc, shots=4000)

print("\nbomba de pega:  ", bomb_test(live=False))
print("bomba de verdad:", bomb_test(live=True))

# --- 3. Cinco cúbits, fases correctas ------------------------------------
SECRET = "10110"
n = len(SECRET)
qc = QuantumCircuit(n)
qc.h(range(n))                         # 32 caminos con la misma amplitud
for i, bit in enumerate(reversed(SECRET)):
    if bit == "1":
        qc.z(i)                        # un menos en los caminos donde este cúbit vale 1
qc.h(range(n))                         # juntamos los caminos
qc.measure_all()
print("\nfases correctas:", run(qc))

# --- 4. Los mismos 32 caminos con fases al azar --------------------------
random.seed(2026)
phases = [random.uniform(0, 2 * pi) for _ in range(2 ** n)]
qc = QuantumCircuit(n)
qc.h(range(n))
qc.append(DiagonalGate([cmath.exp(1j * t) for t in phases]), range(n))
qc.h(range(n))
qc.measure_all()
counts = run(qc)
top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
print(f"fases al azar: {len(counts)} respuestas distintas, las más frecuentes {top}")

# --- 5. Fuga de información sobre el camino ------------------------------
# El cúbit 1 es el «entorno». Si el fotón va por el camino 1, el entorno gira un poco,
# un ángulo θ. El entorno NO lo medimos.
print("\nfuga θ     P(0)    teoría (1 + cos(θ/2)) / 2")
for k in (0, 1, 2, 4):
    theta = k * pi / 4
    qc = QuantumCircuit(2, 1)
    qc.h(0)
    qc.cry(theta, 0, 1)                # el camino 1 deja huella en el entorno
    qc.h(0)
    qc.measure(0, 0)
    p0 = run(qc, shots=4000).get("0", 0) / 4000
    print(f"{45 * k:>6}°   {p0:.3f}   {(1 + cos(theta / 2)) / 2:.3f}")
