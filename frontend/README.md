# Frontend — 3D Landslide WebGIS

React, TypeScript, CesiumJS, and Vite frontend. The initial screen displays dissolved province boundaries from FastAPI/PostGIS, optional GeoServer WMS overlays, a 3D terrain globe, and a left-side assessment panel.

## Run locally

From `frontend/`:

```powershell
npm ci
Copy-Item .env.example .env.local
npm run dev
```

Open `http://127.0.0.1:5173`. Configure `VITE_API_BASE_URL` when FastAPI is not at `http://localhost:8000/api/v1`.

The backend must allow the frontend origin using `FRONTEND_ORIGINS`. The database must contain `districts_4_provinces` for the four-province boundary endpoint.

## GeoServer layers

Follow the [Windows installation steps](../README.md#cài-và-bật-geoserver-trên-windows) and [project GeoServer setup](../docs/geoserver_setup.md) before configuring WMS. Importing data into PostGIS does not start GeoServer or publish its layers.

Set `VITE_GEOSERVER_WMS_URL` and comma-separated `VITE_GEOSERVER_LAYERS` in `.env.local`, using the published names shown in GeoServer (for example `workspace:distance_rivers_250m_corrected`). Enable GeoServer CORS for `http://127.0.0.1:5173` and `http://localhost:5173`; the browser does not connect to PostgreSQL or read raster paths directly.

The terrain globe tries `VITE_CESIUM_TERRAIN_URL` when configured, requiring its `layer.json` to exist. If that service is stopped or the tileset is missing, it tries public Esri WorldElevation3D. If both are unavailable, the map uses an ellipsoid and explicitly reports missing elevation. Attribution follows the provider that actually loaded.

To generate quantized-mesh tiles from the project's DEM, follow [terrain setup](../docs/terrain_setup.md). Generation uses GDAL and Docker once; neither is needed for the HTTP tile server. To serve the generated tiles, run this from the repository root in a separate terminal:

```powershell
python backend/scripts/serve_terrain_tiles.py --tileset-root data/terrain --port 8001
```

Set `VITE_CESIUM_TERRAIN_URL=http://127.0.0.1:8001/tilesets/dem` in `frontend/.env.local`, then restart Vite if it was already running. Keep the tile server running while using the frontend. The root is the parent of `dem`; the server preserves the real `layer.json` format/availability/extensions and detects gzip from the actual tile bytes. Run `node tests/live-terrain.mjs` from `frontend/` to verify local loading and real Cesium quantized-mesh decoding. OpenStreetMap imagery and terrain are clipped to the four province boundaries; terrain height is exaggerated 2.5× for visibility. Use the mouse wheel to zoom and middle-drag or Ctrl+left-drag to tilt the camera.

## Model, rainfall, and date

The panel selects a province, map coordinate, rainfall source and date. Default forecast mode fetches Open-Meteo / ECMWF IFS daily precipitation through BE for today and the next two days in UTC+7. Manual mode accepts required daily rainfall in mm (`rain_24h_mm`); empty, negative or nonfinite values prevent submission and 0 mm is valid. The final Logistic Regression uses 47 GIS features in a fixed **3.5 km** region plus rainfall.

The backend loads the frozen LR bundle from `backend/models/landslide_lr.joblib` and validates PostGIS sources. Until GIS is imported or the model runtime is ready, the button stays disabled. Use **Kiểm tra lại model / GIS** after setup. See [QGIS → PostGIS setup](../docs/qgis_postgis_setup.md).

Forecast mode retrieves full calendar-day precipitation (00:00–24:00 UTC+7), including future hours for today. Result cards explicitly state forecast/manual source, target day, amount and forecast retrieval time. BE fetches the rain used for inference; FE does not supply an editable amount in forecast mode. Inputs changing during a pending request invalidate that result; stale forecast responses are ignored. See [setup and API checks](../docs/rainfall_setup.md). No API key is needed for the non-commercial provider endpoint.

The result displays score, original model threshold, rainfall and GIS coverage; it is not a calibrated event probability or an official warning. Forecast grid-cell rain differs from the CMORPH regional average used in training; forecast-input performance has not been evaluated. Historical-event catalog records are not model inputs.

## Build

```powershell
npm run build
```

## Regression checks

Use Node 24+ for the built-in TypeScript test runner. No extra test dependency is required.

```powershell
npm test
node tests/live-api.mjs
```

The first command tests terrain fallback, exact picking coordinates, selection clearing, API error handling, framebuffer limits and the bounded WebGL recovery budget. The optional second command calls the running backend and compares its prediction with the stored reference report.

For actual WebGL loss/recovery checks, open `http://127.0.0.1:5173/tests/map-lifecycle.html` on the dev server. Use **Lose WebGL context**, then **Inspect map**. During loss the render error must stay null. The first context restoration, or a two-second timeout if restoration does not arrive, rebuilds the map once in light mode. Inspect the new canvas: the drawing buffer must return to 640×480 and renderCount must increase. A second context loss must offer **Tải lại bản đồ nhẹ** without starting an automatic rebuild loop. Collapse/expand and unmount/remount must also recover. This fixture is not part of the production build.

The map pauses rendering for hidden/zero-size/lost WebGL contexts. Rendering is limited to 30 FPS and a 1280×800 drawing buffer (the CSS map size is unchanged); antialiasing and HDR are disabled. Province changes move the camera without rebuilding province geometry. Light mode temporarily disables elevation and polygon clipping while retaining boundaries, point selection and prediction. Use **Tải lại bản đồ nhẹ** to retry manually if automatic recovery is exhausted.

The boundary API simplifies display geometry at a 100 m tolerance without editing stored source geometry or model inputs. Restart FastAPI after updating this backend code, then hard-refresh the frontend with **Ctrl+Shift+R**. GeoServer WMS remains a separate service; importing rasters into PostGIS does not publish or start WMS.
