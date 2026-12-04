import assert from "node:assert/strict";
import { after, test } from "node:test";
import { createServer } from "vite";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

const server = await createServer({ cacheDir: "node_modules/.vite-test-ui", server: { middlewareMode: true, hmr: false }, optimizeDeps: { noDiscovery: true, include: [] }, appType: "custom" });
after(() => server.close());
const { MapPointPopup } = await server.ssrLoadModule("/src/MapPointPopup.tsx");
const { ProvincePredictionPanel, ScanProgress } = await server.ssrLoadModule("/src/ProvincePredictionPanel.tsx");
const { MapPinMarker } = await server.ssrLoadModule("/src/MapSelectionOverlay.tsx");
const { MapModeSwitch } = await server.ssrLoadModule("/src/MapModeSwitch.tsx");

test("manual popup shows resolved province and exact coordinates before scoring", () => {
  const html = renderToStaticMarkup(createElement(MapPointPopup, {
    location: { longitude: 103.1234567, latitude: 21.7654321 },
    address: { province: "Son La", district: "Mai Son" }, onClose() {},
  }));
  assert.match(html, /Mai Son, Son La/);
  assert.match(html, /21\.765432/);
  assert.match(html, /103\.123457/);
  assert.match(html, /3,5 km/);
  assert.doesNotMatch(html, /Điểm model LR/);
});

test("region popup renders score, real zero rain and regional features", () => {
  const html = renderToStaticMarkup(createElement(MapPointPopup, {
    location: { longitude: 103.5, latitude: 21.5 }, onClose() {},
    result: { rank: 2, province: "Son La", district: "Mai Son", prediction_date: "2026-12-04",
      score: 0.87654, rain_24h_mm: 0, rainfall_source: "open_meteo_forecast", gis_coverage: 0.95,
      threshold: 0.3, features: { elevation_mean: 1200, slope_mean: 15.5, landcover_fraction_10: 0.5 } },
  }));
  assert.match(html, /Vùng xếp hạng #2/);
  assert.match(html, /0\.8765/);
  assert.match(html, />0 mm</);
  assert.match(html, /Cao độ TB vùng/);
  assert.match(html, /3 thông số GIS/);
  assert.match(html, /thống kê trong vùng/);
  assert.match(html, /Hiển thị chi tiết/);
  const compact = html.split('<details')[0];
  assert.doesNotMatch(compact, /Độ phủ GIS|Ngưỡng phân loại|Nguồn mưa/);
  assert.doesNotMatch(html, /<details[^>]*\bopen(?:\s|=|>)/);
});

test("scan control offers all provinces and at most 20 regions", () => {
  const html = renderToStaticMarkup(createElement(ProvincePredictionPanel, {
    provinces: ["Dien Bien", "Lai Chau", "Son La", "Yen Bai"], ready: true,
    onResult() {}, onFocus() {}, onClear() {},
  }));
  assert.match(html, /Cả 4 tỉnh nghiên cứu/);
  for (const name of ["Dien Bien", "Lai Chau", "Son La", "Yen Bai"]) assert.ok(html.includes(name));
  assert.match(html, /20 vùng/);
  assert.doesNotMatch(html, /25 vùng/);
  assert.match(html, /type="date"/);
});

test("progress bar reflects the server count and does not show 100 before results", () => {
  const html = renderToStaticMarkup(createElement(ScanProgress, { progress: {
    stage: "gis", percent: 43, completed: 350, total: 809, message: "Đã trích xuất GIS 350/809 vùng",
  } }));
  assert.match(html, /aria-valuenow="43"/);
  assert.match(html, /350\/809/);
  assert.match(html, /width:43%/);
  const waiting = renderToStaticMarkup(createElement(ScanProgress, { progress: { percent: 100 } }));
  assert.match(waiting, /aria-valuenow="99"/);
});

test("map marker uses native vector geometry and a separate lightweight CSS ripple", () => {
  const html = renderToStaticMarkup(createElement(MapPinMarker, {
    pin: { id: "region-prediction-12", rank: 12, label: "Chọn vùng #12 · Son La" },
    selected: true, animationVersion: 2, onClick() {},
  }));
  assert.match(html, /<svg[^>]*viewBox="0 0 36 46"/);
  assert.match(html, /map-pin-ripple/);
  assert.match(html, /aria-pressed="true"/);
  assert.match(html, /<text[^>]*>12<\/text>/);
  assert.doesNotMatch(html, /<canvas|<img/);
});

test("mode switch exposes distinct 2D OSM and 3D choices with the current mode selected", () => {
  const html = renderToStaticMarkup(createElement(MapModeSwitch, { value: "2d", onChange() {} }));
  assert.match(html, /role="group" aria-label="Chế độ bản đồ"/);
  assert.match(html, /aria-pressed="true"[^>]*title="Bản đồ 2D OpenStreetMap cắt theo 4 tỉnh"/);
  assert.match(html, /aria-pressed="false"[^>]*title="Bản đồ địa hình 3D"/);
});
