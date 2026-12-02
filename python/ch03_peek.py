"""Capítulo 3. Mirar a escondidas destruye la interferencia.

Tres circuitos con dos puertas H (dos de un cúbit y uno de dos cúbits):
  1. sin mirar                          -> siempre 0 (la interferencia funciona);
  2. medimos entre las dos H            -> 50/50 (la interferencia desaparece);
  3. «espía»: un segundo cúbit memoriza
     a escondidas el valor del primero  -> también 50/50, aunque al espía nadie lo ha medido.
"""
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
from qiskit_aer import AerSimulator

sim = AerSimulator(seed_simulator=7)


def run(qc: QuantumCircuit, shots: int = 1000) -> dict:
    return sim.run(qc, shots=shots).result().get_counts()


# 1. Interferencia honesta: H, H.
clean = QuantumCircuit(1, 1)
clean.h(0)
clean.h(0)
clean.measure(0, 0)

# 2. Miramos a mitad de camino: H, medida, H.
peek = QuantumCircuit(1, 2)
peek.h(0)
peek.measure(0, 1)      # la medida intermedia va a un bit aparte
peek.h(0)
peek.measure(0, 0)

# 3. El espía: el segundo cúbit copia el 0/1 del primero, pero nadie lo lee.
q = QuantumRegister(2, "q")
c = ClassicalRegister(1, "c")
spy = QuantumCircuit(q, c)
spy.h(q[0])
spy.cx(q[0], q[1])      # el espía se apunta por qué camino ha ido el cúbit
spy.h(q[0])
spy.measure(q[0], c[0])  # medimos solo el primer cúbit

print("sin mirar:  ", run(clean))
# en el segundo circuito nos quedamos solo con el bit final (el carácter de la derecha)
final = {}
for bits, n in run(peek).items():
    final[bits[-1]] = final.get(bits[-1], 0) + n
print("mirando:    ", final)
print("con espía:  ", run(spy))
