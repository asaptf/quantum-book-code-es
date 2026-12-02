"""Capítulo 19. Cuándo compensa la aceleración cuántica.

Un modelo al estilo de Babbush y coautores (PRX Quantum, 2021), con cifras muy orientativas:
  - el algoritmo clásico necesita S pasos, y cada paso dura 1 ns en un núcleo;
  - el cuántico necesita S^(1/d) pasos (d = 2 es la aceleración cuadrática, como la de Grover),
    pero cada paso con corrección de errores dura 1 ms;
  - lo clásico se paraleliza en P núcleos de forma ideal; ordenador cuántico hay uno solo.
Buscamos el punto de empate: S · 1 ns / P = S^(1/d) · 1 ms.
Las tres cifras son supuestos del ejemplo, no propiedades de máquinas concretas.
"""
CLASSICAL_STEP = 1e-9          # s
QUANTUM_STEP = 1e-3            # s
YEAR = 365 * 24 * 3600


def human(seconds: float) -> str:
    for unit, size in [("años", YEAR), ("días", 86400), ("h", 3600), ("min", 60), ("s", 1)]:
        if seconds >= size:
            return f"{format(seconds / size, ',.1f').replace(',', ' ')} {unit}"
    return f"{seconds * 1000:.1f} ms"


print(f"{'aceleración':<18}{'núcleos':>10}        tiempo hasta el punto de empate")
for cores in (1, 10_000):
    for d in (2, 3, 4):
        slowdown = QUANTUM_STEP / (CLASSICAL_STEP / cores)
        steps = slowdown ** (d / (d - 1))          # solución de S^(1 − 1/d) = slowdown
        t = steps * CLASSICAL_STEP / cores
        name = {2: "cuadrática", 3: "cúbica", 4: "de cuarto grado"}[d]
        print(f"{name:<18}{format(cores, ',').replace(',', ' '):>10}        {human(t)}")
