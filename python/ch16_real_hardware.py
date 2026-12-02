"""Capítulo 16. Ejecutamos en un ordenador cuántico de IBM de verdad.

Tres circuitos: un par de Bell, un GHZ de cinco cúbits en la base habitual y un GHZ con comprobación
de paridad en la base X. Un solo trabajo (job) en un procesador de verdad, más los mismos circuitos
en un simulador ideal y en un simulador con el modelo de ruido del procesador.

Sin flags el script no envía nada: los resultados del hardware los saca de
data/ch16_hardware.json (si el archivo no existe, la columna «hardware» se omite).
Un job nuevo al procesador solo se envía si lo pides de forma explícita:

    python ch16_real_hardware.py --hardware

Para enviarlo hace falta una cuenta de IBM Quantum guardada (ver el Apéndice C).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeMarrakesh

N = 5
SHOTS = 4000
DATA = Path(__file__).parent / "data" / "ch16_hardware.json"


def bell() -> QuantumCircuit:
    qc = QuantumCircuit(2, name="bell")
    qc.h(0)
    qc.cx(0, 1)
    qc.measure_all()
    return qc


def ghz(n: int = N, x_basis: bool = False) -> QuantumCircuit:
    qc = QuantumCircuit(n, name="ghz_x" if x_basis else "ghz_z")
    qc.h(0)
    for i in range(n - 1):
        qc.cx(i, i + 1)
    if x_basis:
        qc.h(range(n))              # medimos en la base X: en un GHZ ideal la paridad siempre es par
    qc.measure_all()
    return qc


CIRCUITS = [bell(), ghz(), ghz(x_basis=True)]
ZEROS, ONES = "0" * N, "1" * N


def run_on_hardware() -> dict:
    from qiskit_ibm_runtime import QiskitRuntimeService, Sampler

    service = QiskitRuntimeService()
    backend = service.least_busy(operational=True, simulator=False)   # primero la máquina,
    pm = generate_preset_pass_manager(optimization_level=3, backend=backend)  # y luego la compilación para ella
    isa = pm.run(CIRCUITS)
    job = Sampler(mode=backend).run(isa, shots=SHOTS)
    print(f"job {job.job_id()} enviado a {backend.name}, esperando en la cola...")
    result = job.result()
    usage = job.metrics()["usage"]["qpu_charge_time_seconds"]
    return {
        "backend": backend.name,
        "job_id": job.job_id(),
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "quantum_seconds": usage,
        "circuits": [qc.name for qc in CIRCUITS],
        "shots": SHOTS,
        "layouts": [c.layout.final_index_layout() for c in isa],
        "counts": [r.data.meas.get_counts() for r in result],
    }


def load_hardware() -> dict | None:
    if "--hardware" in sys.argv:
        hw = run_on_hardware()
        DATA.parent.mkdir(exist_ok=True)
        DATA.write_text(json.dumps(hw, indent=1, ensure_ascii=False))
        return hw
    if not DATA.exists():
        print("no hay data/ch16_hardware.json: enseño solo los simuladores "
              "(para ejecutar en hardware: --hardware)\n")
        return None
    hw = json.loads(DATA.read_text())
    # Se cambió N (ejercicio al final del capítulo): el experimento antiguo no encaja
    if any(len(next(iter(c))) != qc.num_qubits for c, qc in zip(hw["counts"], CIRCUITS)):
        print("data/ch16_hardware.json se grabó con otra N: enseño solo los simuladores\n")
        return None
    # El experimento guardado tiene que corresponder a los circuitos actuales; si no, la comparación no tiene sentido
    assert len(hw["counts"]) == len(CIRCUITS), "el archivo tiene otro conjunto de circuitos"
    assert all(sum(c.values()) == SHOTS for c in hw["counts"]), "el archivo tiene otro número de disparos"
    return hw


def share(counts, keys):
    return sum(counts.get(k, 0) for k in keys) / sum(counts.values())


def parity(counts):
    """⟨X⊗n⟩ = P(número par de unos) − P(impar)."""
    total = sum(counts.values())
    return sum((-1) ** k.count("1") * v for k, v in counts.items()) / total


def main() -> None:
    hw = load_hardware()

    # --- Qué hace el transpilador (en local, para la copia con ruido de Marrakesh) ---
    fake = FakeMarrakesh()
    pm = generate_preset_pass_manager(optimization_level=3, backend=fake, seed_transpiler=16)
    for qc in CIRCUITS[:2]:
        isa = pm.run(qc)
        ops = dict(isa.count_ops())
        ops.pop("barrier", None)
        print(f"{qc.name}: antes de transpilar {dict(qc.remove_final_measurements(inplace=False).count_ops())}, "
              f"después {ops}, profundidad {isa.depth()}")

    # --- Tres fuentes: ideal, modelo de ruido, hardware --------------------
    ideal = AerSimulator(seed_simulator=16)
    noisy = AerSimulator.from_backend(fake, seed_simulator=16)
    names = ["ideal", "modelo"] + (["hardware"] if hw else [])

    if hw:
        print(f"\nhardware: {hw['backend']}, {hw['date']}, {SHOTS} disparos por circuito, "
              f"tiempo cuántico {hw['quantum_seconds']} s")
    print(f"\n{'':28}" + "".join(f"{n:>9}" for n in names))
    rows = []
    for i, qc in enumerate(CIRCUITS):
        sources = [sim.run(pm.run(qc), shots=SHOTS).result().get_counts() for sim in (ideal, noisy)]
        if hw:
            sources.append(hw["counts"][i])
        rows.append(sources)
        if qc.name == "bell":
            vals = [share(c, ["00", "11"]) for c in sources]
            label = "Bell: fracción 00/11"
        elif qc.name == "ghz_z":
            vals = [share(c, [ZEROS, ONES]) for c in sources]
            label = f"GHZ-{N}: fracción {ZEROS}/{ONES}"
        else:
            vals = [parity(c) for c in sources]
            label = f"GHZ-{N} en la base X: ⟨X⊗{N}⟩"
        print(f"{label:28}" + "".join(f"{v:9.3f}" for v in vals))

    # Dos comprobaciones del GHZ: en la base Z, la fracción de «todo ceros o todo unos»; en la base X, la de cadenas pares.
    # Si los dos circuitos prepararan el mismo estado, la fidelidad F quedaría atrapada entre
    # P_Z + P_X − 1 y min(P_Z, P_X). Son cotas, no un valor medido.
    print()
    for j, name in enumerate(names):
        pz = share(rows[1][j], [ZEROS, ONES])
        px = (1 + parity(rows[2][j])) / 2
        print(f"GHZ-{N} ({name}): P_Z = {pz:.4f}, P_X = {px:.4f}, "
              f"fidelidad entre {pz + px - 1:.3f} y {min(pz, px):.3f}")

    if not hw:
        return
    counts = hw["counts"][1]
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:6]
    print(f"\nGHZ-{N} en hardware, cadenas más frecuentes:", top)
    dist = {}
    for k, v in counts.items():
        if k not in (ZEROS, ONES):
            d = min(k.count("1"), k.count("0"))      # distancia a la cadena correcta más cercana
            dist[d] = dist.get(d, 0) + v
    wrong = sum(dist.values())
    print(f"disparos erróneos {wrong}: " +
          ", ".join(f"{v} ({v / wrong:.1%}) a distancia {d}" for d, v in sorted(dist.items())))
    print("cúbits físicos en el hardware: circuito Z", hw["layouts"][1], ", circuito X", hw["layouts"][2])


if __name__ == "__main__":
    main()
