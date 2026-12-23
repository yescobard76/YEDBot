"""Puente HTTP local para barras de 1 minuto ya cerradas.

Escucha solo en 127.0.0.1:8781. No escribe en la DB del bot ni en su config.
Si se cae el cliente (NinjaTrader), el servidor sigue vivo y acepta la
reconexión; el cliente es el que reintenta.

Uso:
    python var/live_feed/bridge.py [--port 8781]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

# Import canónico: evita dos copias del módulo (y de BarError) cuando el
# puente se usa desde tests o desde otro script del proyecto.
from var.live_feed.feed_core import BarError, BarStore  # noqa: E402

LOGGER = logging.getLogger("live_feed.bridge")
MAX_BODY = 1_000_000


def make_handler(store: BarStore):
    class Handler(BaseHTTPRequestHandler):
        server_version = "YEDLiveBridge/1.0"

        def log_message(self, fmt: str, *args) -> None:
            LOGGER.info("%s - %s", self.address_string(), fmt % args)

        def _send(self, code: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            try:
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionError):
                # El cliente se fue a mitad de la respuesta; el servidor sigue.
                LOGGER.warning("cliente desconectado antes de recibir la respuesta")

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/health":
                self._send(200, {"ok": True, "service": "live_feed", "now": int(time.time())})
            elif self.path == "/state":
                self._send(200, store.snapshot())
            else:
                self._send(404, {"ok": False, "error": "ruta desconocida"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path not in ("/v1/bars", "/bar"):
                self._send(404, {"ok": False, "error": "ruta desconocida"})
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                self._send(400, {"ok": False, "error": "Content-Length inválido"})
                return
            if length <= 0 or length > MAX_BODY:
                self._send(400, {"ok": False, "error": "cuerpo vacío o demasiado grande"})
                return
            try:
                payload = json.loads(self.rfile.read(length))
            except (json.JSONDecodeError, UnicodeDecodeError):
                self._send(400, {"ok": False, "error": "JSON inválido"})
                return

            if isinstance(payload, dict) and "bars" in payload:
                raw_bars = payload["bars"]
            else:
                raw_bars = payload
            if isinstance(raw_bars, dict):
                raw_bars = [raw_bars]
            if not isinstance(raw_bars, list) or not raw_bars:
                self._send(400, {"ok": False, "error": "no hay barras"})
                return

            results = []
            for raw in raw_bars:
                try:
                    results.append(store.add(raw))
                except BarError as exc:
                    store.reject(exc, raw)
                    results.append({"status": "rejected", **exc.as_dict()})
                except Exception as exc:  # noqa: BLE001
                    LOGGER.exception("error inesperado con una barra")
                    results.append({"status": "rejected", "code": "internal", "detail": str(exc)})

            accepted = sum(1 for r in results if r["status"] == "accepted")
            duplicates = sum(1 for r in results if r["status"] == "duplicate")
            rejected = [r for r in results if r["status"] == "rejected"]
            # 200 aunque toda la petición se rechace: el cliente no debe
            # reintentar para siempre una barra inválida (p. ej. contrato
            # vencido tras el roll). El detalle va en `rejected`.
            self._send(200, {"ok": bool(accepted or duplicates), "accepted": accepted,
                             "duplicates": duplicates, "rejected": rejected})

        def do_PUT(self) -> None:  # noqa: N802
            self._send(405, {"ok": False, "error": "método no permitido"})

        do_DELETE = do_PUT  # noqa: N802
        do_PATCH = do_PUT  # noqa: N802

    return Handler


def build_server(host: str, port: int, store: BarStore) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(store))
    server.daemon_threads = True
    return server


def main() -> int:
    parser = argparse.ArgumentParser(description="Puente local de barras en vivo")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8781)
    parser.add_argument("--journal", default=str(HERE / "state" / "bars_live.jsonl"))
    parser.add_argument("--state", default=str(HERE / "state" / "bridge_state.json"))
    parser.add_argument("--log", default=str(HERE / "state" / "bridge.log"))
    args = parser.parse_args()

    Path(args.log).parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(args.log, encoding="utf-8"), logging.StreamHandler()],
    )
    store = BarStore(Path(args.journal), Path(args.state))
    server = build_server(args.host, args.port, store)
    LOGGER.info("puente escuchando en http://%s:%s", args.host, args.port)
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        LOGGER.info("cierre pedido")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
