"""Capítulo 13. Optimización: QAOA para el problema MaxCut.

Un grafo de 6 vértices. Hay que repartir los vértices en dos grupos de forma que el mayor número
posible de aristas una grupos distintos. Comparamos QAOA con la fuerza bruta y con un corte al azar.
"""
from itertools import product
from math import pi

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from scipy.optimize import minimize

EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (0, 3), (1, 4), (2, 5), (0, 2)]
N = 6
STARTS = 20                             # arranques aleatorios del optimizador


def cut(bits: str) -> int:
    """Cuántas aristas quedan cortadas. bits[-1 - v] es el grupo del vértice v (orden de Qiskit)."""
    return sum(bits[-1 - u] != bits[-1 - v] for u, v in EDGES)


# --- Fuerza bruta: 64 variantes ------------------------------------------
all_cuts = {"".join(b): cut("".join(b)) for b in product("01", repeat=N)}
best = max(all_cuts.values())
print(f"aristas: {len(EDGES)}, mejor corte (fuerza bruta): {best}, "
      f"coloraciones óptimas: {sum(v == best for v in all_cuts.values())}")
print(f"corte al azar, de media: {np.mean(list(all_cuts.values())):.2f}")


# --- QAOA ----------------------------------------------------------------
def qaoa(params) -> QuantumCircuit:
    p = len(params) // 2
    gammas, betas = params[:p], params[p:]
    qc = QuantumCircuit(N)
    qc.h(range(N))
    for g, b in zip(gammas, betas):
        for u, v in EDGES:              # «coste»: la fase depende de si la arista está cortada
            qc.rzz(-g, u, v)
        qc.rx(2 * b, range(N))          # «mezcla»
    return qc


def expected_cut(params) -> float:
    probs = Statevector(qaoa(params)).probabilities_dict()
    return sum(p * cut(bits) for bits, p in probs.items())


for p in (1, 2, 3):
    rng = np.random.default_rng(13)
    tries = [minimize(lambda x: -expected_cut(x), rng.uniform(0, pi, 2 * p), method="COBYLA")
             for _ in range(STARTS)]
    res = min(tries, key=lambda r: r.fun)
    probs = Statevector(qaoa(res.x)).probabilities_dict()
    p_best = sum(pr for bits, pr in probs.items() if cut(bits) == best)
    print(f"QAOA p={p}: corte medio {-res.fun:.2f} de {best} "
          f"(ratio {-res.fun / best:.3f}), P(mejor) = {p_best:.3f}")


# --- La heurística clásica más simple: búsqueda local ----------------------
def local_search(rng) -> tuple[int, int]:
    bits = list(rng.choice(["0", "1"], N))
    evals = 0
    improved = True
    while improved:
        improved = False
        for v in range(N):
            cand = bits.copy()
            cand[-1 - v] = "1" if cand[-1 - v] == "0" else "0"
            evals += 1
            if cut("".join(cand)) > cut("".join(bits)):
                bits, improved = cand, True
    return cut("".join(bits)), evals


rng = np.random.default_rng(13)
runs = [local_search(rng) for _ in range(20)]
print(f"\nbúsqueda local, 20 arranques aleatorios: mejor {max(r[0] for r in runs)}, "
      f"ha encontrado el óptimo en {sum(r[0] == best for r in runs)} de 20, "
      f"de media {np.mean([r[1] for r in runs]):.0f} recoloraciones probadas")
