"""Capítulo 9. El algoritmo de Grover.

1. Grover con tres cúbits: encontrar la cadena marcada entre ocho.
2. Cuántas iteraciones hacen falta: si te pasas, la respuesta «se pasa de cocción».
3. Cuánto se gana con N grandes: la raíz cuadrada, y nada más.
"""
from math import asin, floor, pi, sin, sqrt

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=9)
MARKED = "101"
n = len(MARKED)
assert n == 3, "el oráculo y el difusor de abajo están montados con CCX y valen justo para tres cúbits"


def oracle() -> QuantumCircuit:
    """Pone un menos delante de la cadena MARKED y no toca nada más."""
    o = QuantumCircuit(n, name="oráculo")
    zeros = [i for i, b in enumerate(reversed(MARKED)) if b == "0"]
    if zeros:
        o.x(zeros)                  # convertimos MARKED en 111
    o.h(n - 1)
    o.ccx(0, 1, n - 1)              # CCZ = un menos en 111
    o.h(n - 1)
    if zeros:
        o.x(zeros)                  # lo dejamos como estaba
    return o


def diffuser() -> QuantumCircuit:
    """Reflexión respecto a la media: 2|s⟩⟨s| − I.

    Este circuito da en realidad I − 2|s⟩⟨s|, es decir, lo mismo con un factor global −1.
    La fase global no afecta a las probabilidades, así que no la corregimos.
    """
    d = QuantumCircuit(n, name="difusor")
    d.h(range(n))
    d.x(range(n))
    d.h(n - 1)
    d.ccx(0, 1, n - 1)
    d.h(n - 1)
    d.x(range(n))
    d.h(range(n))
    return d


def grover(iterations: int) -> QuantumCircuit:
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for _ in range(iterations):
        qc.compose(oracle(), inplace=True)
        qc.compose(diffuser(), inplace=True)
    return qc


# --- 1. Una ejecución con el número óptimo de iteraciones -----------------
qc = grover(2)
qc.measure_all()
print("Grover, 2 iteraciones:", sim.run(qc, shots=1000).result().get_counts())

# --- 2. Probabilidad de encontrar la respuesta según el número de iteraciones ---
print("\niters.     P(encontrar 101)")
for k in range(7):
    p = Statevector(grover(k)).probabilities_dict().get(MARKED, 0)
    print(f"{k:>5}      {p:.3f}  {'█' * round(p * 40)}")

# --- 3. N grandes ---------------------------------------------------------
print("\n      N            clásico ~N/2       Grover ~(π/4)√N")
for bits in (10, 20, 40, 64, 128):
    N = 2 ** bits
    k = floor(pi / 4 * sqrt(N))
    print(f"2^{bits:<4}   {N / 2:>18.3g}   {k:>18.3g}")

theta = asin(1 / sqrt(2 ** n))
print(f"\nteoría para N = 8: sin²(5θ) = {sin(5 * theta) ** 2:.3f} con 2 iteraciones")
