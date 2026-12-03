// Optional integration check: run with the local terrain server on port 8001.
import assert from "node:assert/strict";
import * as Cesium from "cesium";
import { loadTerrain } from "../src/map-services.ts";

const url = process.env.TERRAIN_URL ?? "http://127.0.0.1:8001/tilesets/dem";
const response = await fetch(`${url}/layer.json`, { headers: { Origin: "http://127.0.0.1:5173" } });
assert.equal(response.status, 200);
assert.equal(response.headers.get("access-control-allow-origin"), "http://127.0.0.1:5173");
const metadata = await response.json();
assert.equal(metadata.format, "quantized-mesh-1.0");
const { provider, source } = await loadTerrain(url);
assert.equal(source, "local");
assert.equal(provider.requestVertexNormals, true);
assert.equal(provider.hasVertexNormals, true);
for (const x of [0, 1]) {
  const root = await provider.requestTileGeometry(x, 0, 0);
  assert.ok(root instanceof Cesium.QuantizedMeshTerrainData);
}
const samples = [];
for (const [longitude, latitude] of [[103.5, 21.5], [103.60661588145369, 21.259596332656518]]) {
  const point = Cesium.Cartographic.fromDegrees(longitude, latitude);
  for (const level of [6, 11]) {
    const tile = provider.tilingScheme.positionToTileXY(point, level);
    assert.equal(provider.getTileDataAvailable(tile.x, tile.y, level), true);
    const data = await provider.requestTileGeometry(tile.x, tile.y, level);
    assert.ok(data instanceof Cesium.QuantizedMeshTerrainData);
    assert.equal(data._encodedNormals?.length, data._quantizedVertices.length / 3 * 2);
    const vertices = data._quantizedVertices.length / 3;
    assert.ok(data._indices.every((index) => index < vertices));
    const rectangle = provider.tilingScheme.tileXYToRectangle(tile.x, tile.y, level);
    const height = data.interpolateHeight(rectangle, point.longitude, point.latitude);
    assert.ok(Number.isFinite(height) && height > 0 && height < 4000);
    samples.push({ longitude, latitude, level, height,
      vertices, triangles: data._indices.length / 3 });
  }
}
console.log(JSON.stringify({ source, format: metadata.format, vertexNormals: provider.hasVertexNormals, rootTilesDecoded: 2, samples }, null, 2));
