# Frozen final LR

- `landslide_lr.joblib`: unchanged copy of research/final/weights/model.joblib.
- `release.json`, `feature_schema.json`: original final release metadata.
- `aoi.geojson`: checksum-verified AOI used during training.
- `postgis_fingerprint.json`: canonical PostgreSQL float8[][] pixel hashes, derived from all 12 checksum-verified original rasters.

Fixed radius: 3500 m. Inputs: 47 GIS features plus required daily rainfall `rain_24h_mm`. Original LR threshold: 0.28839018936678334. No refitting.

The backend runs the full saved sklearn pipeline through scripts/predict_landslide.py. Use the frozen runtime in requirements-model.txt. A model path override must keep all metadata files alongside the bundle.

Packaging is a maintainer operation using QGIS Python, not a runtime dependency:

```powershell
& 'C:/Program Files/QGIS 4.2.3/bin/python-qgis.bat' -B backend/scripts/package_final_model.py `
  --release research/final --gis-dir ../QGIS/ie402 --output backend/models
```

Only use the trusted frozen release. To update GIS or model weights, create and validate a new matching release; do not edit checksums to bypass verification.

The root `.gitattributes` preserves exact bytes in model metadata/AOI and `research/final`, even with Windows `core.autocrlf=true`. A checkout that converts AOI line endings changes its checksum and disables scoring. After applying these attributes to an existing clean checkout, restore the affected artifacts from Git; do not regenerate hashes to accept altered files.
