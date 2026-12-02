"""Capítulo 11. El algoritmo de Shor.

1. El esqueleto clásico: factorizar se reduce a buscar un periodo.
2. La parte cuántica para N = 15, a = 7: la estimación de fase encuentra el periodo.
   El circuito que multiplica por 7 módulo 15 está montado a mano para este caso: es
   la misma «trampa» de las demos pequeñas de la que habla el texto.
3. El remate clásico: fracciones continuas y MCD.
"""
from fractions import Fraction
from math import gcd

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate
from qiskit_aer import AerSimulator


# --- 1. El esqueleto clásico ---------------------------------------------
def order_classically(a: int, n: int) -> int:
    """El menor r > 0 tal que a^r ≡ 1 (mod n). Fuerza bruta: exponencialmente lento."""
    assert gcd(a, n) == 1, "ya tenemos un divisor común de a y n, el periodo no hace falta"
    r, x = 1, a % n
    while x != 1:
        x = x * a % n
        r += 1
    return r


def factor_from_order(a: int, r: int, n: int):
    if r % 2:
        return None                     # periodo impar: probamos con otro a
    y = pow(a, r // 2, n)
    if y in (1, n - 1):
        return None                     # a^(r/2) ≡ ±1: tampoco ha habido suerte
    p = gcd(y - 1, n)                   # ahora el divisor seguro que no es trivial
    return p, n // p


for n, a in [(15, 7), (21, 2), (1007, 3)]:
    r = order_classically(a, n)
    print(f"N = {n:<5} a = {a}: periodo {r:<3} → factores {factor_from_order(a, r, n)}")


# --- 2. La parte cuántica: N = 15, a = 7 ---------------------------------
N, A = 15, 7
T = 8                                   # cúbits de conteo


def mult_7_mod_15() -> QuantumCircuit:
    """Multiplicación por 7 módulo 15 en 4 cúbits (correcta para los números 1..14)."""
    u = QuantumCircuit(4, name="×7 mod 15")
    u.swap(0, 1)
    u.swap(1, 2)
    u.swap(2, 3)
    u.x(range(4))
    return u


qc = QuantumCircuit(T + 4, T)
qc.x(T)                                 # registro de trabajo = 1
qc.h(range(T))
step = mult_7_mod_15().to_gate()
for j in range(T):
    power = QuantumCircuit(4, name=f"×7^{2 ** j}")
    for _ in range(2 ** j % 4 or 4):    # 7^4 ≡ 1, así que las potencias se repiten
        power.append(step, range(4))
    qc.append(power.to_gate().control(), [j] + list(range(T, T + 4)))
qc.append(QFTGate(T).inverse(), range(T))
qc.measure(range(T), range(T))

sim = AerSimulator(seed_simulator=11)
counts = sim.run(transpile(qc, sim), shots=1000).result().get_counts()
print(f"\nestimación de fase, {T} cúbits: {dict(sorted(counts.items()))}")

# --- 3. El remate clásico ------------------------------------------------
print()
for bits, hits in sorted(counts.items()):
    k = int(bits, 2)
    frac = Fraction(k, 2 ** T).limit_denominator(N)
    r = frac.denominator
    ok = pow(A, r, N) == 1
    result = factor_from_order(A, r, N) if ok else None
    print(f"k = {k:>3}: {k}/{2 ** T} ≈ {str(frac):<4} → r = {r}  "
          f"{'7^r ≡ 1, factores ' + str(result) if result else 'no vale, lo lanzamos otra vez'}")
