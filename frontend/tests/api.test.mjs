import assert from "node:assert/strict";
import { after, test } from "node:test";
import { createServer } from "vite";

const server = await createServer({ cacheDir: "node_modules/.vite-test-api", server: { middlewareMode: true, hmr: false }, optimizeDeps: { noDiscovery: true, include: [] }, appType: "custom" });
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

test("region scan sends the date, all-province scope and maximum result count", async (t) => {
  t.mock.method(globalThis, "fetch", async (url, init) => {
    assert.equal(new URL(url).pathname, "/api/v1/predictions/regions");
    assert.deepEqual(JSON.parse(init.body), { prediction_date: "2026-12-04", province: null, limit: 20 });
    return new Response(JSON.stringify({ points: [] }));
  });
  assert.deepEqual(await api.submitRegionPrediction({ prediction_date: "2026-12-04", province: null, limit: 20 }), { points: [] });
});

test("location popup queries coordinates instead of trusting the selected province", async (t) => {
  t.mock.method(globalThis, "fetch", async url => {
    const parsed = new URL(url);
    assert.equal(parsed.pathname, "/api/v1/boundaries/location");
    assert.equal(parsed.searchParams.get("longitude"), "103.51");
    assert.equal(parsed.searchParams.get("latitude"), "21.25");
    return new Response(JSON.stringify({ province: "Son La", district: "Mai Son" }));
  });
  assert.equal((await api.getLocationAddress({ longitude: 103.51, latitude: 21.25 })).province, "Son La");
});

test("scan stream decodes fragmented Vietnamese progress and waits for a result", async t => {
  const events = [
    { type: "progress", data: { stage: "gis", percent: 40, completed: 3, total: 10, message: "Đã xử lý 3/10 vùng" } },
    { type: "progress", data: { stage: "rainfall", percent: 85, completed: 0, total: 8, message: "Đang lấy mưa" } },
    { type: "result", data: { points: [] } },
  ];
  const bytes = new TextEncoder().encode(events.map(e => JSON.stringify(e)).join("\n") + "\n");
  t.mock.method(globalThis, "fetch", async (url, init) => {
    assert.equal(new URL(url).pathname, "/api/v1/predictions/regions/stream");
    assert.equal(JSON.parse(init.body).limit, 20);
    return new Response(new ReadableStream({ start(controller) {
      for (let i = 0; i < bytes.length; i += 7) controller.enqueue(bytes.slice(i, i + 7));
      controller.close();
    } }));
  });
  const updates = [];
  const result = await api.streamRegionPrediction({ prediction_date: "2026-12-04", province: null, limit: 20 }, p => updates.push(p));
  assert.equal(updates[0].message, "Đã xử lý 3/10 vùng");
  assert.deepEqual(updates.map(p => p.percent), [40, 85]);
  assert.deepEqual(result, { points: [] });
});

test("a disconnected scan stream never reports completion", async t => {
  t.mock.method(globalThis, "fetch", async () => new Response('{"type":"progress","data":{"percent":40}}\n'));
  await assert.rejects(api.streamRegionPrediction({}, () => {}), /gián đoạn/);
});

test("stream service errors retain the actual backend error", async t => {
  t.mock.method(globalThis, "fetch", async () => new Response(JSON.stringify({ type: "error", error: { code: "RAINFALL_UNAVAILABLE", message: "Không lấy được mưa" } }) + "\n"));
  await assert.rejects(api.streamRegionPrediction({}, () => {}), error => error.code === "RAINFALL_UNAVAILABLE" && error.message === "Không lấy được mưa");
});
