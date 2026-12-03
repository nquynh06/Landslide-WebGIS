import assert from "node:assert/strict";
import { test } from "node:test";
import { renderMapFrame, recoverMapOnce, createMapWithinBudget } from "../src/map-services.ts";

function scene(width = 2400, height = 1600) {
  let scale = 1;
  const calls = { resize: 0, render: 0 };
  const canvas = { clientWidth: width, clientHeight: height };
  const gl = {
    isContextLost: () => false,
    get drawingBufferWidth() { return Math.floor(width * scale); },
    get drawingBufferHeight() { return Math.floor(height * scale); },
  };
  const viewer = {
    canvas, get resolutionScale() { return scale; }, set resolutionScale(value) { scale = value; },
    resize: () => { calls.resize++; }, render: () => { calls.render++; },
  };
  return { viewer, gl, calls };
}

test("large screens render within a 1280x800 GPU buffer budget", () => {
  const { viewer, gl, calls } = scene();
  renderMapFrame(viewer, gl);
  assert.ok(gl.drawingBufferWidth <= 1280);
  assert.ok(gl.drawingBufferHeight <= 800);
  assert.equal(calls.render, 1);
});

test("lost contexts and zero-sized map panels skip rendering", () => {
  const hidden = scene(0, 480);
  renderMapFrame(hidden.viewer, hidden.gl);
  assert.equal(hidden.calls.render, 0);
  const lost = scene();
  lost.gl.isContextLost = () => true;
  renderMapFrame(lost.viewer, lost.gl);
  assert.equal(lost.calls.resize, 0);
  assert.equal(lost.calls.render, 0);
});

test("zero drawing buffer is not rendered even before the context-loss event", () => {
  const { viewer, calls } = scene();
  const gl = { isContextLost: () => false, drawingBufferWidth: 0, drawingBufferHeight: 0 };
  renderMapFrame(viewer, gl);
  assert.equal(calls.render, 0);
});

test("rapid restore events and the timeout share one automatic rebuild budget", () => {
  const budget = { current: 0 };
  let rebuilds = 0;
  const rebuild = () => { rebuilds++; };
  assert.equal(recoverMapOnce(budget, rebuild), true);
  assert.equal(recoverMapOnce(budget, rebuild), false);
  assert.equal(recoverMapOnce(budget, rebuild), false);
  assert.equal(rebuilds, 1);
});

test("initial WebGL allocation is capped before Cesium's constructor runs", () => {
  const container = { style: { maxWidth: "", maxHeight: "" } };
  const value = createMapWithinBudget(container, () => {
    assert.equal(container.style.maxWidth, "1280px");
    assert.equal(container.style.maxHeight, "800px");
    return "created";
  });
  assert.equal(value, "created");
  assert.deepEqual(container.style, { maxWidth: "", maxHeight: "" });
});

test("failed constructor removes stale Cesium DOM and restores layout before retry", () => {
  let clears = 0;
  const container = { style: { maxWidth: "90%", maxHeight: "" }, replaceChildren: () => { clears++; } };
  assert.throws(() => createMapWithinBudget(container, () => { throw new Error("GPU unavailable"); }));
  assert.equal(clears, 1);
  assert.deepEqual(container.style, { maxWidth: "90%", maxHeight: "" });
});
