"""Capítulo 14. La ficha técnica de un procesador de verdad.

Leemos las características del IBM Heron (ibm_marrakesh, 156 cúbits) de la instantánea de calibración
que viene con qiskit-ibm-runtime. No hace falta cuenta: es un backend «falso»
con cifras reales a la fecha de la instantánea.
"""
from statistics import median

from qiskit_ibm_runtime.fake_provider import FakeMarrakesh

backend = FakeMarrakesh()
props = backend.properties()
target = backend.target
qubits = range(backend.num_qubits)

print(f"{backend.name}: {backend.num_qubits} cúbits, instantánea del {props.last_update_date:%d.%m.%Y}")
print("operaciones básicas:", ", ".join(sorted(target.operation_names)))

t1 = median(props.t1(q) for q in qubits) * 1e6
t2 = median(props.t2(q) for q in qubits) * 1e6
print(f"T1 (mediana): {t1:.0f} µs,  T2 (mediana): {t2:.0f} µs")


def stats(name):
    inst = target[name].values()
    return median(i.error for i in inst), median(i.duration for i in inst) * 1e9


for name, label in [("sx", "√X de un cúbit"), ("cz", "CZ de dos cúbits"), ("measure", "medida")]:
    err, ns = stats(name)
    print(f"{label:>16}: error {err:.2%}, duración {format(ns, ',.0f').replace(',', ' ')} ns")

# Pares de cúbits unidos por una CZ: solo hay conexión con los vecinos
pairs = {tuple(sorted(q)) for q in target["cz"]}
print(f"pares con conexión directa: {len(pairs)} de {backend.num_qubits * (backend.num_qubits - 1) // 2} posibles")

# ¿Qué limita la profundidad del circuito: el tiempo de vida o los errores?
cz_err, cz_ns = stats("cz")
print(f"CZ que cabrían dentro de T2: ~{format(t2 * 1000 / cz_ns, ',.0f').replace(',', ' ')}")
for n in (10, 100, 300, 1000):
    print(f"  {n:>4} CZ seguidas sin un solo error: {(1 - cz_err) ** n:.1%}")
