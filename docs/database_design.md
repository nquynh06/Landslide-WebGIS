# Database Design — Landslide-WebGIS

## 1. Overview

The project uses PostgreSQL as the primary relational database and PostGIS as its spatial extension.

The database has two distinct roles:

- **Current map and feature workflow:** administrative/AOI boundaries, GLiM polygons, and the 12 runtime analysis rasters.
- **Catalog and reserved APIs:** study-area and GIS-layer metadata, susceptibility-map metadata, historical events, rainfall, and alerts. Several of these tables have API routes but no operational data or model integration yet.

GeoTIFFs remain source/exchange files. The backend's model-input pixel values are stored in PostGIS Raster schema `raster_data`; the API does not depend on local GeoTIFF paths.

## 2. Database Technology

| Component | Technology | Purpose |
|---|---|---|
| DBMS | PostgreSQL | Relational data management |
| Spatial extensions | PostGIS and PostGIS Raster | Vector/spatial queries and raster storage/sampling |
| Raster source format | GeoTIFF | Source files imported into PostGIS Raster |
| Vector format | GeoPackage / GeoJSON | Store GIS data during processing and exchange |

## 3. Spatial Reference System

The main spatial analysis CRS is:

- CRS: EPSG:32648 — WGS 84 / UTM zone 48N.
- Raster resolution: 250 meters.
- Raster format: GeoTIFF.
- Raster NoData value: -9999.

Vector geometries used for spatial analysis should use EPSG:32648 where appropriate.

External API coordinates may initially be received in longitude and latitude (EPSG:4326). They should be stored with their original coordinate reference information or transformed appropriately before spatial analysis.

### 3.1 Runtime Raster Tables

The backend requires `postgis_raster` and these 12 single-band tables in schema `raster_data`:

`elevation`, `slope`, `distance_roads`, `distance_rivers`, `clay`, `sand`, `silt`, `soc`, `bdod`, `cfvo`, `lithology`, `landcover`.

All tables must use EPSG:32648, 250 m pixels, the same aligned grid, and in-database raster bands (`out_db = false`). The AOI for feature extraction is `public.study_area_4_provinces`. These raster tables are imported data assets and are not created by the application's baseline `schema.sql` or Alembic migrations; see [database setup](../database/README.md).

## 3.2. System Workflow

The solid paths below are implemented. The scoring path is shown as unavailable; rainfall and event data are not runtime inputs.

```mermaid
flowchart LR
    QGIS["QGIS preprocessing<br/>aligned rasters + vector data"]
    IMPORT["Import / load data"]
    DB[("PostgreSQL + PostGIS<br/>public vector/catalog tables<br/>raster_data: 12 raster tables")]
    FE["React + CesiumJS"]
    API["FastAPI"]
    CLIENT["API client / manual test"]
    GIS["PostGIS feature extraction<br/>5 km region + AOI mask<br/>47 GIS features"]
    SCORE["POST /predictions<br/>503 MODEL_UNAVAILABLE"]
    GS["GeoServer WMS<br/>optional map overlays"]
    TERRAIN["Terrain / imagery services"]

    QGIS --> IMPORT --> DB
    FE -->|"API requests"| API
    API -->|"boundaries, GLiM, metadata"| DB
    CLIENT -->|"POST /predictions/features"| API
    API -->|"feature extraction endpoint"| GIS
    GIS -->|"read 12 rasters + AOI"| DB
    GIS -->|"feature vector + coverage"| API
    API -.->|"trained model + provenance validator missing"| SCORE
    API -->|"GeoJSON / status / prediction response"| FE
    API -->|"feature vector + coverage"| CLIENT
    FE -.->|"optional WMS"| GS
    FE -.-> TERRAIN
```

### Request flows

1. **Map:** CesiumJS requests province boundaries from FastAPI; the backend dissolves `districts_4_provinces` and returns GeoJSON. Optional WMS overlays are served by GeoServer. The browser does not connect to PostgreSQL.
2. **GIS features:** `POST /api/v1/predictions/features` is an implemented backend endpoint that can be called by an API client or manually for testing. It checks the 12 PostGIS Raster tables, then queries them with the AOI geometry in `study_area_4_provinces`. It returns the fixed-5-km 47-feature vector and coverage, but the current frontend does not call this endpoint.
3. **Prediction:** the frontend prediction request reaches `POST /api/v1/predictions`, which currently returns `503 MODEL_UNAVAILABLE`. A trained model and a PostGIS source-fingerprint validator are not implemented.
4. **Rainfall/events/alerts:** routes and schema exist, but these data are not operational model inputs and no warning engine is implemented.

## 3.3. Database Data Workflow

```mermaid
flowchart TD
    SRC["Source GeoTIFFs / vectors"]
    PREP["QGIS: prepare, align, validate"]
    RAS["raster2pgsql"]
    VEC["QGIS / ogr2ogr import"]
    RDB[("raster_data schema<br/>12 required raster tables")]
    PDB[("public schema<br/>boundaries, GLiM, catalogs")]
    READY["Backend readiness check"]
    QUERY["PostGIS SQL: AOI + 5 km clip<br/>common valid-cell mask"]
    OUT["47 features + coverage"]

    SRC --> PREP
    PREP --> RAS --> RDB
    PREP --> VEC --> PDB
    RDB --> READY
    PDB --> READY
    READY --> QUERY
    QUERY --> RDB
    QUERY --> PDB
    QUERY --> OUT
```

The 12 raster tables are `raster_data.elevation`, `slope`, `distance_roads`, `distance_rivers`, `clay`, `sand`, `silt`, `soc`, `bdod`, `cfvo`, `lithology`, and `landcover`. They are imported data assets, not relations in the application's foreign-key ERD.

## 4. Database Tables

### 4.1 study_areas

Stores the geographical boundaries of the study area.

| Column | Data type | Description |
|---|---|---|
| id | BIGSERIAL | Primary key |
| name | VARCHAR(150) | Area name |
| area_type | VARCHAR(30) | Province or other administrative area |
| province_code | VARCHAR(30) | Administrative code, if available |
| geom | geometry(MultiPolygon, 32648) | Geographic boundary |
| created_at | TIMESTAMPTZ | Creation timestamp |

The initial study area contains four provinces: Lai Chau, Dien Bien, Son La and Yen Bai.

### 4.2 data_sources

Stores information about external data providers.

| Column | Data type | Description |
|---|---|---|
| id | BIGSERIAL | Primary key |
| name | VARCHAR(200) | Source name |
| provider | VARCHAR(200) | Organization or provider |
| source_url | TEXT | Original data URL |
| license | VARCHAR(100) | Data license |
| attribution | TEXT | Required attribution |
| notes | TEXT | Additional information |
| created_at | TIMESTAMPTZ | Creation timestamp |

### 4.3 gis_layers

Stores metadata about GIS datasets used by the system.

| Column | Data type | Description |
|---|---|---|
| id | BIGSERIAL | Primary key |
| source_id | BIGINT | References data_sources |
| layer_name | VARCHAR(150) | Layer name |
| layer_type | VARCHAR(30) | Raster or vector |
| file_format | VARCHAR(30) | GeoTIFF, GeoPackage, GeoJSON |
| file_path | TEXT | Relative or configured storage path |
| crs | VARCHAR(30) | Coordinate reference system |
| resolution_m | NUMERIC(10,2) | Raster resolution, if applicable |
| processing_status | VARCHAR(30) | Processing status |
| description | TEXT | Layer description |
| created_at | TIMESTAMPTZ | Creation timestamp |

Source files may remain outside the database. This table records dataset metadata; runtime raster pixel reads use the `raster_data` tables rather than a path stored in `file_path`. Selected vector geometries used for spatial queries or map publishing are stored in PostGIS.

### 4.4 susceptibility_maps

Stores metadata and version information for generated susceptibility maps.

| Column | Data type | Description |
|---|---|---|
| id | BIGSERIAL | Primary key |
| study_area_id | BIGINT | References study_areas |
| map_name | VARCHAR(150) | Map name |
| version | VARCHAR(30) | Map version |
| method | VARCHAR(100) | Assessment method |
| raster_path | TEXT | GeoTIFF file path |
| crs | VARCHAR(30) | Raster CRS |
| resolution_m | NUMERIC(10,2) | Raster resolution |
| score_description | TEXT | Score interpretation |
| status | VARCHAR(30) | Draft, published or archived |
| generated_at | TIMESTAMPTZ | Generation timestamp |
| notes | TEXT | Additional information |

This catalogue can refer to published susceptibility-map files. It is separate from the PostGIS Raster inputs used for feature extraction and does not imply that model scores or a final susceptibility raster are currently available.

### 4.5 landslide_events

Stores historical landslide event information.

| Column | Data type | Description |
|---|---|---|
| id | BIGSERIAL | Primary key |
| study_area_id | BIGINT | References study_areas |
| event_date | DATE | Event date, if known |
| location_name | VARCHAR(200) | Reported location |
| event_type | VARCHAR(100) | Event classification |
| description | TEXT | Event description |
| source_id | BIGINT | References data_sources |
| geom | geometry(Geometry, 32648) | Event location or affected area |
| confidence | VARCHAR(30) | Data confidence |
| created_at | TIMESTAMPTZ | Creation timestamp |

Historical events can be represented as points or polygons, depending on the available source data.

### 4.6 rainfall_records

Stores rainfall observations or forecast data retrieved from an external provider.

| Column | Data type | Description |
|---|---|---|
| id | BIGSERIAL | Primary key |
| study_area_id | BIGINT | References study_areas, if area-level |
| source_id | BIGINT | References data_sources |
| location_name | VARCHAR(200) | Station or grid location |
| latitude | NUMERIC(10,7) | Latitude |
| longitude | NUMERIC(10,7) | Longitude |
| rainfall_mm | NUMERIC(10,2) | Rainfall amount |
| period_hours | INTEGER | Accumulation period |
| data_type | VARCHAR(20) | Observation or forecast |
| observed_at | TIMESTAMPTZ | Observation or forecast valid time |
| retrieved_at | TIMESTAMPTZ | Time retrieved from provider |
| created_at | TIMESTAMPTZ | Database insertion time |

The rainfall provider and its temporal and spatial resolution will be selected and documented separately.

### 4.7 alerts

Stores warning information generated by the backend.

| Column | Data type | Description |
|---|---|---|
| id | BIGSERIAL | Primary key |
| study_area_id | BIGINT | References study_areas |
| susceptibility_map_id | BIGINT | References susceptibility_maps |
| alert_level | VARCHAR(30) | Warning level |
| title | VARCHAR(200) | Alert title |
| message | TEXT | Warning explanation |
| trigger_reason | TEXT | Conditions that triggered the warning |
| issued_at | TIMESTAMPTZ | Warning creation time |
| valid_until | TIMESTAMPTZ | Warning expiration time, if applicable |
| status | VARCHAR(30) | Active, expired or cancelled |

An alert can be associated with multiple rainfall records through the `alert_rainfall_records` junction table.

## 5. Current Database ERD

The ERD includes relations that support the implemented map/feature path or existing catalog API routes. Raster relations are listed separately in section 3.1 because they have no foreign-key relationships.

```mermaid
erDiagram
    DATA_SOURCES ||--o{ GIS_LAYERS : provides
    DATA_SOURCES ||--o{ LANDSLIDE_EVENTS : documents
    DATA_SOURCES ||--o{ RAINFALL_RECORDS : provides

    STUDY_AREAS ||--o{ GIS_LAYER_STUDY_AREAS : covers
    GIS_LAYERS ||--o{ GIS_LAYER_STUDY_AREAS : assigned_to
    STUDY_AREAS ||--o{ SUSCEPTIBILITY_MAPS : has_versions
    STUDY_AREAS ||--o{ LANDSLIDE_EVENTS : contains
    STUDY_AREAS ||--o{ RAINFALL_RECORDS : receives
    STUDY_AREAS ||--o{ ALERTS : has
    SUSCEPTIBILITY_MAPS o|--o{ ALERTS : references

    ALERTS ||--o{ ALERT_RAINFALL_RECORDS : cites
    RAINFALL_RECORDS ||--o{ ALERT_RAINFALL_RECORDS : linked_to

    DATA_SOURCES {
        bigint id PK
        string name
        string provider
    }
    GIS_LAYERS {
        bigint id PK
        bigint source_id FK
        string layer_name
    }
    STUDY_AREAS {
        bigint id PK
        string name
        string area_type
        geometry geom
    }
    GIS_LAYER_STUDY_AREAS {
        bigint layer_id PK, FK
        bigint study_area_id PK, FK
    }
    SUSCEPTIBILITY_MAPS {
        bigint id PK
        bigint study_area_id FK
        string version
        string status
    }
    LANDSLIDE_EVENTS {
        bigint id PK
        bigint study_area_id FK
        bigint source_id FK
        geometry geom
    }
    RAINFALL_RECORDS {
        bigint id PK
        bigint study_area_id FK
        bigint source_id FK
        datetime observed_at
    }
    ALERTS {
        bigint id PK
        bigint study_area_id FK
        bigint susceptibility_map_id FK
        string status
    }
    ALERT_RAINFALL_RECORDS {
        bigint alert_id PK, FK
        bigint rainfall_record_id PK, FK
    }
```

The spatial data assets used directly by the current application sit beside this relational ERD:

| Relation | Current role | Status |
|---|---|---|
| `districts_4_provinces` | Source for dissolved province GeoJSON returned to CesiumJS | Required by boundary API |
| `study_area_4_provinces` | AOI geometry used to clip raster feature extraction | Required by feature API |
| `lithology_4provinces` | GLiM attributes returned by the lithology API | Required by lithology API |
| `raster_data.*` (12 tables) | Raster inputs for feature extraction | Required by feature API |
| `country` | General country boundary; no current endpoint/query uses it | Excluded from current ERD; cleanup candidate |

`study_areas` is an application catalog relation; it is not the AOI geometry table queried by raster extraction. Those are separate tables with separate roles.

## 6. Relationships

- One data source can provide multiple GIS layers.
- One data source can document multiple historical landslide events.
- One data source can provide multiple rainfall records.
- One study area can contain multiple historical landslide events.
- One study area can have multiple susceptibility map versions.
- One study area can receive multiple rainfall records.
- One study area can have multiple alerts.
- One susceptibility map can support multiple alerts.
- One alert can be associated with multiple rainfall records.

## 7. Indexing Strategy

Recommended indexes:

- B-tree indexes on foreign keys.
- B-tree index on rainfall_records.observed_at.
- B-tree index on alerts.issued_at and alerts.status.
- GiST spatial indexes on active geometry columns such as `districts_4_provinces.geom`, `study_area_4_provinces.geom`, `lithology_4provinces.geom`, `study_areas.geom` and `landslide_events.geom`; retain `country.geom`'s index only if that table is kept.

Spatial indexes support efficient spatial queries such as finding landslide events within a province or identifying which study area contains a rainfall location.

## 8. Data Storage Principles

1. Retain source GeoTIFFs and their provenance outside the database as needed.
2. Store the 12 runtime analysis rasters in PostGIS Raster schema `raster_data`.
3. Store GIS metadata in `gis_layers` and map catalogue metadata in `susceptibility_maps`; do not use file paths for backend feature extraction.
4. Store selected vector geometries in PostGIS when spatial queries or database-backed map publishing are required; retain source files for provenance.
5. Keep rainfall observations and forecasts distinguishable.
6. Preserve source information and data retrieval timestamps.
7. Maintain susceptibility map versions for reproducibility.
8. Store API credentials in environment variables, not in database records or source code.

## 9. Design Limitations and Cleanup Candidates

- Rainfall data provider and data resolution are not finalized.
- Rainfall warning thresholds require scientific references or validated local criteria.
- User accounts and role-based access control may be added if the application requires user management.
- Automated GIS processing history may be added in a future version.

### Tables not needed by the current feature/map runtime

| Table | Recommendation | Why / caution |
|---|---|---|
| `rubric_criteria` | **Excluded from the current schema and workflow.** | The weighted-overlay rubric is retired. The current ORM and `database/schema.sql` no longer define it. Existing databases created before that cleanup may still contain it; removing it there requires an explicit migration. The baseline Alembic snapshot must stay consistent with this schema change. |
| `country` | **Optional cleanup candidate.** | No current endpoint or repository query reads it; province map boundaries come from `districts_4_provinces`. Keep it only if a country-level boundary view is planned. It is currently created/validated by migration `0002` and included in database tests, so removal must update migrations/tests as well as schema and grants. |

The tables below are not inputs to current feature extraction but are **not classified as unused**: the API currently exposes catalog routes for them, or they are referenced by foreign keys. Rainfall, event, and alert data are not populated for operational use, but removing those tables would require removing or changing their routes and dependencies too.

- `study_areas`, `data_sources`, `gis_layers`, `gis_layer_study_areas`
- `susceptibility_maps`
- `landslide_events`, `rainfall_records`, `alerts`, `alert_rainfall_records`

No table has been dropped from the database by this documentation change. Do not run `DROP TABLE` against an existing database solely based on the cleanup candidates above.

## 10. Implemented M1 baseline (revision 0001)

| Relation | Columns and constraints | Purpose |
|---|---|---|
| `gis_layer_study_areas` | PK `(layer_id, study_area_id)`, both columns foreign keys | A single GIS layer covers several provinces. The layers API filters using this association. |
| `alert_rainfall_records` | PK `(alert_id, rainfall_record_id)`, both columns foreign keys | One alert can cite several rainfall records. Its detail endpoint returns each linked record. |

The second column of each association has a reverse lookup index. Baseline geometry columns have GiST indexes. The development seed creates four province rows and one `study_region` for the sample map covering all four provinces. Area type and name identify a study area. Within one study area, map name and version identify a map release. Boundaries and event dates may be null until verified. Development fixtures reserve negative IDs and belong only in development or test databases.

The M2 application role has SELECT on the nine baseline application tables after removing `rubric_criteria`. Revisions `0002` and `0003` register the imported boundary tables, and revision `0004` registers the GLiM lithology polygons, bringing the public read-only catalog to thirteen tables. The 12 runtime raster tables are separate imported assets in `raster_data`. The migration role owns the schema objects. The baseline and subsequent revisions live under `backend/migrations/`. [Setup and verification](../database/README.md)
