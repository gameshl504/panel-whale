"""Servidor estático local para probar Panel Whale antes de publicarlo en el portal.

Uso:
    python server.py                    # http://127.0.0.1:8080/
    python server.py --bind 0.0.0.0     # accesible desde la TV en la misma red
"""
from __future__ import annotations

import argparse
import functools
import http.server
import os
import socketserver

ROOT = os.path.dirname(os.path.abspath(__file__))


class Handler(http.server.SimpleHTTPRequestHandler):
    """Sirve la carpeta de la app con text/html; charset=UTF-8, como pide Whale TV."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def guess_type(self, path):
        ctype = super().guess_type(path)
        if ctype == "text/html":
            return "text/html; charset=UTF-8"
        return ctype

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):  # pragma: no cover - ruido de consola
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def make_server(host: str = "127.0.0.1", port: int = 8080) -> Server:
    return Server((host, port), functools.partial(Handler))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Servidor local de Panel Whale")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument(
        "--bind",
        default="127.0.0.1",
        help="Usa 0.0.0.0 para abrir la app desde la TV en la misma red",
    )
    args = ap.parse_args(argv)
    with make_server(args.bind, args.port) as httpd:
        print(f"Panel Whale en http://{args.bind}:{args.port}/  (Ctrl+C para salir)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
