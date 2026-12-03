// Optional real BE check, independent of browser availability. Run from frontend/.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createServer } from "vite";

const server = await createServer({ server: { middlewareMode: true }, optimizeDeps: { noDiscovery: true, include: [] }, appType: "custom" });
try {
  const api = await server.ssrLoadModule("/src/api.ts");
  const status = await api.getPredictionStatus();
  assert.equal(status.status, "ready");
  const boundaries = await api.getProvinceBoundaries();
  assert.equal(boundaries.features.length, 4);
  const report = JSON.parse(await readFile(new URL("../../docs/reports/2026-12-03-postgis-import-verification.json", import.meta.url), "utf8"));
  const expected = report.api.prediction.result;
  const payload = {
    longitude: expected.longitude, latitude: expected.latitude,
    prediction_date: expected.prediction_date, rain_24h_mm: expected.rain_24h_mm,
    province: expected.province ?? "Son La",
  };
  const result = await api.submitPrediction(payload);
  assert.equal(result.prediction_status, "ok");
  assert.ok(Math.abs(result.score - expected.score) < 1e-12);
  assert.equal(result.predicted_label, expected.predicted_label);
  await assert.rejects(api.submitPrediction({ ...payload, rain_24h_mm: -1 }), error =>
    error instanceof api.ApiError && error.message.includes("rain_24h_mm"));
  console.log(JSON.stringify({ status: status.status, provinces: boundaries.features.length,
    prediction: result.prediction_status, score: result.score, invalidRain: "correctly rejected" }));
} finally {
  await server.close();
}
