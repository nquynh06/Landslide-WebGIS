# API Specification — Landslide-WebGIS

## 1. Purpose

This document defines the REST API contract for the Landslide-WebGIS application.

The backend is responsible for:
- Providing study area information.
- Providing four-province GeoJSON boundaries from PostGIS.
- Providing GIS layer metadata.
- Reading PostGIS Raster inputs and extracting the 47-feature fixed-5-km vector.
- Keeping model scoring unavailable until a trained bundle and source-fingerprint validation adapter exist.
- Retaining catalog endpoints for historical landslide events and rainfall; these may return empty collections until verified data is loaded.
- Retaining alert APIs for future use; no operational warning engine is currently configured.
- Integrating with GeoServer for map layers.

The backend is developed using FastAPI and PostgreSQL/PostGIS.

> Rainfall, event, and alert examples below describe API shapes only; they are not claims that operational data or warning rules are configured. These resources do not affect model predictions.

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

This catalogue is not the fixed-5-km model endpoint. A map metadata row does not imply that a final raster or legend exists.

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

The response is standard GeoJSON at the top level, rather than the API's usual `{"data": ...}` envelope.

### 3.10 Static Model Assessment

**GET `/api/v1/predictions/status`**

Purpose: Report PostGIS raster readiness and model/runtime readiness. The current backend does not read local GeoTIFF files. A ready raster store does not mean model scoring is available.

**POST `/api/v1/predictions/features`**

Purpose: Verify that the backend can read the model-input rasters from PostGIS and return the feature vector without running a model.

Request:

```json
{
  "longitude": 103.5,
  "latitude": 21.5
}
```

Coordinates are WGS84. The backend clips the 12 aligned raster tables in `raster_data` to the 5 km region and AOI, then applies one common valid-cell mask. A feature vector is returned only when at least 90% of AOI cells have valid values across all required rasters.

Response shape for a supported location:

```json
{
  "longitude": 103.5,
  "latitude": 21.5,
  "analysis_radius_m": 5000,
  "prediction_status": "ok",
  "aoi_cell_count": 1259,
  "valid_cell_count": 1259,
  "gis_coverage": 1.0,
  "features": {
    "elevation_mean": 1105.35,
    "elevation_p90": 1280.0,
    "slope_mean": 0.0
  },
  "message": "Features were extracted from PostGIS rasters."
}
```

The example is illustrative and shows only part of `features`; a successful response contains all 47 values. `prediction_status` can be `outside_aoi` or `insufficient_coverage`; in those cases `features` is null. The API returns `503 RASTER_DATA_UNAVAILABLE` if required PostGIS Raster tables are missing or incompatible.

**POST `/api/v1/predictions`**

Status: Currently returns `503 MODEL_UNAVAILABLE`. A trained model and a PostGIS source-fingerprint-aware inference adapter are not yet available. Do not treat feature extraction as a prediction score.

Request:

```json
{
  "longitude": 103.5,
  "latitude": 21.5,
  "prediction_date": "2026-12-02",
  "province": "Sơn La"
}
```

The date and province are request/display context only. If scoring is enabled in the future, the coordinate will define a fixed 5,000 m region and the API will supply the 47 GIS features extracted from PostGIS.

Future successful response shape, after model training and provenance validation:

```json
{
  "prediction_date": "2026-12-02",
  "province": "Sơn La",
  "longitude": 103.5,
  "latitude": 21.5,
  "analysis_radius_m": 5000,
  "prediction_status": "ok",
  "score": 0.63,
  "predicted_label": 1,
  "gis_coverage": 0.97,
  "prediction_scope": "static_susceptibility_without_rainfall",
  "message": "The selected date is recorded for display only. Rainfall and historical events are not model inputs."
}
```

If scoring is enabled in the future, `score` will be a relative model score, not a calibrated probability of a landslide. The date will remain display context only. The endpoint does not persist predictions or create alerts.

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

The current contract includes 15 GET endpoints and two POST endpoints under `/api/v1` (`/predictions/features` and `/predictions`). The map display endpoint `/susceptibility-maps/{map_id}/map-info` is not implemented; CesiumJS uses the configured GeoServer WMS URL for published map layers.

- Resource responses use `{"data": ...}` except standard GeoJSON and prediction responses. All seven catalog lists support `page` (1–2147483647, default 1) and `page_size` (1–100, default 20). A page past the last item returns an empty array.
- Study areas, layers and maps sort by ascending ID. Events, rainfall and alerts sort by descending event date, valid time and issue time respectively, then ascending ID. Undated events sort last.
- Time filters accept ISO 8601 timestamps with an explicit offset, including Z. The start is inclusive, the end exclusive. If both are present, start must precede end. Event dates are interpreted at midnight UTC. Undated events appear only in queries without a time bound. Rainfall filtering uses `observed_at`, which is the valid time for both observations and forecasts.
- Filter names are listed in section 3. The map's study area identifies its registered extent, which may be a multi-province region. Layers can be filtered by any linked study area.
- Unknown detail IDs return 404 with `detail.code=RESOURCE_NOT_FOUND`. Parameter validation returns the default FastAPI 422 response. Database unavailability returns 503 with `detail.code=DATABASE_UNAVAILABLE`.
- Study area detail returns metadata. The draft map detail includes a nullable legend. Alert detail adds `trigger_reason` and `rainfall_records`. Public schemas omit storage paths and geometries in M2.
- Development fixtures may use synthetic sample rows. Do not treat those rows as real events, rainfall observations, or warnings. The user's operational database can legitimately return empty rainfall/event/alert lists until verified data is loaded.
- Feature extraction reads raster pixels from PostGIS. Prediction scoring remains unavailable until a trained `fixed5km_v1` bundle can be matched against the PostGIS source fingerprint. Rainfall, event history, the selected date, and old rubric/weighted-overlay tables are not feature inputs.
