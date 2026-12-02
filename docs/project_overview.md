# Project Overview

## 1. Project Information

| Item | Description |
|---|---|
| Project Name | Landslide-WebGIS |
| Project Type | WebGIS |
| Domain | GIS and Natural Disaster Management |
| Study Area | Lai Chau, Dien Bien, Son La, and Yen Bai |
| Analysis Method | PostGIS extraction of 47 GIS features within a fixed 5 km region; model scoring pending |

## 2. Background

Mountainous areas in Northern Vietnam are vulnerable to landslides due to terrain characteristics, geological conditions, land cover, soil properties, and rainfall.

Geographic information systems can support the analysis and visualization of areas with different levels of landslide susceptibility.

The planned model is static and does not use rainfall or event history. Backend model scoring is not enabled yet; time-dependent rainfall assessment remains a separate future integration.

## 3. Problem Statement

The project addresses the following problems:

- Geographic and environmental data are collected from different sources and formats.
- Multiple environmental factors need to be standardized and analyzed consistently.
- Susceptibility information needs to be presented through an accessible web map.
- Future rainfall integration could complement spatial susceptibility information; it is not part of the current application prediction.
- Warning information requires a separately defined data source and warning engine before it can be presented as operational.

## 4. Project Objectives

1. Prepare geographic and environmental datasets for the study area.
2. Analyze landslide-related factors using QGIS.
3. Extract the fixed-5-km GIS feature vector from the PostGIS Raster layers; model scoring awaits a trained, provenance-validated bundle.
4. Develop a spatial database using PostgreSQL and PostGIS.
5. Keep rainfall ingestion and warning generation as separate future work.
6. Expose boundaries and PostGIS-derived feature extraction through FastAPI.
7. Build a 3D CesiumJS WebGIS with province, location, and date controls.
8. Provide clear model limitations in the user interface.

## 5. Study Area

The initial study area consists of four provinces in Northern Vietnam:

- Lai Chau
- Dien Bien
- Son La
- Yen Bai

The study area is represented using administrative boundary data.

The main GIS analysis uses:

- Coordinate Reference System: EPSG:32648
- Target Raster Resolution: 250 meters

## 6. Project Scope

### 6.1. Included

- GIS data collection and preprocessing.
- Terrain, geology, land cover, soil, road, and river factor analysis.
- QGIS raster/vector preparation and research-model feature extraction.
- Static regional model scoring after training and PostGIS provenance validation.
- Spatial database development.
- Future rainfall integration and warning generation (not yet implemented).
- Interactive WebGIS visualization.

### 6.2. Excluded

- Exact event timing or calibrated occurrence probability.
- Deep learning-based image classification.
- Automatic real-time landslide detection.
- Guaranteed prediction of the exact time and location of landslides.

## 7. Main System Functions

| Function | Description |
|---|---|
| Prediction Assessment | Extract GIS features for a selected location and fixed 5 km region; scoring is not yet enabled |
| GIS Layer Management | Display and control geographic layers |
| Rainfall Information | Future functionality; no operational rainfall feed is configured |
| Rainfall / Warnings | Future functionality; there is no current operational data or warning engine |
| Area Information | Display information about selected administrative areas |
| Historical Events | Future functionality; no operational event dataset is configured |

## 8. Expected Users

### General Users
- Select a province, map location, and display date; model scoring remains unavailable until the trained bundle is integrated.

### Administrators
- Manage datasets and map versions.
- Configure GIS layers and future rainfall/event ingestion.
- Manage system configuration.

## 9. Expected Deliverables

- Processed GIS datasets.
- Landslide susceptibility map.
- PostgreSQL/PostGIS database.
- FastAPI backend.
- React + CesiumJS 3D WebGIS frontend.
- Optional future rainfall integration.
- Technical documentation.

## 10. Limitations

The API currently returns GIS features from PostGIS but no model score. When enabled, a score will represent relative susceptibility in a fixed 5 km region, not a calibrated probability. The date selected in the UI is context only and is not a model feature.

Rainfall and historical-event API/database structures are retained, but currently have no operational data or warning thresholds. They do not affect the model output.

The system is intended to support geographic awareness and information visualization, not replace official disaster-warning authorities.