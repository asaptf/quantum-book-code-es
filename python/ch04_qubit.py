"""Capítulo 4. El cúbit por dentro: amplitudes, probabilidades y disparos.

El simulador sabe hacer algo que un ordenador cuántico de verdad no puede:
enseñar las amplitudes directamente. Aprovechamos mientras se pueda.
"""
from math import degrees, pi, sin

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator


def show(name: str, qc: QuantumCircuit) -> None:
    sv = Statevector.from_instruction(qc)
    a0, a1 = sv.data           # en nuestros ejemplos las amplitudes son reales,
                               # así que imprimimos solo .real
    p0, p1 = sv.probabilities()
    print(f"{name:10} amplitudes: {a0.real:+.3f}, {a1.real:+.3f}   "
          f"probabilidades: {p0:.3f}, {p1:.3f}")


zero = QuantumCircuit(1)                 # |0⟩: así empieza el cúbit

plus = QuantumCircuit(1)
plus.h(0)                                # H|0⟩: «más»

minus = QuantumCircuit(1)
minus.x(0)
minus.h(0)                               # H|1⟩: «menos»

THETA = 2 * pi / 3                       # 120°: una «moneda trucada»; prueba con otros ángulos
EXPECTED = sin(THETA / 2) ** 2           # probabilidad teórica de sacar un uno
tilted = QuantumCircuit(1)
tilted.ry(THETA, 0)

for name, qc in [("|0⟩", zero), ("H|0⟩", plus), ("H|1⟩", minus), (f"Ry({degrees(THETA):.0f}°)", tilted)]:
    show(name, qc)

# --- ¿Cuántos disparos hacen falta para conocer la probabilidad? --------
print()
measured = tilted.copy()
measured.measure_all()
sim = AerSimulator(seed_simulator=1)
for shots in [10, 100, 1_000, 10_000, 100_000]:
    counts = sim.run(measured, shots=shots).result().get_counts()
    estimate = counts.get("1", 0) / shots
    print(f"disparos: {shots:>7}   estimación P(1) = {estimate:.4f}   error = {abs(estimate - EXPECTED):.4f}")
