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

## Terrain display

Scroll the left panel to **HIỂN THỊ ĐỊA HÌNH**. Choose OSM, **Ảnh vệ tinh · Esri World Imagery**, elevation colors (three palettes), a single terrain color, or GLiM surface geology. **Xem nghiêng** and **Nhìn từ trên** frame the selected province. Palette changes preserve camera position. Elevation colors and contour intervals use real heights; vertical exaggeration (1–5×) changes only the display. WMS overlays are shown in OSM and satellite modes.

Satellite mode reads the public `https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer` service; no additional local installation or key is configured for that endpoint. It needs Internet access. The source's current attribution is supplied by the Cesium ArcGIS provider, and loading errors are shown explicitly. The imagery is a mosaic from different capture dates, not a live feed or a new elevation model. The current terrain provider and model data stay unchanged. Use `node tests/live-satellite.mjs` for metadata/CORS/JPEG checks; this does not test browser rendering.

**Chi tiết địa hình** defaults to **Chi tiết toàn vùng** (`maximumScreenSpaceError=0.125`), disables fog-based terrain coarsening and raises the terrain cache target to 160 tiles. A geographic bounding rectangle around the study area limits quadtree traversal; polygon clipping still defines the exact edge. Use **Toàn vùng** to frame all four provinces. The map shows queued terrain tile loading; wait for that indicator to disappear before assessing final detail. Use **Nhẹ** (`4`, normal fog, cache target 40) if interaction is slow. Cesium protects visible tiles from cache eviction, so this target is not a hard limit on tile count or GPU memory. The 30 FPS/1280×800 GPU budget remains in place.

**Chiếu sáng nổi địa hình** uses fixed northwest illumination at 35°, with softer contrast over imagery. Local quantized-mesh loading requests the `octvertexnormals` extension so lighting follows mountain slopes rather than only the ellipsoid. Existing generated tiles already contain these normals; no regeneration is needed. This improves the use of the existing 250 m DEM, without adding detail absent from that source. Distant detail remains subject to screen resolution and the camera's distance, rather than forcing every terrain tile to its maximum level.

**Hiện đế khối địa hình (thử nghiệm)** is opt-in. It builds a solid-color wall along the dissolved study-area boundary and a closed floor. The wall follows the currently loaded terrain and updates after camera/tile changes. The floor is a display plinth at −2000 m, not measured depth, soil thickness or subsurface geology. Skirts are hidden while the plinth is present and restored when it is disabled. If terrain or perimeter heights cannot load, the plinth stays unavailable and the map reports the problem. The current GPU appearance still needs verification: an earlier oblique-view screenshot showed a dark area over part of the surface, and the in-app browser became unavailable before the final appearance could be checked. Disable the plinth if it obscures terrain; CPU geometry checks do not establish correct GPU occlusion.

GLiM uses `/api/v1/boundaries/lithology` directly from PostGIS, without requiring GeoServer. Its legend groups rock types, not landslide risk. `/api/v1/boundaries/study-area` dissolves province borders before simplifying display geometry, so no internal province walls are created. Both endpoints are read-only and leave model inputs unchanged. Restart BE after pulling these changes.

Run `node tests/live-terrain-block.mjs` with BE and terrain running to sample the real perimeter and validate Cesium wall/floor geometry. This is a CPU/data check; it does not verify GPU appearance. The dev tilt fixture also provides the display controls and **Render current view** to explicitly update a background test tab.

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

The first command tests terrain fallback, exact picking coordinates, selection clearing, API error handling, framebuffer limits, the bounded WebGL recovery budget and inverse-clipped terrain fill creation. The optional second command calls the running backend and compares its prediction with the stored reference report.

For tilt checks with the real local DEM, start BE and the terrain server, then open `http://127.0.0.1:5173/tests/terrain-tilt.html`. Keep **Clip province boundaries** checked and click **Run tilt sweep**. This dev-only fixture renders at least 648 frames over 36 combinations of location, zoom and pitch (down to −8°). Expect `passed`, `source: local`, empty `faults` and `contextLost: false`. `clippedFillUpdates` counts fill updates for tiles outside the clipping boundary; it verifies that the previously skipped path is exercised. No source DEM or database data is changed.

For distant-detail checks, use **Regional view at 500 km**, then **Render current view** until the terrain queue settles, and **Inspect terrain**. `renderedLevels` reports actual rendered tile levels; compare detail and light modes with the same camera. `terrain-detail.test.mjs` executes the installed Cesium refinement formula for 350–700 km regional-view scenarios at an 800-pixel drawing buffer; it guards against coarse level 7–8 selection and fog lowering resolution. This CPU calculation is not a GPU/FPS test.

`node tests/live-regional-terrain.mjs` downloads and decodes all available level 10–11 tiles in the study area's bounding rectangle, using four concurrent requests. Restart the terrain server after updating its code: its connection backlog is increased to handle bursts of tile requests during regional refinement. Running multiple terrain-server processes on port 8001 is unnecessary.

Cesium 1.148.0 contains [upstream issue #13967](https://github.com/CesiumGS/cesium/issues/13967): inverse clipping returns before generating a terrain fill mesh, and a neighboring tile can crash with `eastIndicesNorthToSouth` (or another edge name) when the camera tilts. `scripts/patch-cesium-terrain.mjs` moves that return after fill creation, preserving both elevation and province clipping. It runs automatically after installation and before dev/build, and refuses an unrecognized source layout. Production uses `rebuildCesium: true` so it includes the patched source instead of the affected vendor bundle. When upgrading Cesium, review/remove the patch after confirming an upstream fix; do not bypass a patch error.

If Vite was already running before this fix, stop FE and run `npm run dev -- --force` once, then hard-refresh the browser with **Ctrl+Shift+R** to discard the old optimized Cesium module.

For actual WebGL loss/recovery checks, open `http://127.0.0.1:5173/tests/map-lifecycle.html` on the dev server. Use **Lose WebGL context**, then **Inspect map**. During loss the render error must stay null. The first context restoration, or a two-second timeout if restoration does not arrive, rebuilds the map once in light mode. Inspect the new canvas: the drawing buffer must return to 640×480 and renderCount must increase. A second context loss must offer **Tải lại bản đồ nhẹ** without starting an automatic rebuild loop. Collapse/expand and unmount/remount must also recover. This fixture is not part of the production build.

The map pauses rendering for hidden/zero-size/lost WebGL contexts. Rendering is limited to 30 FPS and a 1280×800 drawing buffer (the CSS map size is unchanged); antialiasing and HDR are disabled. Province changes move the camera without rebuilding province geometry. Light mode temporarily disables elevation and polygon clipping while retaining boundaries, point selection and prediction. Use **Tải lại bản đồ nhẹ** to retry manually if automatic recovery is exhausted.

The boundary API simplifies display geometry at a 100 m tolerance without editing stored source geometry or model inputs. Restart FastAPI after updating this backend code, then hard-refresh the frontend with **Ctrl+Shift+R**. GeoServer WMS remains a separate service; importing rasters into PostGIS does not publish or start WMS.
