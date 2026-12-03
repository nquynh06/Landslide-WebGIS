// Optional integration check against BE/PostGIS and the generated local terrain.
import assert from "node:assert/strict";
import * as Cesium from "cesium";
import { loadTerrain } from "../src/map-services.ts";
import { sampleBlockBoundary, createTerrainBlock, blockFloor } from "../src/terrain-block.ts";

const outline = await fetch("http://127.0.0.1:8000/api/v1/boundaries/study-area").then(response => {
  assert.equal(response.status, 200); return response.json();
});
const { provider, source } = await loadTerrain("http://127.0.0.1:8001/tilesets/dem");
assert.equal(source, "local");
const polygons = await sampleBlockBoundary(outline, provider);
const heights = polygons.flat(2).map(point => point.height);
assert.ok(heights.every(height => height >= 0 && height < 4000));
const viewer = { isDestroyed: () => false, scene: { globe: { getHeight: () => undefined }, requestRender() {} } };
const block = createTerrainBlock(viewer, polygons, 2.5, "#454940");
let walls = 0, floors = 0, vertices = 0;
for (const entity of block.source.entities.values) {
  let geometry;
  if (entity.wall) {
    walls++;
    geometry = Cesium.WallGeometry.createGeometry(new Cesium.WallGeometry({
      positions: entity.wall.positions.getValue(),
      maximumHeights: entity.wall.maximumHeights.getValue(),
      minimumHeights: entity.wall.minimumHeights.getValue(),
      vertexFormat: Cesium.VertexFormat.POSITION_ONLY,
    }));
  } else {
    floors++;
    geometry = Cesium.PolygonGeometry.createGeometry(new Cesium.PolygonGeometry({
      polygonHierarchy: entity.polygon.hierarchy.getValue(),
      height: entity.polygon.height.getValue(), extrudedHeight: entity.polygon.extrudedHeight.getValue(),
      vertexFormat: Cesium.VertexFormat.POSITION_ONLY,
    }));
  }
  assert.ok(geometry, "Real Cesium geometry must be valid");
  const values = geometry.attributes.position.values;
  vertices += values.length / 3;
  let minimum = Infinity, maximum = -Infinity;
  for (let index = 0; index < values.length; index += 3) {
    const point = Cesium.Cartographic.fromCartesian(new Cesium.Cartesian3(values[index], values[index + 1], values[index + 2]));
    minimum = Math.min(minimum, point.height); maximum = Math.max(maximum, point.height);
  }
  if (entity.polygon) assert.ok(maximum <= blockFloor + 1 && minimum >= blockFloor - 21,
    `Floor escaped its intended elevation: ${minimum}..${maximum}`);
  else assert.ok(maximum < 10001 && minimum >= blockFloor - 1, `Wall height out of bounds: ${minimum}..${maximum}`);
}
console.log(JSON.stringify({ source, polygons: polygons.length, boundarySamples: heights.length,
  minimumTerrainHeight: Math.min(...heights), maximumTerrainHeight: Math.max(...heights),
  walls, floors, vertices, geometry: "passed" }, null, 2));
