# Province Prediction Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement task-by-task.

**Goal:** Quét vùng theo ngày/tỉnh, xếp hạng tối đa 20 vùng và bổ sung popup, pin, bán kính cho bản đồ.

**Architecture:** FastAPI sinh lưới trong PostGIS, trích GIS theo contract hiện có, gom mưa và inference, lọc khoảng cách. React có form quét riêng và danh sách kết quả; Cesium nhận các điểm và vị trí focus, popup DOM neo theo tọa độ bản đồ.

**Tech Stack:** Python/FastAPI/SQLAlchemy/PostGIS, React/TypeScript/Cesium.

**Spec:** docs/superpowers/specs/2026-12-04-province-prediction-design.md

## Global Constraints

- Radius 3500 m; grid and minimum separation 7000 m; maximum 20 results across selected scope.
- No synthetic rainfall, fabricated scores, new dependencies or DB migration.
- Preserve unrelated user edits. Work in current authorized workspace; no commit/push required.

## Review Focus

- Date/province/limit validation happens before expensive inference.
- No model call on invalid coverage; missing rainfall fails visibly.
- Descending scores and geodesic separation apply across provinces.
- Rapid filter/location changes cannot restore stale results or wrong province.
- Clicking an existing pin does not turn it into a new manual point; popup follows camera and cleans listeners.

### Task 1: API scanning and location

**Files:** backend/app/services/province_prediction.py, rainfall_forecast.py, postgis_raster_features.py; schemas/predictions.py; api/v1/endpoints/{predictions,boundaries}.py; repositories/boundaries.py; tests/test_province_prediction.py, test_rainfall_forecast.py.

**Interfaces:** POST /predictions/regions {prediction_date, province: string|null, limit:1..20} returns {points: PredictionRegion[], candidate_count, evaluated_count, skipped_count, grid_spacing_m, min_separation_m, ...}. GET /boundaries/location?longitude&latitude returns {province,district,longitude,latitude}. Region includes features, forecast provenance, score and rank.

- [x] Write and run failing tests for route, validation, ranking, distance, coverage, batch rain and missing data.
- [x] Implement candidate grid, batched projection/rain/model, response contracts, location lookup.
- [x] Run backend tests with backend/.venv/Scripts/python.exe -m pytest. See report for unavailable test DB.

### Task 2: Map pins, focus and popup

**Files:** frontend/src/{map-services.ts,Map3D.tsx,MapPointPopup.tsx,types.ts,api.ts,styles.css}; frontend/tests/{map-services,api}.test.mjs.

**Interfaces:** Map3D receives regionPoints, focusedRegion, selectedAddress, prediction and onRegionPick. Selection shows billboard pin and 3500 m ellipse; region pin picking resolves entity ID. Popup renders supplied feature vector without interpreting it as point measurements.

- [x] Add and run failing tests for pin/radius, request payload and location query; review listener cleanup.
- [x] Implement map layers, popup anchor via scene preRender, click picking and API types.
- [x] Run npm test and npm run build from frontend.

### Task 3: Controls and integration

**Files:** frontend/src/{ProvincePredictionPanel.tsx,App.tsx,styles.css}; docs/reports/2026-12-04-province-prediction.md.

**Interfaces:** Panel receives provinces and readiness, notifies onResult/onFocus/onClear; owns filters, abort and request version. App resolves actual manual-point province and passes popup data to Map3D.

- [x] Implement date/province/limit controls, result list, loading/empty/error states; clear stale region results when filters change.
- [x] Integrate manual address lookup and preserve current assessment flow.
- [x] Run suites and build, verify real database scan and browser. Record evidence and limitations; independent read-only review and fixes completed.
