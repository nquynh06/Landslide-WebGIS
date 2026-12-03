# System Architecture

## 1. Architecture Overview

Landslide-WebGIS follows a layered architecture consisting of four main layers:

1. GIS Processing Layer
2. Data Management Layer
3. Backend Application Layer
4. Frontend Presentation Layer

## 2. System Components

### 2.1. GIS Processing Layer

Technology: QGIS

Responsibilities:

- Collect and preprocess geographic datasets.
- Reproject and standardize spatial data.
- Derive terrain factors from DEM.
- Prepare geology, soil, land-cover, and other GIS inputs.
- Calculate distance to roads and waterways.
- Preserve the fixed raster grid and document source-data versions.
- Deliver aligned source rasters for import into PostGIS Raster and the separate research workflow.

Main outputs:

- Aligned factor rasters and vector boundaries.
- Source data and processing documentation; the trained scoring bundle is not currently connected to the backend.
- GIS project and processing documentation.

### 2.2. Data Management Layer

Technology: PostgreSQL + PostGIS

Responsibilities:

- Store administrative boundaries and selected vector features.
- Store GIS layer metadata.
- Store susceptibility map metadata and file references.
- Store the 12 aligned model-input rasters as PostGIS Raster tables in `raster_data`.
- Provide PostGIS boundaries, rasters, and GLiM attributes to backend/GeoServer.
- Retain empty rainfall, landslide-event, and alert tables for future ingestion.

Original GeoTIFF source files can remain outside the database. Runtime raster sampling uses database-stored tiles; `out_db` file references are not accepted by backend readiness checks.

### 2.3. Backend Application Layer

Technology: Python + FastAPI

Responsibilities:

- Provide REST APIs for the frontend.
- Connect to PostgreSQL/PostGIS.
- Return dissolved four-province boundaries as GeoJSON.
- Read the 12 PostGIS raster tables and return a 47-feature vector for a fixed 3.5 km region.
- Run frozen final LR with GIS and supplied rain_24h_mm after source verification.
- Keep rainfall/event APIs separate; they currently contain no operational data.

### 2.4. Frontend Presentation Layer

Technology: React + CesiumJS

Responsibilities:

- Display the study area and map layers.
- Display the four provinces, 3D terrain, and configured GeoServer WMS layers.
- Let users select a province, map coordinate, and display date.
- Show static relative model scores without presenting them as event probabilities.
- Accept supplied daily rainfall and indicate that live rainfall providers and historical-event ingestion remain unconnected.

## 3. System Data Flow

### 3.1. Static Susceptibility Flow

1. Geographic datasets are collected.
2. QGIS preprocesses and standardizes the datasets.
3. Import the 12 aligned input rasters into PostGIS Raster schema `raster_data`.
4. FastAPI clips raster tiles to the AOI and 3.5 km region, applies a common valid-cell mask, and calculates 47 features.
5. `POST /api/v1/predictions/features` returns features and GIS coverage; it does not calculate a score.
6. FastAPI appends supplied rain_24h_mm and runs the original final LR pipeline and threshold. Missing imports/runtime keep scoring unavailable.
7. CesiumJS displays boundaries and explicitly published WMS layers.

The selected date describes caller-supplied daily rainfall; the date itself and historical events are not features. Rainfall is not fetched automatically. Results are not official warnings or calibrated event probabilities.

### 3.2. Future Rainfall and Event Flow

Rainfall-provider integration, event ingestion, warning thresholds, and alert generation are not implemented. Existing database/API structures remain empty until their sources and validation rules are selected.

## 4. Component Interaction

| Source | Destination | Purpose |
|---|---|---|
| QGIS | PostGIS Raster | Import processed raster tiles for backend feature extraction |
| QGIS | PostgreSQL/PostGIS | Import selected vector data |
| Backend | PostgreSQL/PostGIS | Read application data, raster pixels, boundaries, and feature attributes |
| Backend | Map service | Retrieve map metadata or layer information |
| Frontend | Backend | Request application data |
| Frontend | GeoServer | Display configured WMS layers |

## 5. Map Publishing Strategy

GeoServer serves configured raster/vector layers using WMS. FastAPI returns study boundaries from PostGIS as GeoJSON and handles application/model requests. The browser does not connect directly to PostgreSQL or access server file paths. GeoServer must allow the frontend origin through CORS when served on a different port.

## 6. Important Design Principles

- Keep GIS processing separate from application logic.
- Keep original raster source files available for provenance; the API reads runtime rasters from PostGIS.
- Use consistent CRS and raster grids expected by the trained model.
- Separate static susceptibility from future time-dependent rainfall information.
- Never return a fallback score when the model, GIS data, or inference runtime is missing.
- Store source metadata and processing history.
- Keep warning thresholds configurable and documented.
- Do not expose API keys or database credentials in source code.

## 7. Current Development Status

BE/FE are wired to final LR at 3500 m with direct rainfall input. GIS import is a manual deployment step: [QGIS → PostGIS](qgis_postgis_setup.md). Operational rainfall/event ingestion remains separate.

