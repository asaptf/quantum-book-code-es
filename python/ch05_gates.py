"""Capítulo 5. Puertas como rotaciones.

1. La fase no se ve al medir, pero H la hace visible.
2. H·Z·H es lo mismo que X.
3. Un intento de «copiar» un cúbit con CNOT.
4. En qué convierte el transpilador nuestras puertas en hardware de verdad.
"""
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Operator, Statevector
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=5)


def counts(qc: QuantumCircuit) -> dict:
    m = qc.copy()
    m.measure_all()
    return sim.run(m, shots=1000).result().get_counts()


# --- 1. La fase invisible ------------------------------------------------
plus = QuantumCircuit(1)
plus.h(0)                       # |+⟩

minus = QuantumCircuit(1)
minus.h(0)
minus.z(0)                      # Z le cambia el signo a |1⟩: |+⟩ → |−⟩

print("|+⟩ medimos directamente:", counts(plus))
print("|−⟩ medimos directamente:", counts(minus))

plus_x = plus.copy()
plus_x.h(0)                     # miramos «en otra base»
minus_x = minus.copy()
minus_x.h(0)
print("|+⟩ tras H:              ", counts(plus_x))
print("|−⟩ tras H:              ", counts(minus_x))

# --- 2. H Z H == X -----------------------------------------------------
hzh = QuantumCircuit(1)
hzh.h(0)
hzh.z(0)
hzh.h(0)
x = QuantumCircuit(1)
x.x(0)
print("\nH·Z·H coincide con X:", Operator(hzh).equiv(Operator(x)))

# --- 3. Intento de clonación ------------------------------------------
clone = QuantumCircuit(2)
clone.h(0)                      # el original: |+⟩ en el cúbit 0
clone.cx(0, 1)                  # lo «copiamos» al cúbit 1

wanted = QuantumCircuit(2)
wanted.h(0)
wanted.h(1)                     # lo que nos gustaría obtener: |+⟩|+⟩

def amps(qc: QuantumCircuit) -> dict:
    """Amplitudes no nulas como {'00': 0.707, ...} (aquí son reales)."""
    return {str(k): float(round(v.real, 3)) for k, v in Statevector.from_instruction(qc).to_dict().items()}


print("\nha salido:", amps(clone))
print("queríamos:", amps(wanted))

# --- 4. Lo que ve el hardware ------------------------------------------
native = transpile(hzh, basis_gates=["rz", "sx", "x", "cz"], optimization_level=0)
print("\nH·Z·H con las puertas «nativas» de IBM:")
print(native.draw())
print("tras optimizar:")
print(transpile(hzh, basis_gates=["rz", "sx", "x", "cz"], optimization_level=3).draw())
