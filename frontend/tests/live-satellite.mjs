// Optional network check: actual Esri metadata, source credit and an image tile over the study area.
import assert from "node:assert/strict";
import * as Cesium from "cesium";
import { satelliteImageryUrl } from "../src/map-services.ts";

const metadataResponse = await fetch(`${satelliteImageryUrl}?f=pjson`, { signal: AbortSignal.timeout(15000) });
assert.equal(metadataResponse.status, 200);
const metadata = await metadataResponse.json();
assert.equal(metadata.singleFusedMapCache, true);
assert.match(metadata.copyrightText, /Esri/i);
assert.ok([3857, 102100].includes(metadata.tileInfo.spatialReference.wkid));
const level = 12;
const tile = new Cesium.WebMercatorTilingScheme().positionToTileXY(Cesium.Cartographic.fromDegrees(103.5, 21.5), level);
const response = await fetch(`${satelliteImageryUrl}/tile/${level}/${tile.y}/${tile.x}`, {
  headers: { Origin: "http://127.0.0.1:5173" }, signal: AbortSignal.timeout(15000),
});
assert.equal(response.status, 200);
assert.match(response.headers.get("content-type") ?? "", /^image\//);
assert.ok(["*", "http://127.0.0.1:5173"].includes(response.headers.get("access-control-allow-origin")));
const bytes = new Uint8Array(await response.arrayBuffer());
assert.ok(bytes.length > 1000);
assert.ok(bytes[0] === 0xff && bytes[1] === 0xd8, "Expected an actual JPEG satellite tile");
console.log(JSON.stringify({ source: "Esri World Imagery", credit: metadata.copyrightText,
  tile: { level, x: tile.x, y: tile.y, bytes: bytes.length }, check: "passed" }, null, 2));
