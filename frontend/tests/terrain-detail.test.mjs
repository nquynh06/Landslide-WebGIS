import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
import * as Cesium from "cesium";
import { configureTerrainRendering, defaultTerrainDisplay } from "../src/terrain-display.ts";

// Exercise Cesium's installed refinement calculation, rather than duplicating its formula.
const source = readFileSync(new URL("../node_modules/@cesium/engine/Source/Scene/QuadtreePrimitive.js", import.meta.url), "utf8");
const start = source.indexOf("function screenSpaceError(");
const end = source.indexOf("\n}", start) + 2;
assert.ok(start >= 0 && end > start, "Review LOD regression when Cesium changes");
const screenSpaceError = vm.runInNewContext(`(${source.slice(start, end)})`, {
  SceneMode: Cesium.SceneMode, CesiumMath: Cesium.Math,
  OrthographicFrustum: Cesium.OrthographicFrustum,
  OrthographicOffCenterFrustum: Cesium.OrthographicOffCenterFrustum,
});
const levelZeroError = Cesium.TerrainProvider.getEstimatedLevelZeroGeometricErrorForAHeightmap(Cesium.Ellipsoid.WGS84, 65, 2);
const primitive = { _tileProvider: { getLevelMaximumGeometricError: level => levelZeroError / 2 ** level } };

function selectedLevel(display, distance, fogDensity = 0) {
  const scene = { globe: {}, fog: { enabled: true }, requestRender() {} };
  configureTerrainRendering(scene, display, false);
  const frustum = new Cesium.PerspectiveFrustum({ fov: Math.PI / 3, aspectRatio: 1.6 });
  const frame = { mode: Cesium.SceneMode.SCENE3D, camera: { frustum }, pixelRatio: 1,
    context: { drawingBufferHeight: 800 }, fog: { enabled: scene.fog.enabled, density: fogDensity, sse: 2 } };
  let level = 0;
  // Generated local tiles end at level 11; no test invents finer source data.
  while (level < 11 && screenSpaceError(primitive, frame, { level, _distance: distance }) > scene.globe.maximumScreenSpaceError) level++;
  return { level, scene };
}

test("regional views at 350–700 km retain level 10–11 terrain in detail mode", () => {
  for (const distance of [350000, 500000, 700000]) {
    const detail = selectedLevel(defaultTerrainDisplay, distance);
    const light = selectedLevel({ ...defaultTerrainDisplay, quality: "balanced" }, distance);
    assert.ok(detail.level >= 10, `At ${distance / 1000} km Cesium selected coarse level ${detail.level}`);
    assert.ok(detail.level >= light.level + 3);
  }
});

test("detail mode does not lose distant terrain to fog-based refinement reduction", () => {
  const clear = selectedLevel(defaultTerrainDisplay, 500000);
  const foggy = selectedLevel(defaultTerrainDisplay, 500000, 0.000003);
  assert.equal(foggy.level, clear.level);
  assert.equal(foggy.scene.fog.enabled, false);
});
