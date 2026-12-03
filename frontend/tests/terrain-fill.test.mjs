import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
import { patchTerrainFill } from "../scripts/patch-cesium-terrain.mjs";

// Exercise the installed Cesium function, including its real early-return order.
const source = readFileSync(new URL("../node_modules/@cesium/engine/Source/Scene/GlobeSurfaceTileProvider.js", import.meta.url), "utf8");
const start = source.indexOf("function addDrawCommandsForTile(");
const end = source.indexOf("\n}", start) + 2;
assert.ok(start >= 0 && end > start, "Cesium draw function must remain available for the regression");
const draw = source.slice(start, end);

function clippedTileDraw(tile) {
  const addDrawCommands = vm.runInNewContext(`(${draw})`, {
    defined: value => value !== undefined && value !== null,
    isTileClippedAwayByInversePolygons: () => true,
    TerrainFillMesh: class {
      update() { this.mesh = { eastIndicesNorthToSouth: [0, 1] }; }
    },
  });
  const frameState = { get creditDisplay() { assert.fail("Clipped tiles must not submit draw commands"); } };
  addDrawCommands({}, tile, frameState);
}

test("inverse-clipped tile builds its fill mesh before a neighbor stitches its east edge", () => {
  const tile = { data: {} };
  clippedTileDraw(tile);
  assert.deepEqual(tile.data.fill?.mesh?.eastIndicesNorthToSouth, [0, 1]);
});

test("inverse clipping updates an existing fill whose mesh has not been created", () => {
  let updates = 0;
  const fill = { mesh: undefined, update() { updates++; this.mesh = {}; } };
  clippedTileDraw({ data: { fill } });
  assert.equal(updates, 1);
  assert.ok(fill.mesh);
});

test("inverse-clipped tile with real terrain does not create an unnecessary fill", () => {
  const tile = { data: { vertexArray: {} } };
  clippedTileDraw(tile);
  assert.equal(tile.data.fill, undefined);
});

test("terrain patch is repeatable and refuses an unknown vendor source", () => {
  assert.equal(patchTerrainFill(source), source);
  assert.throws(() => patchTerrainFill("vendor source changed"), /review the #13967 patch/);
});
