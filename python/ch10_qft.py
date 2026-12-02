"""Capítulo 10. La transformada cuántica de Fourier y la estimación de fase.

1. La QFT encuentra el periodo: un estado de periodo 4 da picos cada 16/4 = 4.
2. El desplazamiento da igual: el mismo periodo con otro comienzo da los mismos picos.
3. Estimación de fase: averiguamos la fase de una puerta con 4 y 5 bits de precisión.
"""
from math import pi

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=10)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    counts = sim.run(transpile(qc, sim), shots=shots).result().get_counts()
    return dict(sorted(counts.items(), key=lambda kv: -kv[1]))


def as_ints(counts: dict) -> dict:
    return {int(k, 2): v for k, v in counts.items()}


# --- 1–2. Periodo --------------------------------------------------------
n = 4                                   # 16 valores de x
for offset in (1, 3):
    qc = QuantumCircuit(n)
    if offset & 1:
        qc.x(0)
    if offset & 2:
        qc.x(1)
    qc.h([2, 3])                        # x = offset, offset+4, offset+8, offset+12
    qc.append(QFTGate(n), range(n))
    qc.measure_all()
    print(f"periodo 4, comienzo {offset}: tras la QFT {as_ints(run(qc))}")


# --- 3. Estimación de fase -----------------------------------------------
def phase_estimation(phi: float, t: int) -> dict:
    """t cúbits de conteo y uno objetivo. U = P(2πφ), su vector propio es |1⟩."""
    qc = QuantumCircuit(t + 1, t)
    qc.x(t)                             # cúbit objetivo en |1⟩
    qc.h(range(t))
    for j in range(t):
        qc.cp(2 * pi * phi * 2 ** j, j, t)   # U elevada a 2^j, controlada por el cúbit j
    qc.append(QFTGate(t).inverse(), range(t))
    qc.measure(range(t), range(t))
    return run(qc)


print()
for phi, t in [(5 / 16, 4), (1 / 3, 5)]:
    counts = phase_estimation(phi, t)
    top = list(counts.items())[:3]
    shown = ", ".join(f"{k} → {int(k, 2)}/{2 ** t} = {int(k, 2) / 2 ** t:.4f} ({v})" for k, v in top)
    print(f"φ = {phi:.4f}, {t} bits: {shown}")
