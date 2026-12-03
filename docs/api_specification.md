# API Specification — Landslide-WebGIS

## 1. Purpose

This document defines the REST API contract for the Landslide-WebGIS application.

The backend is responsible for:
- Providing study area information.
- Providing four-province GeoJSON boundaries from PostGIS.
- Providing GIS layer metadata.
- Reading PostGIS Raster inputs and extracting the 47-feature fixed-3.5-km vector.
- Running the frozen final LR with 47 GIS features plus manual rainfall or BE-fetched Open-Meteo forecast rainfall after source verification.
- Retaining catalog endpoints for historical landslide events and rainfall; these may return empty collections until verified data is loaded.
- Retaining alert APIs for future use; no operational warning engine is currently configured.
- Integrating with GeoServer for map layers.

The backend is developed using FastAPI and PostgreSQL/PostGIS.

### Display geometry endpoints

These read-only endpoints return GeoJSON `FeatureCollection` directly (no `data` envelope), in EPSG:4326. They simplify display geometry at 100 m in EPSG:32648 without changing stored GIS/model sources.

| GET endpoint | Content |
|---|---|
| `/api/v1/boundaries/provinces` | One dissolved feature per province; `properties.province` |
| `/api/v1/boundaries/study-area` | Dissolved study-area outline, retaining holes and removing internal province borders; used for clipping and the display plinth |
| `/api/v1/boundaries/lithology` | GLiM polygons grouped by `litho_id`, `litho`, and `xx`; used for surface geology colors |

Empty sources return an empty feature list. These endpoints do not require GeoServer. GLiM geometry provides surface lithology, not subsurface strata or geological depth.

> Rainfall, event, and alert catalog examples below describe API shapes only; they are not claims that operational records or warning rules are configured. Prediction rainfall comes from manual input or the separate Open-Meteo forecast service, not automatically from catalog rows.

## 2. General API Convention

### 2.1 Base URL

Development:

`http://localhost:8000`

API prefix:

`/api/v1`

Example:

`http://localhost:8000/api/v1/study-areas`

### 2.2 HTTP Methods

| Method | Purpose |
|---|---|
| GET | Retrieve data |
| POST | Create or submit data |
| PUT | Replace a resource |
| PATCH | Partially update a resource |
| DELETE | Delete a resource |

The initial implementation primarily uses GET endpoints. Administrative write operations can be added when authentication and authorization requirements are defined.

### 2.3 Response Format

Successful responses should return JSON.

Example:

```json
{
  "data": [],
  "message": "Request successful"
}
```

For a single resource:

```json
{
  "data": {
    "id": 1,
    "name": "Lai Chau"
  },
  "message": "Request successful"
}
```

For errors:

```json
{
  "detail": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "The requested resource was not found."
  }
}
```

FastAPI's default validation error format may be retained initially, provided it is documented and used consistently.

### 2.4 Common Query Parameters

Where relevant, endpoints may support:

| Parameter | Type | Description |
|---|---|---|
| page | integer | Page number |
| page_size | integer | Number of records per page |
| study_area_id | integer | Filter by study area |
| start_date | datetime | Start of time range |
| end_date | datetime | End of time range |
| status | string | Filter by status |

Pagination defaults and maximum values should be configured centrally.

## 3. API Endpoints

### 3.1 Health Check

**GET `/api/v1/health`**

Purpose: Check whether the backend is running and whether the database connection is available.

Example response:

```json
{
  "status": "ok",
  "database": "connected"
}
```

The endpoint should return an appropriate HTTP error if a required dependency is unavailable. Do not expose credentials or internal connection strings.

### 3.2 Study Areas

**GET `/api/v1/study-areas`**

Purpose: Retrieve all study areas.

Optional query parameters:
- `area_type`
- `page`
- `page_size`

Example response:

```json
{
  "data": [
    {
      "id": 1,
      "name": "Lai Chau",
      "area_type": "province",
      "province_code": null
    },
    {
      "id": 2,
      "name": "Dien Bien",
      "area_type": "province",
      "province_code": null
    }
  ]
}
```

The initial study area consists of Lai Chau, Dien Bien, Son La and Yen Bai.

**GET `/api/v1/study-areas/{study_area_id}`**

Purpose: Retrieve one study area's details.

This endpoint returns study-area metadata. The map uses the dedicated GeoJSON endpoint `/api/v1/boundaries/provinces`.

### 3.3 GIS Layers

**GET `/api/v1/layers`**

Purpose: Retrieve metadata about available GIS layers.

Optional query parameters:
- `study_area_id`
- `layer_type`
- `processing_status`

Example response:

```json
{
  "data": [
    {
      "id": 1,
      "layer_name": "DEM",
      "layer_type": "raster",
      "file_format": "GeoTIFF",
      "crs": "EPSG:32648",
      "resolution_m": 250,
      "processing_status": "processed"
    }
  ]
}
```

The API returns metadata, not the complete raster file.

**GET `/api/v1/layers/{layer_id}`**

Purpose: Retrieve details of one GIS layer.

The API must not expose arbitrary server filesystem paths to public clients. If a layer needs to be displayed, the backend should provide a configured map-service URL or a controlled resource endpoint.

### 3.4 Lithology

**GET `/api/v1/lithology`**

Purpose: Retrieve GLiM lithology attributes stored in PostGIS. Geometry is served by the configured map service rather than duplicated in this JSON response.

Optional query parameters:
- `litho_id`
- `page`
- `page_size`

**GET `/api/v1/lithology/{feature_id}`**

Purpose: Retrieve the attributes for one lithology polygon.

### 3.5 Susceptibility Maps

**GET `/api/v1/susceptibility-maps`**

Purpose: Retrieve registered map metadata. This catalogue is distinct from live point inference and may contain draft/legacy records.

Optional query parameters:
- `study_area_id`
- `status`

Example response:

```json
{
  "data": [
    {
      "id": 1,
      "study_area_id": 1,
      "map_name": "Landslide Susceptibility Map",
      "version": "v1",
      "method": "Legacy/draft metadata",
      "crs": "EPSG:32648",
      "resolution_m": 250,
      "status": "draft",
      "generated_at": null
    }
  ]
}
```

**GET `/api/v1/susceptibility-maps/{map_id}`**

Purpose: Retrieve one map's metadata, legend and publication information.

This catalogue is separate from the final LR point endpoint. A map metadata row does not imply that a final raster or legend exists.

**GET `/api/v1/susceptibility-maps/{map_id}/map-info`**

Purpose: Retrieve the configured map display information.

The response may contain:
- Map service type.
- Layer identifier.
- Configured service URL.
- Display bounds.
- CRS.
- Legend information.

This endpoint should only return a URL that has been configured and made accessible by the deployment environment.

### 3.6 Landslide Events

**GET `/api/v1/landslide-events`**

Purpose: Retrieve historical landslide events.

Optional query parameters:
- `study_area_id`
- `start_date`
- `end_date`
- `event_type`
- `page`
- `page_size`

Example response:

```json
{
  "data": [
    {
      "id": 1,
      "study_area_id": 1,
      "event_date": null,
      "location_name": "Sample location",
      "event_type": "landslide",
      "description": "Sample record for development",
      "confidence": "unverified"
    }
  ]
}
```

A sample record must be clearly identified as test data. It must not be presented as a real historical landslide event.

Where spatial display is needed, the endpoint may support GeoJSON output or a separate GeoJSON endpoint.

### 3.7 Rainfall

**GET `/api/v1/rainfall`**

Purpose: Retrieve rainfall observations or forecast records.

Optional query parameters:
- `study_area_id`
- `data_type`
- `start_date`
- `end_date`
- `page`
- `page_size`

Example response:

```json
{
  "data": [
    {
      "id": 1,
      "study_area_id": 1,
      "location_name": "Sample location",
      "rainfall_mm": 25.5,
      "period_hours": 24,
      "data_type": "observation",
      "observed_at": "2026-01-01T00:00:00Z",
      "retrieved_at": "2026-01-01T00:15:00Z"
    }
  ]
}
```

The example is illustrative only.

The implementation must distinguish:
- Observation data.
- Forecast data.
- Rainfall accumulation period.
- Time when the data is valid.
- Time when the system retrieved the data.

The actual rainfall provider, temporal resolution, spatial coverage and units must be verified before production integration.

### 3.8 Alerts

**GET `/api/v1/alerts`**

Purpose: Retrieve warning records.

Optional query parameters:
- `study_area_id`
- `alert_level`
- `status`
- `start_date`
- `end_date`
- `page`
- `page_size`

Example response:

```json
{
  "data": [
    {
      "id": 1,
      "study_area_id": 1,
      "susceptibility_map_id": 1,
      "alert_level": "sample",
      "title": "Sample warning",
      "message": "This is development test data.",
      "issued_at": "2026-01-01T00:00:00Z",
      "valid_until": null,
      "status": "active"
    }
  ]
}
```

**GET `/api/v1/alerts/{alert_id}`**

Purpose: Retrieve detailed information about one alert, including its associated rainfall records and the conditions that triggered it.

Alert levels and trigger thresholds are TBD until the rainfall warning methodology is approved.

### 3.9 Province Boundaries

**GET `/api/v1/boundaries/provinces`**

Purpose: Return a GeoJSON `FeatureCollection` containing one dissolved feature per province, generated from `districts_4_provinces` in PostGIS. The frontend uses this endpoint to display and select the study-area provinces.

Display geometry is simplified with `ST_SimplifyPreserveTopology` at a 100 m tolerance in the source projected CRS before conversion to EPSG:4326. This does not update stored district geometry, the model AOI, or GIS feature extraction; use source geometry for exact spatial analysis.

The response is standard GeoJSON at the top level, rather than the API's usual `{"data": ...}` envelope.

### 3.10 Final LR assessment

**GET `/api/v1/predictions/status`** checks the trusted final model, compatible sklearn runtime, PostGIS raster readiness, full pixel/grid fingerprints, nonoverlapping tiles and exact AOI. Returns `status: ready|unavailable`, `model_configured`, `gis_configured`, `runtime_configured`, `analysis_radius_m: 3500`, `prediction_scope: susceptibility_with_input_rainfall`, and `message`. Missing imports keep scoring unavailable. No local GeoTIFF is read by the API.

**POST `/api/v1/predictions/features`** accepts WGS84 coordinates:

```json
{"longitude":103.5,"latitude":21.5}
```

Returns 47 GIS feature values in `features`, `analysis_radius_m: 3500`, `prediction_status`, `aoi_cell_count`, `valid_cell_count`, `gis_coverage`, coordinates and `message`. It runs no model and needs no rainfall. Region cells are grid centres within the circle and AOI; all required raster values must be valid on a common mask. Coverage must be at least 90%. Both the selected point and its containing grid cell must belong to the AOI.

`prediction_status` is `ok`, `outside_aoi` or `insufficient_coverage`. Unsupported regions have null features. Missing/incompatible raster storage returns `503 RASTER_DATA_UNAVAILABLE`.

**POST `/api/v1/predictions`** runs the frozen LR model:

```json
{
  "longitude":103.5,
  "latitude":21.5,
  "prediction_date":"2026-12-03",
  "province":"Son La",
  "rain_24h_mm":25.5
}
```

In manual mode (`rainfall_source: manual`, the default), `rain_24h_mm` is required, a finite JSON number >=0 (not a string or boolean). 0 is valid; missing/negative/nonfinite values return 422. It represents supplied daily rainfall in mm aligned with the training day convention UTC+7. Province is optional display context. Historical events and rainfall catalog rows are not fetched for inference.

In forecast mode, send `rainfall_source: open_meteo_forecast` and **omit** `rain_24h_mm`. BE obtains the selected day's forecast through the service below, uses that amount for inference and returns it with provenance. Supplying an amount in forecast mode returns 422. Response fields include `rainfall_source` and nullable `rainfall_forecast`; the latter has the same shape as the forecast endpoint. The UI labels today's forecast input explicitly rather than calling it observed rainfall.

Illustrative supported response (not a claim about the example location's actual score):

```json
{
  "longitude":103.5,
  "latitude":21.5,
  "prediction_date":"2026-12-03",
  "province":"Son La",
  "rain_24h_mm":25.5,
  "analysis_radius_m":3500,
  "prediction_status":"ok",
  "score":0.63,
  "predicted_label":1,
  "threshold":0.28839018936678334,
  "gis_coverage":0.97,
  "prediction_scope":"susceptibility_with_input_rainfall",
  "rainfall_source":"manual",
  "rainfall_forecast":null,
  "message":"Uses caller-supplied daily rainfall (mm)."
}
```

The 48 inputs are ordered as in `backend/models/feature_schema.json`. The full saved StandardScaler + LR pipeline and original threshold are used without refitting. `score >= threshold` gives label 1. Unsupported regions have null score/label/threshold. Missing or incompatible model/runtime/GIS returns `503 MODEL_UNAVAILABLE`. Backend checks and feature reads share one repeatable-read database snapshot. Responses are not persisted and do not create alerts. Scores are not calibrated real-world event probabilities.

The worker uses the same GDAL WGS84-to-UTM coordinate transform as training to preserve circle-edge cell membership. It needs osgeo/GDAL (provided by QGIS Python). Raster pixel values and GIS statistics remain database-based; no local GeoTIFF is read by the inference API.

Import instructions: [QGIS → PostGIS](qgis_postgis_setup.md). Source verification scans all 12 mosaics and can take time; do not bypass it by editing fingerprint files.

### 3.11 Forecast rainfall

**GET `/api/v1/rainfall/forecast`** accepts required `longitude` (-180..180), `latitude` (-90..90) and `prediction_date` (ISO date). It needs no database connection. Dates supported are today and the next two days in UTC+7; other dates return `422 FORECAST_DATE_UNSUPPORTED`.

The provider is Open-Meteo Forecast with fixed `models=ecmwf_ifs`, `daily=precipitation_sum`, units mm and `timezone=Asia/Ho_Chi_Minh`. The result contains input coordinates, date, `rain_24h_mm`, `source=open_meteo_forecast`, `provider=Open-Meteo`, `weather_model=ecmwf_ifs`, timezone, `window_start`, exclusive `window_end`, UTC `fetched_at`, actual forecast `grid_longitude`/`grid_latitude`, and `spatial_aggregation=forecast_grid_cell`.

The amount represents a full calendar day (00:00 to next midnight UTC+7), including future hours for today. It is not rainfall probability, a rolling last-24-hours amount, or an observed total so far. Forecast grid-cell precipitation is not the CMORPH area-weighted 3.5 km average used in training; forecast-input model performance is not validated. No forecast is persisted as an observed catalog record or used to create an alert.

Upstream timeout, HTTP errors, malformed response, wrong units/timezone, missing values and invalid precipitation return `503 RAINFALL_UNAVAILABLE`. Missing values never become 0. A bounded in-memory cache holds up to 128 point/day/time-bucket keys and refreshes in 30-minute buckets; errors are not cached. `fetched_at` indicates retrieval time, not a model run's issuance time. See [setup](rainfall_setup.md).

## 4. Future Administrative Endpoints

These endpoints are not required for the first backend milestone.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/rainfall/ingest` | Submit or import rainfall data |
| POST | `/api/v1/alerts/evaluate` | Evaluate warning conditions |
| POST | `/api/v1/alerts` | Create an alert |
| PATCH | `/api/v1/alerts/{id}` | Update alert status |
| POST | `/api/v1/susceptibility-maps` | Register a new map version |

These operations should be protected before being exposed beyond the development environment.

## 5. API Implementation Priorities

### Phase 1 — Backend Foundation

Implement:
1. `GET /api/v1/health`
2. `GET /api/v1/study-areas`
3. `GET /api/v1/layers`
4. `GET /api/v1/susceptibility-maps`
5. `GET /api/v1/landslide-events`
6. `GET /api/v1/rainfall`
7. `GET /api/v1/alerts`

Use seeded development data where real GIS data is not yet available.

### Phase 2 — GIS Integration

- Connect actual study area geometries.
- Register final GIS layers.
- Connect susceptibility map metadata.
- Configure the map service.
- Provide map display information to the frontend.
- Support spatial queries where required.

### Phase 3 — Rainfall and Warning

- Integrate the selected rainfall provider.
- Store normalized rainfall records.
- Implement documented warning rules.
- Create alert records.
- Test alert generation and expiration.

## 6. API Documentation and Testing

FastAPI should provide interactive API documentation through:
- `/docs`
- `/redoc`

Each endpoint should have:
- Clear description.
- Request and response schema.
- Query parameter validation.
- Appropriate HTTP status codes.
- Error handling.
- Automated tests.

## 7. Important Constraints

1. Do not invent rainfall values, warning thresholds or susceptibility class boundaries.
2. Do not expose private filesystem paths or API keys.
3. Do not return large raster files as JSON.
4. Do not treat sample records as real geographic observations.
5. Keep the API version prefix `/api/v1`.
6. Maintain consistent response schemas and datetime formats.
7. Document any changes to this API contract before frontend integration.

## 8. Implemented M2 contract

The current contract includes 16 GET endpoints and two POST endpoints under `/api/v1` (`/predictions/features` and `/predictions`). The map display endpoint `/susceptibility-maps/{map_id}/map-info` is not implemented; CesiumJS uses the configured GeoServer WMS URL for published map layers.

- Resource responses use `{"data": ...}` except standard GeoJSON, prediction and forecast-rainfall responses. All seven catalog lists support `page` (1–2147483647, default 1) and `page_size` (1–100, default 20). A page past the last item returns an empty array.
- Study areas, layers, lithology and maps sort by ascending ID. Events, rainfall and alerts sort by descending event date, valid time and issue time respectively, then ascending ID. Undated events sort last.
- Time filters accept ISO 8601 timestamps with an explicit offset, including Z. The start is inclusive, the end exclusive. If both are present, start must precede end. Event dates are interpreted at midnight UTC. Undated events appear only in queries without a time bound. Rainfall filtering uses `observed_at`, which is the valid time for both observations and forecasts.
- Filter names are listed in section 3. The map's study area identifies its registered extent, which may be a multi-province region. Layers can be filtered by any linked study area.
- Unknown detail IDs return 404 with `detail.code=RESOURCE_NOT_FOUND`. Parameter validation returns the default FastAPI 422 response. Database unavailability returns 503 with `detail.code=DATABASE_UNAVAILABLE`.
- Study area detail returns metadata. The draft map detail includes a nullable legend. Alert detail adds `trigger_reason` and `rainfall_records`. Public schemas omit storage paths and geometries in M2.
- Development fixtures may use synthetic sample rows. Do not treat those rows as real events, rainfall observations, or warnings. The user's operational database can legitimately return empty rainfall/event/alert lists until verified data is loaded.
- Feature extraction reads 47 GIS features from PostGIS at 3500 m; scoring appends explicit rain_24h_mm. The date itself, event history and legacy rubric tables are not model features.
