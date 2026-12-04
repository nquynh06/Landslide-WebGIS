import assert from "node:assert/strict";
import { test } from "node:test";
import * as Cesium from "cesium";
import { defaultTerrainDisplay } from "../src/terrain-display.ts";
import * as view from "../src/map-view.ts";

test("2D creates a genuinely flat Web Mercator map and forces OSM without changing 3D preferences", () => {
  const preferred = { ...defaultTerrainDisplay, mode: "satellite", exaggeration: 4, showBase: true, contours: true };
  const options = view.mapViewOptions("2d");
  assert.equal(options.sceneMode, Cesium.SceneMode.SCENE2D);
  assert.equal(options.scene3DOnly, false);
  assert.ok(options.mapProjection instanceof Cesium.WebMercatorProjection);
  const flat = view.displayForView("2d", preferred);
  assert.equal(flat.mode, "osm");
  assert.equal(flat.exaggeration, 1);
  assert.equal(flat.showBase, false);
  assert.equal(flat.contours, false);
  assert.equal(flat.reliefLighting, false);
  assert.equal(preferred.mode, "satellite");
  assert.equal(view.displayForView("3d", preferred), preferred);
  assert.equal(view.mapViewOptions("3d").scene3DOnly, true);
});

test("flat map masking retains polygon holes and multiple province islands", () => {
  const provinces = { type: "FeatureCollection", features: [{ type: "Feature", id: "A", properties: { province: "A" }, geometry: {
    type: "MultiPolygon", coordinates: [
      [[[102,21],[104,21],[104,23],[102,23],[102,21]], [[102.5,21.5],[103,21.5],[103,22],[102.5,22],[102.5,21.5]]],
      [[[105,21],[106,21],[106,22],[105,22],[105,21]]],
    ],
  } }] };
  assert.equal(view.locationInBoundaries({ longitude: 103.5, latitude: 22 }, provinces), true);
  assert.equal(view.locationInBoundaries({ longitude: 102.7, latitude: 21.7 }, provinces), false);
  assert.equal(view.locationInBoundaries({ longitude: 104.5, latitude: 21.5 }, provinces), false);
  assert.equal(view.locationInBoundaries({ longitude: 105.5, latitude: 21.5 }, provinces), true);
  assert.equal(view.locationInBoundaries({ longitude: 102, latitude: 21 }, provinces), true);
});
