import gzip
from contextlib import closing
from http.client import HTTPConnection
import json
from threading import Thread
from concurrent.futures import ThreadPoolExecutor
import socket

import pytest

from scripts.serve_terrain_tiles import TerrainHTTPServer


@pytest.fixture
def terrain_http(tmp_path):
    root = tmp_path / "tilesets"
    dem = root / "dem"
    dem.mkdir(parents=True)
    server = TerrainHTTPServer(("127.0.0.1", 0), root, {"http://localhost:5173"})
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def request(path, method="GET", origin="http://localhost:5173"):
        with closing(HTTPConnection(*server.server_address, timeout=5)) as connection:
            connection.request(method, path, headers={"Origin": origin})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()

    yield dem, request
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def test_serves_real_quantized_mesh_metadata(terrain_http):
    dem, request = terrain_http
    metadata = {"format": "quantized-mesh-1.0", "tiles": ["{z}/{x}/{y}.terrain?v={version}"],
                "available": [[{"startX": 0, "endX": 1, "startY": 0, "endY": 0}]],
                "extensions": ["octvertexnormals"]}
    (dem / "layer.json").write_text(json.dumps(metadata), encoding="utf-8")
    status, headers, body = request("/tilesets/dem/layer.json")
    assert status == 200
    assert json.loads(body) == metadata
    assert headers["Access-Control-Allow-Origin"] == "http://localhost:5173"


@pytest.mark.parametrize("compressed", [False, True])
def test_preserves_mesh_bytes_and_sets_encoding_only_for_gzip(terrain_http, compressed):
    dem, request = terrain_http
    tile = dem / "0/1/0.terrain"
    tile.parent.mkdir(parents=True)
    mesh = b"mesh fixture bytes"
    payload = gzip.compress(mesh) if compressed else mesh
    tile.write_bytes(payload)
    status, headers, body = request("/tilesets/dem/0/1/0.terrain?v=1.0.0")
    assert status == 200
    assert body == payload
    assert headers.get("Content-Encoding") == ("gzip" if compressed else None)
    status, head_headers, body = request("/tilesets/dem/0/1/0.terrain", "HEAD")
    assert status == 200
    assert body == b""
    assert head_headers["Content-Length"] == str(len(payload))


def test_missing_metadata_and_root_return_404_instead_of_fake_heightmap(terrain_http):
    _, request = terrain_http
    for path in ("/tilesets/dem/layer.json", "/tilesets/dem/0/0/0.terrain"):
        assert request(path)[0] == 404


def test_rejects_traversal_and_does_not_allow_other_origins(terrain_http):
    dem, request = terrain_http
    (dem / "layer.json").write_text('{}', encoding="utf-8")
    assert request("/tilesets/dem/../../secret")[0] == 404
    assert request("/tilesets/%2e%2e/layer.json")[0] == 404
    _, headers, _ = request("/tilesets/dem/layer.json", origin="http://untrusted.example")
    assert "Access-Control-Allow-Origin" not in headers


def test_accepts_a_burst_while_the_render_clients_are_waiting_for_tiles(tmp_path):
    # Hold off accepting to reproduce the connection backlog during a whole-region load.
    server = TerrainHTTPServer(("127.0.0.1", 0), tmp_path, set())
    def connect(_):
        client = socket.socket()
        client.settimeout(0.4)
        try:
            client.connect(server.server_address)
            return client
        except OSError:
            client.close()
            return None
    clients = []
    try:
        with ThreadPoolExecutor(max_workers=16) as pool:
            clients = list(pool.map(connect, range(16)))
        assert all(clients), "Terrain server refused pending tile connections during a burst"
    finally:
        for client in clients:
            if client is not None:
                client.close()
        server.server_close()
