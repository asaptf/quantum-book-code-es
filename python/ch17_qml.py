"""Capítulo 17. Un clasificador cuántico diminuto y una comparación honesta.

El problema: puntos en el plano; clase 1, dentro de un círculo; clase 0, en el anillo de alrededor.
Comparamos tres modelos:
  1. regresión logística sobre (x, y): frontera lineal, el círculo le queda grande;
  2. la misma regresión sobre (x, y, x², y²): una línea de «ingeniería de características»;
  3. un clasificador cuántico variacional de dos cúbits con recarga de datos.
"""
from math import pi

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.primitives import StatevectorEstimator
from qiskit.quantum_info import SparsePauliOp
from scipy.optimize import minimize

rng = np.random.default_rng(17)


def make_data(n):
    """La mitad de los puntos en el círculo r < 0.5 y la otra mitad en el anillo 0.7 < r < 1."""
    inner, outer = n // 2, n - n // 2
    r = np.concatenate([rng.uniform(0, 0.5, inner), rng.uniform(0.7, 1.0, outer)])
    phi = rng.uniform(0, 2 * pi, n)
    X = np.column_stack([r * np.cos(phi), r * np.sin(phi)])
    y = np.concatenate([np.ones(inner), np.zeros(outer)])
    return X, y


X_train, y_train = make_data(80)
X_test, y_test = make_data(200)


# --- 1–2. Regresión logística: veinte líneas de numpy --------------------
def train_logistic(F, y, steps=3000, lr=0.5):
    F = np.column_stack([F, np.ones(len(F))])         # + término independiente
    w = np.zeros(F.shape[1])
    for _ in range(steps):
        p = 1 / (1 + np.exp(-F @ w))
        w -= lr * F.T @ (p - y) / len(y)              # descenso de gradiente
    return w


def predict_logistic(w, F):
    F = np.column_stack([F, np.ones(len(F))])
    return (F @ w > 0).astype(float)


def squares(X):
    return np.column_stack([X, X ** 2])


w_lin = train_logistic(X_train, y_train)
w_sq = train_logistic(squares(X_train), y_train)
acc_lin = np.mean(predict_logistic(w_lin, X_test) == y_test)
acc_sq = np.mean(predict_logistic(w_sq, squares(X_test)) == y_test)


# --- 3. El clasificador cuántico -----------------------------------------
LAYERS = 3
x = ParameterVector("x", 2)                           # datos de entrada
theta = ParameterVector("θ", 4 * LAYERS)              # pesos entrenables

qc = QuantumCircuit(2)
for layer in range(LAYERS):
    qc.ry(pi * x[0], 0)                               # cargamos los datos...
    qc.ry(pi * x[1], 1)
    t = theta[4 * layer: 4 * layer + 4]
    qc.ry(t[0], 0)                                    # ...y giramos con los ángulos entrenables
    qc.ry(t[1], 1)
    qc.cz(0, 1)
    qc.rx(t[2], 0)
    qc.rx(t[3], 1)
# Orden de los parámetros en el circuito: primero x, luego θ (Qiskit ordena por nombre).
# El último rx del cúbit 1 va después de la última CZ y no afecta a ⟨Z₀⟩:
# sobre el papel hay 12 ángulos, trabajan 11.
EFFECTIVE = len(theta) - 1
order = list(qc.parameters)

estimator = StatevectorEstimator()
Z0 = SparsePauliOp("IZ")                              # ⟨Z⟩ en el cúbit 0
calls = 0          # cuántas veces hemos evaluado el circuito (una evaluación por punto)
batches = 0        # cuántas veces hemos llamado al Estimator


def scores(weights, X):
    """⟨Z₀⟩ para cada punto: +1, clase 1 con seguridad; −1, clase 0 con seguridad."""
    global calls, batches
    calls += len(X)
    batches += 1
    values = {p: None for p in order}
    rows = []
    for point in X:
        for i, p in enumerate(theta):
            values[p] = weights[i]
        values[x[0]], values[x[1]] = point
        rows.append([values[p] for p in order])
    return estimator.run([(qc, Z0, np.array(rows))]).result()[0].data.evs


def loss(weights):
    s = scores(weights, X_train)
    return np.mean((s - (2 * y_train - 1)) ** 2)      # etiqueta 1 → +1, etiqueta 0 → −1


best = min((minimize(loss, rng.uniform(0, 2 * pi, len(theta)), method="COBYLA",
                     options={"maxiter": 400}) for _ in range(3)), key=lambda r: r.fun)
train_calls, train_batches = calls, batches
acc_q = np.mean((scores(best.x, X_test) > 0) == y_test)

print(f"entrenamiento: {len(X_train)} puntos, prueba: {len(X_test)} puntos")
print(f"regresión logística sobre (x, y):          acierto {acc_lin:.0%}, parámetros {len(w_lin)}")
print(f"regresión logística sobre (x, y, x², y²):  acierto {acc_sq:.0%}, parámetros {len(w_sq)}")
print(f"clasificador cuántico, 2 cúbits, {LAYERS} capas: acierto {acc_q:.0%}, "
      f"parámetros {len(theta)} (influyen en la respuesta {EFFECTIVE})")
print(f"evaluaciones del circuito en el entrenamiento: {format(train_calls, ',').replace(',', ' ')} ({format(train_batches, ',').replace(',', ' ')} llamadas al Estimator, "
      f"exactas, sin disparos);\n  en hardware, a ~1000 disparos por evaluación, serían {format(train_calls * 1000, ',').replace(',', ' ')} disparos")
