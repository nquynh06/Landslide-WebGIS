# FE regression verification

## Reproduced WebGL failure

The original Map3D was tested in the chat browser using the real Cesium component in `frontend/tests/map-lifecycle.html`. Deliberate `WEBGL_lose_context` reproduced the user's exact `Expected width to be greater than 0, actual value was 0` stack through Texture → FramebufferManager → GlobeDepth. CSS canvas size stayed 640×480 while the GPU drawing buffer became 0×0. Simple layout collapse/expand did not reproduce that fatal error.

The fix uses an explicit render loop that checks page visibility, canvas dimensions, context loss and the actual drawing buffer before rendering. The loss handler permits browser context restoration and pauses rendering. Four loss/restore cycles plus collapse/expand and unmount/remount passed with the earlier recovery implementation in the chat browser before browser access became unavailable. The later bounded light-mode recovery described below has automated coverage but has not received a browser replay.

## Additional corrected paths

- Failed local terrain and metadata 404 fall back to Esri, then explicit ellipsoid fallback. Attribution identifies the actual source.
- Map clicks use the rendered globe/terrain ray intersection and retain full coordinate precision instead of rounding before inference.
- Removing the selected point requests a frame even when the scene is idle.
- WMS listeners are removed on layer switch; cleared or recovered sources do not leave stale alerts from the previous layer.
- FastAPI validation errors show the field/message; non-JSON responses and network errors produce readable backend errors.

## Latest checks

- `npm test`: 19 passed.
- Backend test suite: 61 passed, including display simplification with unchanged stored geometry.
- `npm run build`: TypeScript and Vite production build passed.
- `node tests/live-api.mjs`: FE API module called running BE successfully; model ready, four provinces, prediction score 0.025679673431549907 matching the reference, invalid rainfall correctly rejected.
- `git diff --check`: passed.
- Live service checks: BE 8000 and FE 5173 running. Local terrain 8001 and GeoServer 8080 unavailable; Esri metadata endpoint responded HTTP 200.

The live API check preceded the final graphics-budget and boundary-display changes. The final changes were checked through automated tests and a production build, not a final browser replay: chat browser access returned `Local browser access is unavailable for this chat`. The user requested using only the chat browser; no further Chrome/native UI testing was performed after that preference.

## Map load and recovery follow-up

The province display response contained 8,664 vertices and approximately 250 KB. Applying a 100 m topology-preserving simplification after dissolving districts reduced it to 2,707 vertices and 78,389 bytes (68.8% fewer vertices). A local TestClient request completed in 0.312 s. Source geometry and prediction inputs remain unchanged. These are response measurements, not a GPU frame-rate benchmark.

The frontend now caps rendering at 30 FPS and the drawing buffer at 1280×800, including the initial Cesium allocation; disables antialiasing, HDR and order-independent translucency; and lowers terrain tile detail/cache pressure. Province selection changes the camera without reloading the GeoJSON. A failed constructor clears partially created canvas DOM.

The first WebGL loss triggers one reconstruction in light mode, on context restoration or after two seconds. Both triggers share a single retry budget. Light mode disables elevation and clipping, retains boundaries and prediction selection, and offers a manual reload button. Further context losses require that button rather than an automatic rebuild loop. Automated tests cover the drawing-buffer guards, initial allocation cap, failed construction cleanup and shared retry budget. The final recovery behavior and perceived smoothness still need a real browser/GPU check.

The running backend was started without reload, so it must be restarted to serve the simplified boundary response; then hard-refresh the frontend. Local terrain and GeoServer also need their own services/data to provide those layers.
