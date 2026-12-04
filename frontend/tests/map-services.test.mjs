import assert from "node:assert/strict";
import { test } from "node:test";
import * as Cesium from "cesium";

test("working local terrain stays local without loading a second provider", async (t) => {
  const { loadTerrain } = await import("../src/map-services.ts");
  const local = { name: "DEM" };
  t.mock.method(Cesium.Resource, "fetchJson", async () => ({ tiles: ["{z}/{x}/{y}.terrain"] }));
  const localLoader = t.mock.method(Cesium.CesiumTerrainProvider, "fromUrl", async () => local);
  const publicLoader = t.mock.method(Cesium.ArcGISTiledElevationTerrainProvider, "fromUrl", async () => {
    throw new Error("Should not fetch public terrain when local works.");
  });
  const result = await loadTerrain("http://127.0.0.1:8001/tilesets/dem");
  assert.equal(result.provider, local);
  assert.equal(result.source, "local");
  assert.equal(publicLoader.mock.callCount(), 0);
  assert.equal(localLoader.mock.calls[0].arguments[1]?.requestVertexNormals, true);
});

test("satellite imagery uses the credited public Esri service with feature identification disabled", async (t) => {
  const services = await import("../src/map-services.ts");
  const provider = { credit: new Cesium.Credit("Esri source attribution") };
  const loader = t.mock.method(Cesium.ArcGisMapServerImageryProvider, "fromUrl", async () => provider);
  assert.equal(await services.loadSatelliteImagery(), provider);
  assert.match(loader.mock.calls[0].arguments[0], /^https:\/\/services\.arcgisonline\.com\/ArcGIS\/rest\/services\/World_Imagery\/MapServer$/);
  assert.equal(loader.mock.calls[0].arguments[1].enablePickFeatures, false);
});

test("satellite recovery observes successful tiles while preserving failures and throttled requests", async (t) => {
  const { loadSatelliteImagery } = await import("../src/map-services.ts");
  let state = "throttled", successes = 0;
  const image = {};
  const provider = { requestImage() {
    if (state === "throttled") return undefined;
    if (state === "failure") return Promise.reject(new Error("Tile unavailable"));
    return Promise.resolve(image);
  } };
  t.mock.method(Cesium.ArcGisMapServerImageryProvider, "fromUrl", async () => provider);
  const loaded = await loadSatelliteImagery(() => successes++);
  assert.equal(loaded.requestImage(), undefined);
  state = "failure"; await assert.rejects(loaded.requestImage(), /Tile unavailable/);
  assert.equal(successes, 0);
  state = "success"; assert.equal(await loaded.requestImage(), image);
  assert.equal(successes, 1);
});

test("terrain local unavailable falls back to Esri and reports its actual source", async (t) => {
  const { loadTerrain } = await import("../src/map-services.ts");
  const publicTerrain = { name: "public terrain" };
  t.mock.method(Cesium.Resource, "fetchJson", async () => { throw new Error("404"); });
  t.mock.method(Cesium.CesiumTerrainProvider, "fromUrl", async () => { throw new Error("8001 unavailable"); });
  t.mock.method(Cesium.ArcGISTiledElevationTerrainProvider, "fromUrl", async () => publicTerrain);
  const result = await loadTerrain("http://127.0.0.1:8001/tilesets/dem");
  assert.equal(result.provider, publicTerrain);
  assert.equal(result.source, "esri");
});

test("unavailable terrain sources return an explicit ellipsoid fallback", async (t) => {
  const { loadTerrain } = await import("../src/map-services.ts");
  t.mock.method(Cesium.Resource, "fetchJson", async () => { throw new Error("offline"); });
  t.mock.method(Cesium.CesiumTerrainProvider, "fromUrl", async () => { throw new Error("offline"); });
  t.mock.method(Cesium.ArcGISTiledElevationTerrainProvider, "fromUrl", async () => { throw new Error("offline"); });
  const result = await loadTerrain("http://127.0.0.1:8001/tilesets/dem");
  assert.ok(result.provider instanceof Cesium.EllipsoidTerrainProvider);
  assert.equal(result.source, "ellipsoid");
});

test("clicks follow the visible terrain surface instead of the reference ellipsoid", async () => {
  const { pickMapLocation } = await import("../src/map-services.ts");
  let ellipsoidCalls = 0;
  const ray = {};
  const viewer = {
    camera: { getPickRay: () => ray, pickEllipsoid: () => { ellipsoidCalls++; return Cesium.Cartesian3.fromDegrees(100, 20); } },
    scene: { globe: { pick: (value) => { assert.equal(value, ray); return Cesium.Cartesian3.fromDegrees(103.6, 21.2, 1500); } } },
  };
  const result = pickMapLocation(viewer, new Cesium.Cartesian2(100, 100));
  assert.ok(Math.abs(result.longitude - 103.6) < 1e-10);
  assert.ok(Math.abs(result.latitude - 21.2) < 1e-10);
  assert.equal(ellipsoidCalls, 0);
});

test("a click in the sky does not create a location", async () => {
  const { pickMapLocation } = await import("../src/map-services.ts");
  const viewer = { camera: { getPickRay: () => ({}) }, scene: { globe: { pick: () => undefined } } };
  assert.equal(pickMapLocation(viewer, new Cesium.Cartesian2()), null);
});

test("map coordinates retain precision required by circle-edge model cells", async () => {
  const { pickMapLocation } = await import("../src/map-services.ts");
  const longitude = 103.60661588145369;
  const latitude = 21.259596332656518;
  const viewer = { camera: { getPickRay: () => ({}) }, scene: { globe: {
    pick: () => Cesium.Cartesian3.fromDegrees(longitude, latitude),
  } } };
  const result = pickMapLocation(viewer, new Cesium.Cartesian2());
  assert.ok(Math.abs(result.longitude - longitude) < 1e-12);
  assert.ok(Math.abs(result.latitude - latitude) < 1e-12);
});

test("missing local layer.json never reports terrain ready through Cesium legacy fallback", async (t) => {
  const { loadTerrain } = await import("../src/map-services.ts");
  t.mock.method(Cesium.Resource, "fetchJson", async () => { throw new Error("404 layer.json"); });
  const legacy = t.mock.method(Cesium.CesiumTerrainProvider, "fromUrl", async () => ({ name: "legacy without metadata" }));
  const publicTerrain = { name: "public" };
  t.mock.method(Cesium.ArcGISTiledElevationTerrainProvider, "fromUrl", async () => publicTerrain);
  const result = await loadTerrain("http://127.0.0.1:8001/tilesets/missing");
  assert.equal(result.provider, publicTerrain);
  assert.equal(result.source, "esri");
  assert.equal(legacy.mock.callCount(), 0);
});

test("clearing a selection requests a new frame in an idle scene", async () => {
  const { updateSelectedLocation } = await import("../src/map-services.ts");
  let removed, frames = 0;
  const viewer = { entities: { removeById: id => { removed = id; } }, scene: { requestRender: () => { frames++; } } };
  updateSelectedLocation(viewer, null);
  assert.equal(removed, "prediction-location");
  assert.equal(frames, 1);
});

test("selected point has a teardrop pin and an exact 3.5 km analysis circle", async () => {
  const { updateSelectedLocation } = await import("../src/map-services.ts");
  const entities = new Cesium.EntityCollection();
  updateSelectedLocation({ entities, scene: { requestRender() {} } }, { longitude: 103.5, latitude: 21.5 });
  const selected = entities.getById("prediction-location");
  assert.ok(selected.billboard);
  assert.equal(selected.point, undefined);
  assert.equal(selected.ellipse.semiMajorAxis.getValue(), 3500);
  assert.equal(selected.ellipse.semiMinorAxis.getValue(), 3500);
  assert.equal(selected.billboard.heightReference.getValue(), Cesium.HeightReference.CLAMP_TO_GROUND);
  assert.ok(selected.polyline, "The radius boundary should be visible on terrain");
  assert.equal(selected.polyline.clampToGround.getValue(), true);
});

test("analysis-circle terrain clicks remain available for selecting nearby points", async () => {
  const { pickedMarkerId } = await import("../src/map-services.ts");
  const entity = new Cesium.Entity({ id: "prediction-location" });
  const billboards = new Cesium.BillboardCollection();
  const pin = billboards.add({});
  assert.equal(pickedMarkerId({ id: entity, primitive: pin }), "prediction-location");
  assert.equal(pickedMarkerId({ id: entity, primitive: {} }), null);
  assert.equal(pickedMarkerId(undefined), null);
  billboards.destroy();
});
