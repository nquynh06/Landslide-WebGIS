import assert from "node:assert/strict";
import { test } from "node:test";
import * as Cesium from "cesium";
import { blockBoundary, sampleBlockBoundary, createTerrainBlock, blockFloor } from "../src/terrain-block.ts";
import * as displayService from "../src/terrain-display.ts";
const { lithologyStyle, terrainMaterial, defaultTerrainDisplay } = displayService;

const collection = { type: "FeatureCollection", features: [{ type: "Feature", id: "test", properties: { province: "test" },
  geometry: { type: "MultiPolygon", coordinates: [[
    [[103,21],[103.01,21],[103.01,21.01],[103,21.01],[103,21]],
    [[103.004,21.004],[103.006,21.004],[103.006,21.006],[103.004,21.006],[103.004,21.004]],
  ]] } }] };

test("block densifies closed boundaries, retains holes and rejects invalid coordinates", () => {
  const [rings] = blockBoundary(collection);
  assert.equal(rings.length, 2);
  assert.ok(rings[0].length > 5);
  assert.ok(Cesium.Cartographic.equals(rings[0][0], rings[0].at(-1)));
  const broken = structuredClone(collection); broken.features[0].geometry.coordinates[0][0][0][0] = NaN;
  assert.throws(() => blockBoundary(broken), /Tọa độ/);
});

test("block uses the visible terrain, scales only its wall tops and closes its floor holes", () => {
  const polygons = blockBoundary(collection);
  let renders = 0;
  const viewer = { isDestroyed: () => false, scene: { globe: { getHeight: () => 250 }, requestRender: () => renders++ } };
  const { source } = createTerrainBlock(viewer, polygons, 2.5, "#454940");
  const bottom = source.entities.values.find(entity => entity.polygon).polygon;
  assert.equal(bottom.height.getValue(), blockFloor);
  assert.equal(bottom.hierarchy.getValue().holes.length, 1);
  for (const entity of source.entities.values.filter(entity => entity.wall)) {
    assert.ok(entity.wall.maximumHeights.getValue().every(height => height === 250.5));
    assert.ok(entity.wall.minimumHeights.getValue().every(height => height === blockFloor));
  }
  assert.equal(renders, 1);
});

test("geology colors represent rock groups rather than numeric risk ranking", () => {
  assert.equal(lithologyStyle({ xx: "pa", litho: "pa____" }).label, "Đá xâm nhập axit");
  assert.equal(lithologyStyle({ xx: null, litho: "mt____" }).label, "Đá biến chất");
  assert.equal(lithologyStyle({ xx: "unknown", litho: null }).label, "Chưa phân nhóm");
});

test("single-tone and contour materials compile from real Cesium templates", (t) => {
  // No DOM/GPU is used here; Cesium's uniform classifier still references these constructors.
  for (const name of ["HTMLCanvasElement", "HTMLImageElement", "ImageBitmap", "OffscreenCanvas"]) {
    if (!(name in globalThis)) { globalThis[name] = class {}; t.after(() => { delete globalThis[name]; }); }
  }
  assert.equal(terrainMaterial(defaultTerrainDisplay), undefined);
  const solid = terrainMaterial({ ...defaultTerrainDisplay, mode: "solid", contours: true });
  assert.match(solid.shaderSource, /czm_getMaterial/);
  assert.ok(solid.materials.contour && solid.materials.shading);
  assert.equal(solid.materials.contour.uniforms.spacing, 625); // 250 real meters at ×2.5
  solid.destroy();
});

test("satellite mode preserves the imagery instead of covering it with an opaque material", (t) => {
  for (const name of ["HTMLCanvasElement", "HTMLImageElement", "ImageBitmap", "OffscreenCanvas"]) {
    if (!(name in globalThis)) { globalThis[name] = class {}; t.after(() => { delete globalThis[name]; }); }
  }
  assert.equal(terrainMaterial({ ...defaultTerrainDisplay, mode: "satellite" }), undefined);
});

test("relief lighting uses a normalized oblique direction and detail can be reduced without changing DEM", () => {
  const scene = { globe: {}, fog: { enabled: true }, requestRender() {} };
  const display = { ...defaultTerrainDisplay, quality: "detail", reliefLighting: true };
  displayService.configureTerrainRendering(scene, display, false);
  assert.equal(scene.globe.maximumScreenSpaceError, 0.125);
  assert.equal(scene.fog.enabled, false);
  assert.equal(scene.globe.tileCacheSize, 160);
  assert.equal(scene.globe.enableLighting, true);
  assert.ok(scene.light instanceof Cesium.DirectionalLight);
  assert.ok(Math.abs(Cesium.Cartesian3.magnitude(scene.light.direction) - 1) < 1e-10);
  const frame = Cesium.Transforms.eastNorthUpToFixedFrame(Cesium.Cartesian3.fromDegrees(103.8, 21.7));
  const local = Cesium.Matrix4.multiplyByPointAsVector(Cesium.Matrix4.inverseTransformation(frame, new Cesium.Matrix4()), scene.light.direction, new Cesium.Cartesian3());
  assert.ok(local.x > 0 && local.y < 0 && local.z < -0.4, "Light must be emitted downwards from the northwest");
  displayService.configureTerrainRendering(scene, { ...display, quality: "balanced", reliefLighting: false }, false);
  assert.equal(scene.globe.maximumScreenSpaceError, 4);
  assert.equal(scene.fog.enabled, true);
  assert.equal(scene.globe.tileCacheSize, 40);
  assert.equal(scene.globe.enableLighting, false);
  displayService.configureTerrainRendering(scene, display, true);
  assert.equal(scene.globe.maximumScreenSpaceError, 4);
});

test("block updates exaggeration once and falls back to sampled height for unloaded edges", () => {
  const polygons = blockBoundary(collection);
  for (const point of polygons.flat(2)) point.height = 100;
  let visibleHeight;
  const viewer = { isDestroyed: () => false, scene: { globe: { getHeight: () => visibleHeight }, requestRender() {} } };
  const block = createTerrainBlock(viewer, polygons, 4, "#454940");
  const wall = block.source.entities.values.find(entity => entity.wall).wall;
  assert.equal(wall.maximumHeights.getValue()[0], 400.5);
  visibleHeight = 400; block.refresh();
  assert.equal(wall.maximumHeights.getValue()[0], 400.5);
  visibleHeight = 120; block.refresh();
  assert.equal(wall.maximumHeights.getValue()[0], 120.5);
});

test("perimeter sampling groups points by tile and limits simultaneous requests to four", async () => {
  const large = structuredClone(collection);
  large.features[0].geometry.coordinates = [[[[103,21],[104,21],[104,22],[103,22],[103,21]]]];
  let active = 0, peak = 0;
  const requested = new Set();
  const provider = {
    tilingScheme: new Cesium.GeographicTilingScheme(),
    availability: { computeMaximumLevelAtPosition: () => 11 },
    async requestTileGeometry(x, y, level) {
      const key = `${level}/${x}/${y}`;
      assert.ok(!requested.has(key), "A boundary tile must only be downloaded once");
      requested.add(key); active++; peak = Math.max(peak, active);
      await new Promise(resolve => setImmediate(resolve)); active--;
      return { interpolateHeight: () => 100 };
    },
  };
  const polygons = await sampleBlockBoundary(large, provider);
  assert.ok(requested.size > 4 && peak === 4);
  assert.ok(polygons.flat(2).every(point => point.height === 100));
});

test("hiding the base stops the obsolete perimeter job from draining more tiles", async () => {
  const large = structuredClone(collection);
  large.features[0].geometry.coordinates = [[[[103,21],[104,21],[104,22],[103,22],[103,21]]]];
  const controller = new AbortController();
  let requests = 0;
  const provider = {
    tilingScheme: new Cesium.GeographicTilingScheme(),
    availability: { computeMaximumLevelAtPosition: () => 11 },
    async requestTileGeometry() {
      requests++;
      if (requests === 4) controller.abort();
      await new Promise(resolve => setImmediate(resolve));
      return { interpolateHeight: () => 100 };
    },
  };
  await assert.rejects(sampleBlockBoundary(large, provider, controller.signal), error => error.name === "AbortError");
  assert.equal(requests, 4);
});
