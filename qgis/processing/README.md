# QGIS Processing Notes

This folder is for QGIS processing models, scripts, and workflow notes. It does not contain the active prediction model or its trained bundle.

The API runtime feature extraction uses the fixed-5-km contract described in [`docs/ml_training_workflow.md`](../../docs/ml_training_workflow.md), but reads the 12 raster tables from PostGIS schema `raster_data`; it does not open local GeoTIFFs or run a QGIS Python runtime. Research training remains a separate workflow. Model scoring is not enabled until a trained bundle can be matched against the PostGIS source fingerprint.

Do not use the older factor-score or weighted-overlay workflow as the application's prediction method. Rainfall, event history, and the date selected in the UI are not current model inputs.

See [`docs/gis_methodology.md`](../../docs/gis_methodology.md) for the GIS/model boundary, [`database/README.md`](../../database/README.md) for PostGIS Raster setup, and [`backend/README.md`](../../backend/README.md) for API run instructions.
