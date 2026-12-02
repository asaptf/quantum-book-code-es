"""Capítulo 12. Simular la naturaleza: VQE para la molécula de hidrógeno.

Hamiltoniano del H₂ con longitud de enlace 0.735 Å en la base STO-3G, tras el mapeo a dos cúbits
(parity mapping con reducción de dos cúbits): los coeficientes estándar de los materiales
didácticos de Qiskit. Energías en hartrees, sin la repulsión entre núcleos.
"""
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import Parameter
from qiskit.primitives import StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp
from qiskit_aer import AerSimulator
from scipy.optimize import minimize

H = SparsePauliOp.from_list([
    ("II", -1.052373245772859),
    ("IZ", 0.39793742484318045),
    ("ZI", -0.39793742484318045),
    ("ZZ", -0.01128010425623538),
    ("XX", 0.18093119978423156),
])
NUCLEAR_REPULSION = 0.7199689944489797
CHEMICAL_ACCURACY = 0.0016             # 1 kcal/mol ≈ 1.6 milihartrees

# --- La respuesta exacta: basta con diagonalizar una matriz 4×4 ------------
exact = np.linalg.eigvalsh(H.to_matrix())[0]
print(f"energía exacta del estado fundamental: {exact:.6f} Ha")

# --- Ansatz: un solo mando θ ---------------------------------------------
theta = Parameter("θ")
ansatz = QuantumCircuit(2)
ansatz.x(0)                            # aproximación de Hartree–Fock: |01⟩
ansatz.ry(theta, 1)
ansatz.cx(1, 0)                        # cos(θ/2)|01⟩ + sin(θ/2)|10⟩

estimator = StatevectorEstimator()
calls = []


def energy(params) -> float:
    result = estimator.run([(ansatz, H, [params[0]])]).result()[0]
    e = float(result.data.evs)
    calls.append(e)
    return e


print(f"energía de Hartree–Fock (θ = 0):       {energy([0.0]):.6f} Ha")

# --- Bucle variacional: el optimizador clásico gira el mando --------------
calls.clear()
res = minimize(energy, x0=[0.5], method="COBYLA", options={"maxiter": 60})
print(f"VQE: θ = {res.x[0]:.4f}, energía {res.fun:.6f} Ha en {len(calls)} llamadas")
print(f"error de VQE: {abs(res.fun - exact) * 1000:.4f} mHa (la precisión química es 1.6 mHa)")
print(f"con la repulsión entre núcleos: {res.fun + NUCLEAR_REPULSION:.6f} Ha")
print("primeros pasos del optimizador:", ", ".join(f"{e:.4f}" for e in calls[:6]))

# --- Y en hardware: la energía hay que estimarla a base de disparos -------
# Los términos II, IZ, ZI y ZZ se miden en la base habitual; el término XX, tras una H en cada cúbit.
sim = AerSimulator()
best = ansatz.assign_parameters({theta: res.x[0]})
z_circ = best.measure_all(inplace=False)
x_circ = best.copy()
x_circ.h([0, 1])
x_circ.measure_all()
c = dict(zip(H.paulis.to_labels(), H.coeffs.real))


def sign(bits: str, qubits) -> int:
    return (-1) ** sum(int(bits[-1 - q]) for q in qubits)


def energy_from_shots(shots: int, seed: int) -> float:
    zc = sim.run(z_circ, shots=shots, seed_simulator=seed).result().get_counts()
    xc = sim.run(x_circ, shots=shots, seed_simulator=seed + 1000).result().get_counts()
    e = c["II"]
    for bits, n in zc.items():
        e += n / shots * (c["IZ"] * sign(bits, [0]) + c["ZI"] * sign(bits, [1]) + c["ZZ"] * sign(bits, [0, 1]))
    for bits, n in xc.items():
        e += n / shots * c["XX"] * sign(bits, [0, 1])
    return e


print()
for shots in (100, 1_000, 10_000, 100_000):
    runs = [energy_from_shots(shots, seed) for seed in range(30)]
    print(f"disparos por base {shots:>7}: media {np.mean(runs):.4f} Ha, dispersión ±{np.std(runs) * 1000:5.2f} mHa")
