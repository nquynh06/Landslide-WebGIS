# GIS–Backend Integration Contract — Landslide-WebGIS

> Current integration uses PostGIS boundaries and raster inputs, FastAPI feature extraction, and GeoServer WMS. The final LR uses 47 GIS features at 3.5 km plus supplied rainfall. Event history, alerts and the old rubric are not model features.

## 1. Purpose

This document defines how GIS outputs are delivered from the QGIS workflow to the backend development team.

Its purpose is to ensure that:
- GIS outputs follow a consistent naming convention.
- Coordinate reference systems and raster grids are documented.
- Backend developers know which files are final.
- The database stores correct metadata and file references.
- The frontend can access map layers through a configured map service.
- GIS and backend development can proceed independently.

## 2. Responsibilities

### GIS Developer

Responsible for:
- Downloading and preparing source datasets.
- Clipping data to the study area.
- Reprojecting and aligning raster datasets.
- Deriving slope and distance layers.
- Providing aligned raster/vector inputs and importing the 12 analysis rasters into PostGIS Raster.
- Providing metadata and source documentation.
- Identifying which outputs are final and which are intermediate.

### Backend and Database Developer

Responsible for:
- Creating PostgreSQL/PostGIS database structures.
- Managing GIS layer metadata.
- Importing required vector datasets into PostGIS.
- Verifying that PostGIS contains all runtime raster inputs.
- Exposing feature extraction and final LR scoring after complete source verification.
- Building APIs to expose GIS metadata and spatial information.
- Integrating rainfall records and warning logic after requirements are finalized.

The backend developer must not independently change GIS scoring rules or modify final GIS analysis outputs.

## 3. Coordinate Reference System

The main GIS analysis CRS is:

| Property | Value |
|---|---|
| CRS | EPSG:32648 |
| Name | WGS 84 / UTM zone 48N |
| Raster resolution | 250 meters |
| Raster format | GeoTIFF |
| Raster NoData | -9999 |

Vector data received from external sources may use another CRS. The actual CRS must be recorded and transformed where necessary.

The GIS inputs used by the current model must satisfy the schema and alignment requirements in the research feature-extraction pipeline. Do not infer a current weighted-overlay scoring workflow from the raster grid requirements below.

## 4. Raster Integration Requirements

Every final raster delivered to the backend team must have:

- File name.
- Description.
- Factor or map name.
- CRS.
- Pixel size.
- Extent.
- Number of rows and columns.
- NoData value.
- Data type.
- Minimum and maximum values, where meaningful.
- Processing status.
- Relative file path.
- Unit and interpretation of pixel values.

The GeoTIFFs remain source/exchange files. Runtime feature extraction reads database-stored rasters from `raster_data`, not local TIFF paths. The database must have the `postgis_raster` extension and these 12 single-band tables, all EPSG:32648, 250 m, in the same grid and stored in-database:

`elevation`, `slope`, `distance_roads`, `distance_rivers`, `clay`, `sand`, `silt`, `soc`, `bdod`, `cfvo`, `lithology`, `landcover`.

The AOI is `public.study_area_4_provinces`. Backend readiness checks the extension, table metadata, alignment, in-database bands, and AOI table before feature extraction.

### 4.1 Raster Grid Alignment

Raster inputs used together by the GIS feature-extraction workflow must have compatible:
- CRS.
- Pixel size.
- Extent.
- Number of rows and columns.
- Grid origin.
- NoData handling.

Do not assume two rasters are aligned merely because they have the same CRS and nominal resolution.

### 4.2 Raster Naming Convention

Recommended naming pattern:

`<factor>_<study_area>_<crs>_<resolution>_<version>.tif`

Example:

`dem_4provinces_utm48_250m_v1.tif`

The actual file names must be recorded in the data manifest. Do not rename files without updating the manifest and metadata.

### 4.3 Final and Intermediate Files

Only files explicitly marked as final should be registered for production use.

Intermediate processing files must not be exposed as final map layers.

## 5. Vector Integration Requirements

For every final vector dataset, provide:

- File name.
- Layer name.
- Geometry type.
- CRS.
- Attribute field names.
- Attribute descriptions.
- Source.
- License.
- Processing status.

Preferred exchange formats:
- GeoPackage.
- GeoJSON where appropriate.

Required vectors may include:
- Study area boundaries.
- Historical landslide event locations.
- Roads and waterways, if needed for application queries.
- Other spatial features approved by the project.

Not every source vector must be imported into PostGIS. Import only datasets needed for application queries, spatial filtering or display through the selected architecture.

## 6. Model Runtime Handover

The frozen final LR is copied to backend/models/landslide_lr.joblib with schema, release, AOI and derived PostGIS fingerprints. POST /predictions/features extracts 47 GIS features at 3500 m. POST /predictions appends required rain_24h_mm and runs the full original pipeline and threshold after checking the runtime and complete PostGIS pixel/grid/AOI contract. Missing imports keep scoring unavailable.

Rain is a finite, nonnegative number in mm, using the training daily convention UTC+7. Manual mode uses the supplied amount. With `rainfall_source=open_meteo_forecast`, BE fetches Open-Meteo / ECMWF IFS for the selected date (today and the next two days), omits caller rainfall and returns forecast provenance. This grid-cell forecast differs from the CMORPH regional average used in training; its predictive performance is unvalidated. Event records and legacy rubric tables are not features. See [API contract](api_specification.md#310-final-lr-assessment), [rainfall setup](rainfall_setup.md), [backend setup](../backend/README.md), and [QGIS import](qgis_postgis_setup.md).

## 7. Map Serving Contract

Current development architecture:
- GeoServer publishes raster/vector layers using WMS.
- FastAPI returns dissolved province boundaries as GeoJSON and reads 47 raster-derived features from PostGIS.
- React and CesiumJS consume the backend API and configured WMS layers.
- CesiumJS uses a 3D terrain service and OpenStreetMap imagery; the frontend displays provider attribution.

The backend should store or construct URLs from centralized configuration rather than hard-coding a developer's local address.

The frontend should not access arbitrary server filesystem paths.

## 8. Data Manifest

The GIS developer maintains:

`data/manifest.csv`

The manifest should contain at least:

| Field | Description |
|---|---|
| dataset_id | Unique dataset identifier |
| dataset_name | Dataset name |
| source | Original source |
| category | DEM, terrain, soil, geology, land cover, etc. |
| original_format | Original format |
| processed_format | Final format |
| crs | CRS |
| resolution | Spatial resolution, if applicable |
| processing_status | Raw, processing, processed, final |
| license | Data license |
| local_path | Relative file path |
| notes | Processing and quality notes |

The backend developer uses this manifest to register GIS metadata. The manifest is not a replacement for the database; it is the handover inventory.

## 9. File Storage and Path Configuration

Original raster files may be retained outside PostgreSQL as source/provenance assets. The current backend runtime reads raster pixels from PostGIS Raster tables and must not depend on a developer's local filesystem.

For development, the project may use a shared data directory:

```text
Landslide-WebGIS/
├── data/
│   ├── raw/
│   ├── processed/
│   └── final/
├── backend/
└── database/
```

The source-file directory structure must be agreed by the team. Import required runtime rasters into `raster_data` using `raster2pgsql`; record the source filenames and checksums for future model-provenance validation.

The API does not use a `GIS_DATA_ROOT` setting. For map display, GeoServer may publish its own configured data store; that is separate from the backend's database-based feature extraction.

## 10. Handover Checklist

### GIS Developer

- [ ] Final files are clearly distinguished from intermediate files.
- [ ] CRS is verified.
- [ ] Raster alignment is verified.
- [ ] NoData values are documented.
- [ ] Raster units and score interpretation are documented.
- [ ] Vector geometry types and fields are documented.
- [ ] Source and license are recorded.
- [ ] `data/manifest.csv` is updated.
- [ ] Susceptibility map legend and weights are documented.
- [ ] Known limitations are documented.

### Backend Developer

- [ ] Imported raster tables match the documented source manifest.
- [ ] Runtime raster bands are stored in PostGIS, not external file references.
- [ ] Required vector layers are imported into PostGIS.
- [ ] Feature endpoint returns the expected 47 fields and enforces the common valid-cell mask/90% coverage.
- [ ] Map service can access the final files.
- [ ] API responses match `api_specification.md`.
- [ ] Spatial queries are tested.
- [ ] No intermediate raster is published as a final map.

## 11. Change Management

If a GIS file is replaced or regenerated:
1. Update its version or processing metadata.
2. Update `data/manifest.csv`.
3. Notify the backend developer.
4. Update the database metadata.
5. Verify that the map service references the correct file.
6. Retest the frontend map display.

If the API contract or database structure changes:
1. Update the relevant documentation.
2. Update SQL scripts and migrations.
3. Notify the frontend developer.
4. Run integration tests.

## 12. Current Decisions and Pending Items

| Item | Current status |
|---|---|
| Main analysis CRS | EPSG:32648 |
| Main raster resolution | 250 m |
| Raster source format | GeoTIFF |
| Runtime raster storage | PostGIS Raster, schema `raster_data` |
| Vector database | PostGIS |
| Backend framework | FastAPI |
| Frontend map library | React + CesiumJS |
| Map service | GeoServer WMS (local development configuration) |
| Prediction model | Frozen LR integrated; requires matching GIS imports and ML runtime |
| Prediction radius | Fixed 3500 m |
| Model features | 47 GIS features from PostGIS plus rain_24h_mm |
| Rainfall API provider | TBD; no current live data |
| Historical landslide data | Not loaded into the application database |
| Warning thresholds | Not defined; no operational warning engine |
| Final GIS output directory | To be agreed |

Pending items must be resolved before production integration, but they do not block the initial database and backend foundation.
