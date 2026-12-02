// Capítulo 22. Enviamos un par de Bell a un procesador de IBM por la API REST, sin Python y sin Qiskit.
//
// Hacen falta dos variables de entorno:
//   IQP_API_TOKEN     — la clave de API de IBM Cloud
//   IQP_INSTANCE_CRN  — el CRN de tu instancia de IBM Quantum
// Uso: swift run -c release IBM [--dry-run | --job ID]
//   --dry-run  se autentica, elige el par, simula el circuito e imprime el QASM, pero no envía nada
//   --job ID   no envía nada: recoge el resultado de un job ya ejecutado

import Foundation
import QSim

// Los argumentos se analizan antes de cualquier petición a la red
let args = CommandLine.arguments
let dryRun = args.contains("--dry-run")
var existingJob: String?
if let i = args.firstIndex(of: "--job") {
    guard i + 1 < args.count, !args[i + 1].hasPrefix("--") else {
        print("después de --job hace falta el identificador del job"); exit(1)
    }
    existingJob = args[i + 1]
}
// Una errata como --dryrun no debe enviar el job al hardware sin avisar
var rest = Array(args.dropFirst())
if let i = rest.firstIndex(of: "--job") { rest.removeSubrange(i...i + 1) }
if let unknown = rest.first(where: { $0 != "--dry-run" }) {
    print("argumento desconocido: \(unknown)\nUso: swift run -c release IBM [--dry-run | --job ID]"); exit(1)
}

let env = ProcessInfo.processInfo.environment
guard let apiKey = env["IQP_API_TOKEN"], let crn = env["IQP_INSTANCE_CRN"] else {
    print("Define IQP_API_TOKEN e IQP_INSTANCE_CRN (ver el Apéndice C)")
    exit(1)
}

let base = URL(string: "https://quantum.cloud.ibm.com/api/v1")!   // región por defecto
let apiVersion = "2026-04-15"

// MARK: - HTTP

struct HTTPError: Error, CustomStringConvertible {
    let status: Int, body: String
    var description: String { "HTTP \(status): \(body.prefix(300))" }
}

func send(_ request: URLRequest) async throws -> (Data, Int) {
    let (data, response) = try await URLSession.shared.data(for: request)
    let status = (response as! HTTPURLResponse).statusCode
    guard (200..<300).contains(status) else {
        throw HTTPError(status: status, body: String(decoding: data, as: UTF8.self))
    }
    return (data, status)
}

/// Paso 1. Cambiamos la clave de API por un token temporal (dura alrededor de una hora)
func bearerToken(apiKey: String) async throws -> String {
    var r = URLRequest(url: URL(string: "https://iam.cloud.ibm.com/identity/token")!)
    r.httpMethod = "POST"
    r.setValue("application/x-www-form-urlencoded", forHTTPHeaderField: "Content-Type")
    var form = URLComponents()
    form.queryItems = [
        URLQueryItem(name: "grant_type", value: "urn:ibm:params:oauth:grant-type:apikey"),
        URLQueryItem(name: "apikey", value: apiKey),
    ]
    r.httpBody = form.percentEncodedQuery!.data(using: .utf8)
    struct Token: Decodable { let access_token: String }
    return try JSONDecoder().decode(Token.self, from: try await send(r).0).access_token
}

/// El token dura alrededor de una hora: si la cola se alarga más, hay que renovarlo
actor TokenStore {
    private let apiKey: String
    private var token = "", issued = Date.distantPast
    init(apiKey: String) { self.apiKey = apiKey }
    func current() async throws -> String {
        if Date().timeIntervalSince(issued) > 50 * 60 {
            token = try await bearerToken(apiKey: apiKey)
            issued = Date()
        }
        return token
    }
}
let tokens = TokenStore(apiKey: apiKey)

/// Petición a la API de la plataforma cuántica con todas las cabeceras obligatorias
func api(_ path: String, method: String = "GET", json: Any? = nil) async throws -> (Data, Int) {
    var r = URLRequest(url: base.appending(path: path))
    r.httpMethod = method
    r.setValue("Bearer \(try await tokens.current())", forHTTPHeaderField: "Authorization")
    r.setValue(crn, forHTTPHeaderField: "Service-CRN")
    r.setValue(apiVersion, forHTTPHeaderField: "IBM-API-Version")
    r.setValue("application/json", forHTTPHeaderField: "Accept")
    if let json {
        r.setValue("application/json", forHTTPHeaderField: "Content-Type")
        r.httpBody = try JSONSerialization.data(withJSONObject: json)
    }
    return try await send(r)
}

func object(_ data: Data) throws -> [String: Any] {
    try JSONSerialization.jsonObject(with: data) as! [String: Any]
}

/// Pasos 2–4: elegir procesador y par, montar el circuito y enviarlo. Devuelve el id del job.
func submitBell() async throws -> String {
    // MARK: - Paso 2. Elegimos el procesador y un par de cúbits conectados

    let devices = try object(try await api("backends").0)["devices"] as! [[String: Any]]
    let online = devices.filter { ($0["status"] as? [String: Any])?["name"] as? String == "online" }
    guard let backend = online.min(by: { ($0["queue_length"] as? Int ?? .max) < ($1["queue_length"] as? Int ?? .max) }) else {
        print("ahora mismo no hay ningún procesador en estado online"); exit(1)
    }
    let name = backend["name"] as! String
    print("procesador: \(name), jobs en cola: \(backend["queue_length"] ?? "?")")

    // De las propiedades del procesador sacamos el par con menos probabilidad de fallar:
    // contamos tanto la CZ como la medida de los dos cúbits
    let props = try object(try await api("backends/\(name)/properties").0)

    func value(_ params: [[String: Any]], _ key: String) -> Double? {
        params.first { $0["name"] as? String == key }?["value"] as? Double
    }
    let readout = (props["qubits"] as! [[[String: Any]]]).map { value($0, "readout_error") ?? 1 }

    var best: (pair: [Int], cz: Double, total: Double) = ([], 1, 1)
    for gate in props["gates"] as! [[String: Any]] where gate["gate"] as? String == "cz" {
        let pair = gate["qubits"] as! [Int]
        guard let cz = value(gate["parameters"] as? [[String: Any]] ?? [], "gate_error") else { continue }
        let total = 1 - (1 - cz) * (1 - readout[pair[0]]) * (1 - readout[pair[1]])
        if total < best.total { best = (pair, cz, total) }
    }
    guard best.pair.count == 2 else { print("en la calibración no hay ni un solo par con CZ"); exit(1) }
    func pct(_ x: Double) -> String { String(format: "%.2f%%", x * 100) }
    print("cúbits físicos: \(best.pair), error de CZ \(pct(best.cz)),",
          "errores de medida \(pct(readout[best.pair[0]])) y \(pct(readout[best.pair[1]]))")

    // MARK: - Paso 3. El circuito: un par de Bell con puertas nativas

    var bell = Circuit(qubits: 2)
    bell.h(0)
    bell.cx(0, 1)
    bell.measure(0, 0)
    bell.measure(1, 1)

    var rng = SplitMix64(seed: 22)
    print("nuestro simulador:", bell.simulate().sample(shots: 1000, using: &rng).sorted { $0.key < $1.key })

    let qasm = bell.qasm(layout: best.pair)
    print("\n\(qasm)\n")

    if dryRun {
        print("--dry-run: no enviamos el job")
        exit(0)
    }

    // MARK: - Paso 4. Enviamos el job

    let shots = 1000
    let body: [String: Any] = [
        "program_id": "sampler",
        "backend": name,
        "params": ["pubs": [[qasm]], "shots": shots, "version": 2],
    ]
    let id = try object(try await api("jobs", method: "POST", json: body).0)["id"] as! String
    print("job \(id) enviado")
    return id
}

// Con el flag --job ID cogemos un job ya ejecutado y no enviamos nada otra vez
let jobID: String
if let existingJob {
    jobID = existingJob
    let info = try object(try await api("jobs/\(jobID)").0)
    print("cogemos el job \(jobID), ya terminado, en \(info["backend"] ?? "?")")
} else {
    jobID = try await submitBell()
}

// MARK: - Paso 5. Esperamos

var status = ""
repeat {
    try await Task.sleep(for: .seconds(3))
    status = try object(try await api("jobs/\(jobID)").0)["status"] as? String ?? "?"
    print("  estado: \(status)")
} while ["Queued", "Running"].contains(status)
guard status == "Completed" else { print("el job no se ha completado"); exit(1) }

// MARK: - Paso 6. Recogemos el resultado y lo interpretamos

/// Desempaquetar un array de booleanos: base64 → (zlib) → bits (el bit menos significativo del byte, primero)
func unpackBools(_ b64: String, count: Int) throws -> [Bool] {
    guard var packed = Data(base64Encoded: b64) else { throw HTTPError(status: 0, body: "no es base64") }
    // Cabecera zlib: el primer byte es 0x78 y los dos primeros bytes juntos son divisibles por 31
    if packed.count > 6, packed[0] == 0x78, (Int(packed[0]) << 8 | Int(packed[1])) % 31 == 0 {
        packed = packed.subdata(in: 2..<(packed.count - 4))      // quitamos la cabecera y la suma de control,
        packed = try (packed as NSData).decompressed(using: .zlib) as Data   // y queda deflate puro
    }
    guard packed.count * 8 >= count else { throw HTTPError(status: 0, body: "faltan datos en el tensor") }
    return (0..<count).map { i in packed[i / 8] >> (i % 8) & 1 == 1 }
}

/// Formato del programa sampler: cada disparo es un número en hexadecimal, bit k = c[k]
func countHex(_ reg: [String: Any], bits: Int) -> [String: Int] {
    var counts: [String: Int] = [:]
    for hex in reg["samples"] as? [String] ?? [] {
        let s = String(Int(hex.dropFirst(2), radix: 16) ?? 0, radix: 2)
        counts[String(repeating: "0", count: max(0, bits - s.count)) + s, default: 0] += 1
    }
    return counts
}

/// Formato de executor (así responden los jobs enviados desde Python): un array empaquetado [disparos × bits]
func countTensor(_ tensor: [String: Any]) throws -> [String: Int] {
    guard let shape = tensor["shape"] as? [Int], shape.count == 2, let data = tensor["data"] as? String
    else { throw HTTPError(status: 0, body: "forma del tensor inesperada") }
    let flat = try unpackBools(data, count: shape[0] * shape[1])
    var counts: [String: Int] = [:]
    for shot in 0..<shape[0] {
        let row = flat[(shot * shape[1])..<((shot + 1) * shape[1])]
        counts[row.reversed().map { $0 ? "1" : "0" }.joined(), default: 0] += 1  // el bit 0, a la derecha
    }
    return counts
}

func show(_ counts: [String: Int]) -> String {
    counts.sorted { $0.key < $1.key }.map { "\($0.key): \($0.value)" }.joined(separator: "   ")
}

let results = try object(try await api("jobs/\(jobID)/results").0)
print()
// En un job puede haber varios circuitos y registros con cualquier nombre: los imprimimos todos
if let pubs = results["results"] as? [[String: Any]] {
    for (i, pub) in pubs.enumerated() {
        for (regName, value) in pub["data"] as? [String: Any] ?? [:] {
            guard let reg = value as? [String: Any] else { continue }
            let bits = reg["num_bits"] as? Int ?? 2
            print("procesador de verdad, circuito \(i), registro \(regName):", show(countHex(reg, bits: bits)))
        }
    }
} else if let items = results["data"] as? [[String: Any]] {
    for (i, item) in items.enumerated() {
        for (regName, value) in item["results"] as? [String: Any] ?? [:] {
            guard let tensor = value as? [String: Any] else { continue }
            print("procesador de verdad, circuito \(i), registro \(regName):", show(try countTensor(tensor)))
        }
    }
} else {
    print("formato de respuesta desconocido:", String(describing: results).prefix(300))
}

let metrics = try object(try await api("jobs/\(jobID)/metrics").0)
if let usage = metrics["usage"] as? [String: Any] {
    print("tiempo de procesador cobrado: \(usage["qpu_charge_time_seconds"] ?? "?") s")
}
