// Read-only data/service check for detail tiles across the whole study-area extent.
import assert from "node:assert/strict";
import * as Cesium from "cesium";
import { loadTerrain } from "../src/map-services.ts";

const response = await fetch("http://127.0.0.1:8000/api/v1/boundaries/study-area");
assert.equal(response.status, 200);
const outline = await response.json();
const positions = [];
function collect(value) {
  if (!Array.isArray(value)) return;
  if (typeof value[0] === "number") positions.push(Cesium.Cartographic.fromDegrees(value[0], value[1]));
  else value.forEach(collect);
}
outline.features.forEach(feature => collect(feature.geometry.coordinates));
assert.ok(positions.length > 0);
const bounds = Cesium.Rectangle.fromCartographicArray(positions);
const { provider, source } = await loadTerrain("http://127.0.0.1:8001/tilesets/dem");
assert.equal(source, "local");
assert.equal(provider.hasVertexNormals, true);
const queue = [];
const counts = { 10: 0, 11: 0 };
for (const level of [10, 11]) {
  const nw = provider.tilingScheme.positionToTileXY(Cesium.Rectangle.northwest(bounds), level);
  const se = provider.tilingScheme.positionToTileXY(Cesium.Rectangle.southeast(bounds), level);
  for (let x = nw.x; x <= se.x; x++) for (let y = nw.y; y <= se.y; y++) {
    if (provider.getTileDataAvailable(x, y, level)) { queue.push({ x, y, level }); counts[level]++; }
  }
}
assert.ok(counts[10] > 0 && counts[11] > 0);
let decoded = 0, vertices = 0;
await Promise.all(Array.from({ length: 4 }, async () => {
  for (let tile = queue.pop(); tile; tile = queue.pop()) {
    let data;
    try { data = await provider.requestTileGeometry(tile.x, tile.y, tile.level); }
    catch (error) { throw new Error(`Terrain tile ${tile.level}/${tile.x}/${tile.y} failed (HTTP ${error.statusCode ?? "connection interrupted"})`, { cause: error }); }
    assert.ok(data instanceof Cesium.QuantizedMeshTerrainData);
    const count = data._quantizedVertices.length / 3;
    assert.equal(data._encodedNormals?.length, count * 2);
    assert.ok(data._indices.every(index => index < count));
    decoded++; vertices += count;
  }
}));
console.log(JSON.stringify({ source, tilesByLevel: counts, decoded, vertices,
  check: "all available level 10–11 tiles in study extent decoded; GPU appearance not tested" }, null, 2));
