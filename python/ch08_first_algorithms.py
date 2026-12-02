"""Capítulo 8. Primeros algoritmos y oráculos.

1. Retroceso de fase: CNOT no cambia el cúbit objetivo, sino la fase del de control.
2. Deutsch: función de un bit constante o balanceada, con una sola llamada.
3. Deutsch–Jozsa con 4 bits.
4. Bernstein–Vazirani: la cadena secreta con una llamada en vez de n.
5. Simon: el periodo oculto de una función.
"""
from itertools import product

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=8)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


# --- 1. Retroceso de fase ------------------------------------------------
qc = QuantumCircuit(2, 1)
qc.h(0)                 # cúbit de control en |+⟩
qc.x(1)
qc.h(1)                 # cúbit objetivo en |−⟩
qc.cx(0, 1)             # «invierte el objetivo si el de control = 1»
qc.h(0)
qc.measure(0, 0)        # miramos el cúbit DE CONTROL
print("retroceso de fase, cúbit de control:", run(qc))


# --- 2. Deutsch ----------------------------------------------------------
# Oráculo U_f: |x⟩|y⟩ → |x⟩|y ⊕ f(x)⟩. El cúbit 0 es la entrada x; el cúbit 1, la respuesta y.
def deutsch_oracle(kind: str) -> QuantumCircuit:
    o = QuantumCircuit(2, name=kind)
    if kind == "f(x) = 1":
        o.x(1)
    elif kind == "f(x) = x":
        o.cx(0, 1)
    elif kind == "f(x) = NO x":
        o.cx(0, 1)
        o.x(1)
    return o                                    # "f(x) = 0": no hacemos nada


print()
for kind in ["f(x) = 0", "f(x) = 1", "f(x) = x", "f(x) = NO x"]:
    qc = QuantumCircuit(2, 1)
    qc.x(1)
    qc.h([0, 1])
    qc.compose(deutsch_oracle(kind), inplace=True)   # UNA sola llamada a la función
    qc.h(0)
    qc.measure(0, 0)
    verdict = "constante" if run(qc) == {"0": 1000} else "balanceada"
    print(f"Deutsch, {kind:<12} → {verdict}")


# --- 3. Deutsch–Jozsa ----------------------------------------------------
N = 4


def dj_oracle(kind: str) -> QuantumCircuit:
    o = QuantumCircuit(N + 1)
    if kind == "constante":
        o.x(N)                                  # f(x) = 1 para todo x
    else:
        for i in (0, 2, 3):                     # f(x) = x0 ⊕ x2 ⊕ x3: justo la mitad son unos
            o.cx(i, N)
    return o


print()
for kind in ["constante", "balanceada"]:
    qc = QuantumCircuit(N + 1, N)
    qc.x(N)
    qc.h(range(N + 1))
    qc.compose(dj_oracle(kind), inplace=True)
    qc.h(range(N))
    qc.measure(range(N), range(N))
    print(f"Deutsch–Jozsa, {kind}: {run(qc)}")


# --- 4. Bernstein–Vazirani -----------------------------------------------
SECRET = "101101"
n = len(SECRET)


def bv_oracle(secret: str) -> QuantumCircuit:
    """f(x) = s·x mod 2. Desde fuera es una caja negra."""
    o = QuantumCircuit(len(secret) + 1, name="oráculo")
    for i, bit in enumerate(reversed(secret)):
        if bit == "1":
            o.cx(i, len(secret))
    return o


qc = QuantumCircuit(n + 1, n)
qc.x(n)
qc.h(range(n + 1))
qc.compose(bv_oracle(SECRET), inplace=True)          # una sola llamada
qc.h(range(n))
qc.measure(range(n), range(n))
print(f"\nBernstein–Vazirani, una llamada: {run(qc)}")


# --- 5. Simon ------------------------------------------------------------
# f(x) = f(x ⊕ s) para una cadena oculta s. En clásico hacen falta ~2^(n/2) llamadas;
# en cuántico, unas n.
S = "110"
m = len(S)


def simon_oracle(s: str) -> QuantumCircuit:
    """Oráculo de Simon para una cadena s no nula."""
    m = len(s)
    o = QuantumCircuit(2 * m, name="oráculo")
    for i in range(m):
        o.cx(i, m + i)                          # copiamos x al segundo registro
    k = s[::-1].index("1")                      # primer cúbit donde s tiene un uno
    for i, bit in enumerate(reversed(s)):
        if bit == "1":
            o.cx(k, m + i)                      # pegamos x con x ⊕ s
    return o


qc = QuantumCircuit(2 * m, m)
qc.h(range(m))
qc.compose(simon_oracle(S), inplace=True)
qc.h(range(m))
qc.measure(range(m), range(m))
counts = run(qc, shots=20)
ys = sorted(counts)
print(f"\nSimon, 20 ejecuciones, valores de y obtenidos: {ys}")


def dot(a: str, b: str) -> int:
    return sum(int(p) * int(q) for p, q in zip(a, b)) % 2


candidates = ["".join(bits) for bits in product("01", repeat=m) if "1" in bits]
found = [s for s in candidates if all(dot(s, y) == 0 for y in ys)]
print(f"cadenas s para las que y·s = 0 con todos los y: {found}")
