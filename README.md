<p align="center"><img src="images/cover.png" width="280" alt="Portada de No más rápido, sino distinto"></p>

<h1 align="center">No más rápido, sino distinto</h1>

<p align="center"><b>Código del libro</b> de Andrey Sapunov</p>

<p align="center">
<a href="LICENSE"><img src="https://img.shields.io/badge/licencia-MIT-0A7860" alt="Licencia MIT"></a>
<img src="https://img.shields.io/badge/python-3.11%2B-3F39B5" alt="Python 3.11+">
<img src="https://img.shields.io/badge/qiskit-2.6-3F39B5" alt="Qiskit 2.6">
<img src="https://img.shields.io/badge/swift-6.0%2B-C9A23A" alt="Swift 6.0+">
</p>

<p align="center"><a href="https://github.com/asaptf/quantum-book-code-ru">Русский</a> · <a href="https://github.com/asaptf/quantum-book-code-en">English</a> · <b>Español</b></p>

<p align="center"><b>El libro en Amazon:</b> <a href="https://www.amazon.es/dp/B0HTKPNNJ3">Amazon.es</a> · <a href="https://www.amazon.com/dp/B0HTKPNNJ3">Amazon.com</a></p>

<p align="center"><b>Simulador en el navegador:</b> <a href="https://asaptf.github.io/quantum-visual-sim/?lang=es">circuitos cuánticos, amplitudes e interferencia</a> · <a href="https://github.com/asaptf/quantum-visual-sim">código fuente</a></p>

Ejemplos del libro «No más rápido, sino distinto. Cómo funciona de verdad un ordenador
cuántico y cuándo (no) lo necesitas». Es un libro para programadores que quieren entenderlo
por su cuenta: cómo es por dentro una máquina que guarda un vector de números complejos y lo
multiplica por matrices, por qué no «prueba todas las opciones a la vez» y en qué problemas
ayuda de verdad y en cuáles no. Sin carrera de Física y sin misticismo: el código en Python y
Qiskit se ejecuta en un portátil y después en un procesador cuántico de IBM de verdad. Al
final hay un simulador cuántico propio, escrito desde cero en Swift.

Este es el código de la edición en español, disponible en [Amazon.es](https://www.amazon.es/dp/B0HTKPNNJ3)
y [Amazon.com](https://www.amazon.com/dp/B0HTKPNNJ3). Los comentarios y la salida de los programas están en español.

> Un ordenador cuántico no es un ordenador más rápido, es otro tipo de ordenador. Solo gana
> cuando el problema tiene una estructura que permite que los caminos hacia las respuestas
> incorrectas se anulen entre sí. Problemas así hay pocos, y el libro enseña sin adornos
> cuáles son.

Si todavía no te apetece instalar Python, puedes recorrer paso a paso los ejemplos de los
capítulos 1 y 5–10 en el [simulador del navegador](https://asaptf.github.io/quantum-visual-sim/?lang=es): cada amplitud se dibuja
como una flecha y se ve cómo se anulan los caminos. Su código también es abierto:
[quantum-visual-sim](https://github.com/asaptf/quantum-visual-sim).

## Primeros pasos: Python

Hace falta Python 3.11 o posterior.

```bash
cd python
python3 -m venv .venv
source .venv/bin/activate          # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ch00_hello_bell.py
```

Un script por capítulo: `ch09_grover.py` es el del Capítulo 9, y así con todos. Las
versiones fijadas en `requirements.txt` son las mismas con las que se ha comprobado cada
ejemplo (diciembre de 2026).

Todo se ejecuta en local, en un simulador, y no envía nada a la nube. La excepción es
`ch16_real_hardware.py --hardware`: con ese flag el trabajo sale hacia un procesador de IBM
y hace falta una cuenta de IBM Quantum. Sin el flag, el script enseña los resultados que
obtuve yo en hardware, guardados en `python/data/ch16_hardware.json`.

## Primeros pasos: Swift

Capítulos 21 y 22: un simulador cuántico desde cero y un cliente de la API REST de IBM
Quantum. Hace falta Swift 6.0 o posterior; no hay dependencias externas.

```bash
cd swift/QSim
swift run -c release Demo            # el simulador del Capítulo 21
swift run -c release IBM --dry-run   # el cliente de IBM del Capítulo 22, sin enviar nada
```

El cliente de IBM lee `IQP_API_TOKEN` e `IQP_INSTANCE_CRN` del entorno. La clave, en el
entorno y nunca en el código: con ella se gastan tus minutos de procesador.

## Mapa de capítulos

<p align="center"><img src="images/openers.png" alt="Ilustraciones de los capítulos del libro"></p>

| Capítulo | Archivo |
|---|---|
| Introducción | [`python/ch00_hello_bell.py`](python/ch00_hello_bell.py) |
| 1. No más rápido, sino distinto | [`python/ch01_coin_vs_qubit.py`](python/ch01_coin_vs_qubit.py) |
| 3. Física cuántica sin dolor | [`python/ch03_peek.py`](python/ch03_peek.py) |
| 4. Bit, bit probabilístico, cúbit | [`python/ch04_qubit.py`](python/ch04_qubit.py) |
| 5. Puertas como rotaciones | [`python/ch05_gates.py`](python/ch05_gates.py) |
| 6. Muchos cúbits y entrelazamiento | [`python/ch06_entanglement.py`](python/ch06_entanglement.py) |
| 7. El truco principal: la interferencia | [`python/ch07_interference.py`](python/ch07_interference.py) |
| 8. Primeros algoritmos y oráculos | [`python/ch08_first_algorithms.py`](python/ch08_first_algorithms.py) |
| 9. Grover: buscar la aguja | [`python/ch09_grover.py`](python/ch09_grover.py) |
| 10. La transformada cuántica de Fourier | [`python/ch10_qft.py`](python/ch10_qft.py) |
| 11. El algoritmo de Shor y el destino de RSA | [`python/ch11_shor.py`](python/ch11_shor.py) |
| 12. Simular la naturaleza | [`python/ch12_vqe.py`](python/ch12_vqe.py) |
| 13. Optimización: QAOA y recocido cuántico | [`python/ch13_qaoa.py`](python/ch13_qaoa.py) |
| 14. De qué están hechos los cúbits | [`python/ch14_backend.py`](python/ch14_backend.py) |
| 15. Ruido, decoherencia y corrección de errores | [`python/ch15_repetition.py`](python/ch15_repetition.py) |
| 16. Ejecutar en un ordenador cuántico de verdad | [`python/ch16_real_hardware.py`](python/ch16_real_hardware.py) |
| 17. IA en ordenadores cuánticos | [`python/ch17_qml.py`](python/ch17_qml.py) |
| 19. El mapa de aplicabilidad | [`python/ch19_crossover.py`](python/ch19_crossover.py) |
| 21. Un simulador cuántico en Swift | [`swift/QSim/Sources/QSim/QSim.swift`](swift/QSim/Sources/QSim/QSim.swift), [`Sources/Demo`](swift/QSim/Sources/Demo) |
| 22. Swift y hardware de verdad | [`swift/QSim/Sources/QSim/Circuit.swift`](swift/QSim/Sources/QSim/Circuit.swift), [`Sources/IBM`](swift/QSim/Sources/IBM), [`python/data/ch22_swift_ibm.json`](python/data/ch22_swift_ibm.json) |

## Licencia

El código se distribuye bajo la licencia [MIT](LICENSE): úsalo en tus proyectos, cámbialo y
compártelo, siempre que conserves la línea de copyright. La licencia cubre solo el código;
el texto del libro y las ilustraciones no están incluidos.
