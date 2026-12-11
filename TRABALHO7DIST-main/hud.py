"""HUD para visualizar a exploração de nós nas buscas P2P."""

import argparse
import json
import re
import webbrowser
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from src.network import P2PNetwork
from src.search import (
    flooding,
    informed_flooding,
    informed_random_walk,
    random_walk,
)
from src.validator import validate_network


ROOT = Path(__file__).resolve().parent
CONFIG_DIR = ROOT / "config"
INDEX = ROOT / "hud" / "index.html"

ALGORITHMS = {
    "flooding": flooding,
    "random_walk": random_walk,
    "informed_flooding": informed_flooding,
    "informed_random_walk": informed_random_walk,
}

RANDOM_ALGORITHMS = {"random_walk", "informed_random_walk"}


def natural_key(value):
    return [
        int(part) if part.isdigit() else part
        for part in re.split(r"(\d+)", value)
    ]


def config_path(name):
    if not isinstance(name, str) or Path(name).name != name:
        raise ValueError("Configuração inválida.")

    if not name.endswith(".json"):
        raise ValueError("A configuração precisa ser um arquivo JSON.")

    path = CONFIG_DIR / name

    if not path.is_file():
        raise ValueError("Configuração não encontrada.")

    return path


def network_payload(path):
    network = P2PNetwork(str(path))
    output = StringIO()

    with redirect_stdout(output):
        valid = validate_network(network)

    edges = {
        tuple(sorted((node_id, neighbor)))
        for node_id, data in network.nodes.items()
        for neighbor in data["neighbors"]
    }

    nodes = [
        {
            "id": node_id,
            "resources": sorted(data["resources"]),
            "neighbors": sorted(data["neighbors"], key=natural_key),
        }
        for node_id, data in sorted(
            network.nodes.items(),
            key=lambda item: natural_key(item[0]),
        )
    ]

    return {
        "config": path.name,
        "num_nodes": network.num_nodes,
        "min_neighbors": network.min_neighbors,
        "max_neighbors": network.max_neighbors,
        "valid": valid,
        "validation": output.getvalue().strip(),
        "nodes": nodes,
        "edges": [
            list(edge)
            for edge in sorted(edges, key=lambda edge: (
                natural_key(edge[0]),
                natural_key(edge[1]),
            ))
        ],
    }


def snapshot_cache(network):
    return {
        node_id: dict(data["cache"])
        for node_id, data in network.nodes.items()
        if data["cache"]
    }


def run_search(body):
    if not isinstance(body, dict):
        raise ValueError("O pedido precisa ser um objeto JSON.")

    algorithm_name = body.get("algorithm")
    algorithm = ALGORITHMS.get(algorithm_name)

    if algorithm is None:
        raise ValueError("Algoritmo desconhecido.")

    path = config_path(body.get("config"))
    network = P2PNetwork(str(path))

    node_id = body.get("node_id")
    resource_id = body.get("resource_id")

    if not isinstance(node_id, str) or node_id not in network.nodes:
        raise ValueError("Nó inicial inexistente.")

    if not isinstance(resource_id, str) or not resource_id:
        raise ValueError("Informe o recurso buscado.")

    ttl = body.get("ttl")
    seed = body.get("seed", 0)

    if isinstance(ttl, bool) or not isinstance(ttl, int) or not 0 <= ttl <= 30:
        raise ValueError("O TTL precisa ser um inteiro entre 0 e 30.")

    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("A semente precisa ser um inteiro.")

    def execute():
        parameters = {
            "network": network,
            "node_id": node_id,
            "resource_id": resource_id,
            "ttl": ttl,
        }

        if algorithm_name in RANDOM_ALGORITHMS:
            parameters["seed"] = seed

        return algorithm(**parameters)

    initial_cache = {}

    if body.get("warm_cache") is True:
        execute()
        initial_cache = snapshot_cache(network)

    result = execute()
    result["initial_cache"] = initial_cache
    result["config"] = path.name
    return result


class HudHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/":
            content = INDEX.read_bytes()
            self._send(200, "text/html; charset=utf-8", content)
            return

        if parsed.path == "/favicon.ico":
            self._send(204, "text/plain; charset=utf-8", b"")
            return

        if parsed.path == "/api/configs":
            names = sorted(
                (path.name for path in CONFIG_DIR.glob("*.json")),
                key=natural_key,
            )
            self._json(200, {"configs": names})
            return

        if parsed.path == "/api/network":
            try:
                name = parse_qs(parsed.query).get("config", ["rede.json"])[0]
                self._json(200, network_payload(config_path(name)))
            except (ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
                self._json(400, {"error": str(error) or "Não foi possível ler a rede."})
            return

        self._json(404, {"error": "Rota não encontrada."})

    def do_POST(self):
        if urlparse(self.path).path != "/api/search":
            self._json(404, {"error": "Rota não encontrada."})
            return

        length = int(self.headers.get("Content-Length", "0") or 0)

        if length > 1_000_000:
            self._json(400, {"error": "Pedido grande demais."})
            return

        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            self._json(200, run_search(body))
        except json.JSONDecodeError:
            self._json(400, {"error": "JSON inválido."})
        except ValueError as error:
            self._json(400, {"error": str(error)})
        except (KeyError, TypeError) as error:
            self._json(400, {"error": f"Configuração de rede inválida: {error}"})

    def _json(self, status, payload):
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, "application/json; charset=utf-8", content)

    def _send(self, status, content_type, content):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        if content:
            self.wfile.write(content)

    def log_message(self, fmt, *args):
        print(f"[hud] {self.address_string()} {fmt % args}")


def main():
    parser = argparse.ArgumentParser(
        description="Abre o HUD de exploração das buscas P2P."
    )
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Não abre o navegador automaticamente.",
    )
    args = parser.parse_args()

    if not INDEX.is_file():
        raise SystemExit("Arquivo hud/index.html não encontrado.")

    server = ThreadingHTTPServer(("127.0.0.1", args.port), HudHandler)
    url = f"http://127.0.0.1:{args.port}"

    print(f"HUD disponível em {url}")
    print("Use Ctrl+C para encerrar.")

    if not args.no_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nHUD encerrado.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
