import type { PredictionResult } from "./types";

export function vietnamDate(now = new Date()): string {
  return new Date(now.getTime() + 7 * 60 * 60 * 1000).toISOString().slice(0, 10);
}

export function lastForecastDate(today = vietnamDate()): string {
  return new Date(Date.parse(`${today}T00:00:00Z`) + 2 * 86400000).toISOString().slice(0, 10);
}

export function rainfallResultNote(result: Pick<PredictionResult, "rainfall_source" | "prediction_date" | "rain_24h_mm">, today = vietnamDate()): string {
  const day = result.prediction_date.split("-").reverse().join("/");
  if (result.rainfall_source === "open_meteo_forecast") {
    const target = result.prediction_date === today ? `hôm nay (${day})` : `ngày ${day}`;
    return `Sử dụng lượng mưa dự báo cho ${target}: ${result.rain_24h_mm} mm. Nguồn: Open-Meteo / ECMWF IFS; tổng ngày UTC+7.`;
  }
  return `Sử dụng lượng mưa nhập thủ công: ${result.rain_24h_mm} mm, ngày ${day} (UTC+7).`;
}
