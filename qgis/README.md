# QGIS Data Preparation

QGIS is used to prepare and inspect the project's source raster and vector layers. The 12 runtime raster layers are imported into PostGIS Raster; GeoServer publishes configured map layers, and FastAPI reads PostGIS rasters for feature extraction.

The backend feature endpoint returns the fixed-5-km 47-feature vector from PostGIS. Model scoring is currently unavailable until a trained bundle and PostGIS source-fingerprint validator are implemented. Do not treat the old factor-score/weighted-overlay outputs as the current prediction method.

## Data locations

- `project/`: QGIS project files.
- `styles/`: QGIS layer styles.
- `processing/`: Processing notes and scripts.

Keep the original source data unchanged, and document the CRS, resolution, NoData value, source, and processing steps for derived layers. Research training and API runtime extraction are separate: QGIS/research consumes source datasets, while the API reads the imported PostGIS Raster tables. Do not modify files under `research/` as part of backend integration.

See [`docs/gis_methodology.md`](../docs/gis_methodology.md), [`database/README.md`](../database/README.md), and [`backend/README.md`](../backend/README.md) for GIS preparation, raster import, and runtime setup.
