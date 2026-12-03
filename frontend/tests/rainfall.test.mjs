import assert from "node:assert/strict";
import { test } from "node:test";
import { lastForecastDate, rainfallResultNote, vietnamDate } from "../src/rainfall.ts";

test("forecast dates use UTC+7 even when the browser timezone differs", () => {
  assert.equal(vietnamDate(new Date("2026-12-02T17:01:00Z")), "2026-12-03");
  assert.equal(vietnamDate(new Date("2026-12-03T16:59:00Z")), "2026-12-03");
  assert.equal(lastForecastDate("2026-12-31"), "2027-01-02");
});

test("result describes the rain actually used, including zero and its source", () => {
  const result = { rainfall_source: "open_meteo_forecast", prediction_date: "2026-12-03", rain_24h_mm: 0 };
  assert.match(rainfallResultNote(result, "2026-12-03"), /dự báo cho hôm nay.*0 mm.*Open-Meteo/);
  assert.match(rainfallResultNote(result, "2026-12-04"), /dự báo cho ngày 03\/12\/2026/);
  assert.match(rainfallResultNote({ ...result, rainfall_source: "manual" }), /nhập thủ công/);
  assert.doesNotMatch(rainfallResultNote({ ...result, rainfall_source: "manual" }), /dự báo/);
});
