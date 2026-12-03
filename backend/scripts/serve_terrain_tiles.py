import argparse
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


LAYER_PATH = re.compile(r"^/tilesets/([A-Za-z0-9_-]+)/layer\.json$")
TILE_PATH = re.compile(r"^/tilesets/([A-Za-z0-9_-]+)/(\d+)/(\d+)/(\d+)\.terrain$")


class TerrainRequestHandler(BaseHTTPRequestHandler):
    server: "TerrainHTTPServer"

    def _cors_headers(self) -> None:
        origin = self.headers.get("Origin")
        if origin in self.server.allowed_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def _send_error(self, status: int, message: str) -> None:
        body = message.encode("utf-8")
        self.send_response(status)
        self._cors_headers()
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._cors_headers()
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Origin, Accept, Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        self._serve_resource()

    def do_HEAD(self) -> None:
        self._serve_resource()

    def _serve_resource(self) -> None:
        request_path = urlsplit(self.path).path
        layer_match = LAYER_PATH.fullmatch(request_path)
        if layer_match:
            # Preserve format, availability and extensions from the actual generator.
            self._send_file(self.server.tileset_root / layer_match.group(1) / "layer.json", "application/json")
            return

        tile_match = TILE_PATH.fullmatch(request_path)
        if tile_match:
            tileset, zoom, x, y = tile_match.groups()
            self._send_file(self.server.tileset_root / tileset / zoom / x / f"{y}.terrain", "application/octet-stream")
            return

        self._send_error(404, "Terrain resource not found.")

    def _send_file(self, path: Path, content_type: str) -> None:
        path = path.resolve()
        if not path.is_relative_to(self.server.tileset_root) or not path.is_file():
            self._send_error(404, "Terrain resource not found.")
            return
        try:
            body = path.read_bytes()
        except OSError:
            self._send_error(404, "Terrain resource not readable.")
            return
        self.send_response(200)
        self._cors_headers()
        self.send_header("Content-Type", content_type)
        if body.startswith(b"\x1f\x8b"):
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        print(f"{self.address_string()} - {format % args}")


class TerrainHTTPServer(ThreadingHTTPServer):
    # Whole-region terrain refinement can queue requests faster than the accept loop runs.
    request_queue_size = 64

    def __init__(
        self,
        server_address: tuple[str, int],
        tileset_root: Path,
        allowed_origins: set[str],
    ) -> None:
        self.tileset_root = tileset_root.resolve()
        self.allowed_origins = allowed_origins
        super().__init__(server_address, TerrainRequestHandler)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Serve Cesium Terrain Builder tiles locally.")
    parser.add_argument("--tileset-root", required=True, type=Path)
    parser.add_argument("--port", default=8001, type=int)
    parser.add_argument(
        "--allowed-origins",
        default="http://127.0.0.1:5173,http://localhost:5173",
    )
    args = parser.parse_args()
    tileset_root = args.tileset_root.expanduser().resolve()
    if not tileset_root.is_dir():
        parser.error(f"Tileset root does not exist: {tileset_root}")

    allowed_origins = {
        origin.strip()
        for origin in args.allowed_origins.split(",")
        if origin.strip()
    }
    server = TerrainHTTPServer(
        ("127.0.0.1", args.port),
        tileset_root,
        allowed_origins,
    )
    print(f"Serving terrain tiles from {tileset_root} at http://127.0.0.1:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping terrain tile server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
