# Database Design — Landslide-WebGIS

## 1. Overview

The project uses PostgreSQL as the primary relational database and PostGIS as its spatial extension.

The database stores:
- Study area information.
- GIS data source and layer metadata.
- The 12 runtime analysis rasters as PostGIS Raster tiles.
- Legacy rubric criteria (retained for schema compatibility; unused by the current model).
- Susceptibility map versions.
- Historical landslide events.
- Rainfall observations and forecasts.
- Rainfall-based warning records.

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

### 4.4 rubric_criteria (legacy / unused)

Legacy table retained for compatibility with the original database baseline. The current model does not read or write this table; no rubric scoring or weighted overlay is used.

| Column | Data type | Description |
|---|---|---|
| id | BIGSERIAL | Primary key |
| factor_name | VARCHAR(100) | Factor name |
| class_name | VARCHAR(150) | Classification name |
| min_value | NUMERIC | Lower class boundary, if applicable |
| max_value | NUMERIC | Upper class boundary, if applicable |
| score | NUMERIC(8,3) | Assigned susceptibility score |
| weight | NUMERIC(8,5) | Factor weight |
| rationale | TEXT | Explanation of the scoring rule |
| reference | TEXT | Scientific or expert reference |
| version | VARCHAR(30) | Rubric version |
| created_at | TIMESTAMPTZ | Creation timestamp |

Do not treat these rows or columns as active model inputs. Do not add rubric weights for the current model.

### 4.5 susceptibility_maps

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

### 4.6 landslide_events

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

### 4.7 rainfall_records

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

### 4.8 alerts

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

An alert may be associated with multiple rainfall records. A separate junction table can be used to record those relationships.

## 5. Relationships

- One data source can provide multiple GIS layers.
- One data source can provide multiple rainfall records.
- One study area can contain multiple historical landslide events.
- One study area can have multiple susceptibility map versions.
- One study area can receive multiple rainfall records.
- One study area can have multiple alerts.
- One susceptibility map can support multiple alerts.
- One alert can be associated with multiple rainfall records.

## 6. Indexing Strategy

Recommended indexes:

- B-tree indexes on foreign keys.
- B-tree index on rainfall_records.observed_at.
- B-tree index on alerts.issued_at and alerts.status.
- GiST spatial indexes on geometry columns such as country.geom, districts_4_provinces.geom, study_area_4_provinces.geom, lithology_4provinces.geom, study_areas.geom and landslide_events.geom.

Spatial indexes support efficient spatial queries such as finding landslide events within a province or identifying which study area contains a rainfall location.

## 7. Data Storage Principles

1. Retain source GeoTIFFs and their provenance outside the database as needed.
2. Store the 12 runtime analysis rasters in PostGIS Raster schema `raster_data`.
3. Store GIS metadata in `gis_layers` and map catalogue metadata in `susceptibility_maps`; do not use file paths for backend feature extraction.
4. Store selected vector geometries in PostGIS when spatial queries or database-backed map publishing are required; retain source files for provenance.
5. Keep rainfall observations and forecasts distinguishable.
6. Preserve source information and data retrieval timestamps.
7. Maintain susceptibility map versions for reproducibility.
8. Store API credentials in environment variables, not in database records or source code.

## 8. Design Limitations and Future Improvements

- Rainfall data provider and data resolution are not finalized.
- Rainfall warning thresholds require scientific references or validated local criteria.
- The alert-to-rainfall relationship may require a junction table.
- User accounts and role-based access control may be added if the application requires user management.
- Automated GIS processing history may be added in a future version.

## 9. Implemented M1 baseline (revision 0001)

| Relation | Columns and constraints | Purpose |
|---|---|---|
| `gis_layer_study_areas` | PK `(layer_id, study_area_id)`, both columns foreign keys | A single GIS layer covers several provinces. The layers API filters using this association. |
| `alert_rainfall_records` | PK `(alert_id, rainfall_record_id)`, both columns foreign keys | One alert can cite several rainfall records. Its detail endpoint returns each linked record. |

The second column of each association has a reverse lookup index. Baseline geometry columns have GiST indexes. The development seed creates four province rows and one `study_region` for the sample map covering all four provinces. Area type and name identify a study area. Within one study area, map name and version identify a map release. Boundaries and event dates may be null until verified. Development fixtures reserve negative IDs and belong only in development or test databases.

The M2 application role has SELECT on the ten baseline application tables. Revisions `0002` and `0003` register the imported boundary tables, and revision `0004` registers the GLiM lithology polygons, bringing the read-only application catalog to fourteen tables. The migration role owns the schema objects. The baseline and subsequent revisions live under `backend/migrations/`. [Setup and verification](../database/README.md)
