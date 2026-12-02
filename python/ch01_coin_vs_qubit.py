"""Capítulo 1. Moneda contra cúbit.

Lanza una moneda honesta dos veces seguidas y el resultado será aleatorio.
«Lanza» dos veces seguidas un cúbit que empieza en |0⟩ (la puerta H dos veces)
y en un circuito ideal saldrá 0. Siempre. (Si lo mides entre las dos H,
vuelve el 50/50: ver el capítulo 3.)
La diferencia es que el cúbit, en vez de probabilidades, tiene amplitudes, y las
amplitudes saben anularse entre sí.
"""
import random

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

SHOTS = 1000

# --- Moneda clásica: dos lanzamientos seguidos --------------------------
random.seed(42)
coin = {"0": 0, "1": 0}
for _ in range(SHOTS):
    side = random.choice("01")    # primer lanzamiento
    side = random.choice("01")    # segundo lanzamiento: el primero ya está olvidado
    coin[side] += 1
print("moneda, dos lanzamientos:", coin)

# --- Cúbit: un «lanzamiento» -------------------------------------------
one = QuantumCircuit(1)
one.h(0)
one.measure_all()

# --- Cúbit: dos «lanzamientos» seguidos --------------------------------
two = QuantumCircuit(1)
two.h(0)
two.h(0)
two.measure_all()

sim = AerSimulator(seed_simulator=42)
print("cúbit, una H:            ", sim.run(one, shots=SHOTS).result().get_counts())
print("cúbit, dos H:            ", sim.run(two, shots=SHOTS).result().get_counts())
