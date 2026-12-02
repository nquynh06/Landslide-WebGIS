const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

export const API_BASE_URL = apiBaseUrl.replace(/\/+$/, "");
export const GEOSERVER_WMS_URL = import.meta.env.VITE_GEOSERVER_WMS_URL ?? "";
export const GEOSERVER_LAYERS = (import.meta.env.VITE_GEOSERVER_LAYERS ?? "")
  .split(",")
  .map((layer) => layer.trim())
  .filter(Boolean);
export const CESIUM_TERRAIN_URL = import.meta.env.VITE_CESIUM_TERRAIN_URL ?? "";
