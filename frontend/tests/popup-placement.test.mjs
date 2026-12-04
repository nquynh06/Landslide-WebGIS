import assert from "node:assert/strict";
import { test } from "node:test";
import { popupPlacement } from "../src/popup-placement.ts";

test("popup stays entirely above the pin even when expanded", () => {
  const pin = { x: 450, y: 300 };
  const layout = popupPlacement(pin, { width: 260, height: 350 }, { width: 900, height: 600 });
  assert.ok(layout);
  assert.ok(layout.top >= 8);
  assert.ok(layout.top + layout.height <= pin.y - 54);
  assert.ok(layout.maxHeight < 350);
});

test("top-edge anchor hides popup until selection is reframed rather than covering the icon", () => {
  assert.equal(popupPlacement({ x: 200, y: 100 }, { width: 260, height: 180 }, { width: 900, height: 600 }), null);
});

test("edge popup keeps its tip aligned to the pin and stays within the map", () => {
  const layout = popupPlacement({ x: 880, y: 400 }, { width: 260, height: 170 }, { width: 900, height: 600 });
  assert.ok(layout.left + 260 <= 892);
  assert.ok(layout.tipX <= 246);
});
