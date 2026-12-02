"""Primer programa cuántico: un par de Bell.

Dos cúbits se entrelazan y al medirlos siempre coinciden:
o los dos dan 0 o los dos dan 1, más o menos a partes iguales.
"""
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

qc = QuantumCircuit(2)
qc.h(0)          # cúbit 0, a superposición
qc.cx(0, 1)      # entrelazamos el cúbit 1 con el cúbit 0
qc.measure_all()

print(qc.draw())

counts = AerSimulator().run(qc, shots=1000, seed_simulator=42).result().get_counts()
print(counts)
