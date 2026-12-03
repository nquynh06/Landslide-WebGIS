import assert from "node:assert/strict";
import { after, test } from "node:test";
import { createServer } from "vite";

const server = await createServer({ server: { middlewareMode: true }, optimizeDeps: { noDiscovery: true, include: [] }, appType: "custom" });
after(() => server.close());
const api = await server.ssrLoadModule("/src/api.ts");

test("API 422 displays the invalid field and its validation message", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response(JSON.stringify({
    detail: [{ loc: ["body", "rain_24h_mm"], msg: "Input should be greater than or equal to 0" }],
  }), { status: 422 }));
  await assert.rejects(api.submitPrediction({}), error =>
    error instanceof api.ApiError && error.message.includes("rain_24h_mm") && error.message.includes("greater than"));
});

test("API returning HTML produces a useful server error instead of JSON parse failure", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response("<html>Bad Gateway</html>", { status: 502 }));
  await assert.rejects(api.getPredictionStatus(), error => error instanceof api.ApiError && /502/.test(error.message));
});

test("backend network failure tells the user which service needs starting", async (t) => {
  t.mock.method(globalThis, "fetch", async () => { throw new TypeError("Failed to fetch"); });
  await assert.rejects(api.getPredictionStatus(), error =>
    error instanceof api.ApiError && /backend/i.test(error.message));
});

test("API structured service errors retain the backend code and message", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response(JSON.stringify({
    detail: { code: "MODEL_UNAVAILABLE", message: "GIS sources unavailable" },
  }), { status: 503 }));
  await assert.rejects(api.getPredictionStatus(), error =>
    error.code === "MODEL_UNAVAILABLE" && error.message === "GIS sources unavailable");
});

test("HTTP 200 with non-JSON body is reported as an invalid API response", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response("<html>Vite index</html>"));
  await assert.rejects(api.getProvinceBoundaries(), error =>
    error instanceof api.ApiError && /200/.test(error.message));
});

test("forecast request keeps exact coordinates and the selected date", async (t) => {
  t.mock.method(globalThis, "fetch", async (url) => {
    const parsed = new URL(url);
    assert.equal(parsed.pathname, "/api/v1/rainfall/forecast");
    assert.equal(parsed.searchParams.get("longitude"), "103.60661588145369");
    assert.equal(parsed.searchParams.get("prediction_date"), "2026-12-03");
    return new Response(JSON.stringify({ rain_24h_mm: 0 }));
  });
  const result = await api.getRainfallForecast({ longitude: 103.60661588145369, latitude: 21.25 }, "2026-12-03");
  assert.equal(result.rain_24h_mm, 0);
});
