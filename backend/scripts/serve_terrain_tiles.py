import argparse
import gzip
import json
import re
import struct
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


LAYER_METADATA = {
    "tilejson": "2.1.0",
    "format": "heightmap-1.0",
    "version": "1.0.0",
    "scheme": "tms",
    "tiles": ["{z}/{x}/{y}.terrain"],
}
LAYER_PATH = re.compile(r"^/tilesets/([A-Za-z0-9_-]+)/layer\.json$")
TILE_PATH = re.compile(r"^/tilesets/([A-Za-z0-9_-]+)/(\d+)/(\d+)/(\d+)\.terrain$")
# Cesium's default heightmap-1.0 structure maps the sample 5000 to sea level.
BLANK_ROOT_TILE = gzip.compress(
    struct.pack("<H", 5000) * (65 * 65) + b"\x00\x00"
)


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
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._cors_headers()
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Origin, Accept, Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        request_path = urlsplit(self.path).path
        layer_match = LAYER_PATH.fullmatch(request_path)
        if layer_match:
            tileset_dir = self.server.tileset_root / layer_match.group(1)
            if not tileset_dir.is_dir():
                self._send_error(404, "Terrain tileset not found.")
                return
            body = json.dumps(LAYER_METADATA).encode("utf-8")
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        tile_match = TILE_PATH.fullmatch(request_path)
        if tile_match:
            tileset, zoom, x, y = tile_match.groups()
            tileset_dir = (self.server.tileset_root / tileset).resolve()
            tile_path = (tileset_dir / zoom / x / f"{y}.terrain").resolve()
            if not tile_path.is_relative_to(tileset_dir):
                self._send_error(404, "Terrain tile not found.")
                return
            if tile_path.is_file():
                body = tile_path.read_bytes()
            elif (zoom, x, y) == ("0", "0", "0"):
                body = BLANK_ROOT_TILE
            else:
                self._send_error(404, "Terrain tile not found.")
                return
            self.send_response(200)
            self._cors_headers()
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        self._send_error(404, "Terrain resource not found.")

    def log_message(self, format: str, *args: object) -> None:
        print(f"{self.address_string()} - {format % args}")


class TerrainHTTPServer(ThreadingHTTPServer):
    def __init__(
        self,
        server_address: tuple[str, int],
        tileset_root: Path,
        allowed_origins: set[str],
    ) -> None:
        self.tileset_root = tileset_root
        self.allowed_origins = allowed_origins
        super().__init__(server_address, TerrainRequestHandler)


def main() -> None:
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
