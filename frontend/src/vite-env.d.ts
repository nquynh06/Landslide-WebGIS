/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string;
  readonly VITE_GEOSERVER_WMS_URL?: string;
  readonly VITE_GEOSERVER_LAYERS?: string;
  readonly VITE_CESIUM_TERRAIN_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
