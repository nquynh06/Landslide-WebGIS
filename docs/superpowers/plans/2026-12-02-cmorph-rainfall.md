# CMORPH rainfall implementation plan

Approved scope: implement the rainfall augmentation described in chat, run it,
and export a separate dataset. Do not fit models or modify the reviewed GIS input.

## Files and interfaces

- `research/cmorph_rainfall.py`: standalone QGIS Python command. Reuse installed
  GDAL, NumPy, pyproj and Shapely; no new environment or dependency needed.
- `research/tests/test_cmorph_rainfall.py`: numerical and dataset-boundary tests.
- `research/PIPELINE.md`, `research/README.md`: runnable command and output contract.
- Ignored artifacts: source/subset cache in `research/data/raw/rainfall/cmorph/`,
  daily region table in `research/data/interim/`, and frozen outputs in
  `research/data/processed/r3500_cmorph_v1/`.

## Work

- [x] Inspect a real NC file, verify scale, units, missing values, time bounds,
  grid orientation and public spatial subset access before writing the reader.
- [x] Write failing tests for UTC+7 day boundaries, rate integration, missing
  half-hours, area weighting, interval averaging and within-split pairing.
- [x] Implement native-cell intersection weights, strict daily completeness,
  deterministic one-to-one control matching, source caching/retries and reporting.
- [x] Run tests and actual augmentation. Retain missing pairs in an audit;
  only complete positive/control pairs enter the final dataset. Preserve splits.
- [x] Verify original-file hashes, output provenance and all retained GIS cells.
  Document the run and any unavailable dates. Run the existing research tests.

## Decisions

One rainfall predictor: `rain_24h_mm`, averaged across candidate event days for
date intervals. Source CF time bounds decide integration; never infer one file
equals one half-hour. `supp-db-013` is excluded only in the new temporal dataset.
Pair controls to positive dates within the original split, retaining original
control date metadata and storing separate rainfall-window metadata.

The full-resolution product remains CMORPH V1.0 ADJ. Do not replace unavailable
dates with a different product or zeros. Forecast evaluation and model feature
changes are outside this augmentation task.

## Execution ledger

- Real file verified: two 30-minute steps per hourly file, packed int16,
  scale 0.01, missing -999, mm/hr; native grid is north-up after GDAL reading.
- Ruling: use full hourly files via OSDF, retain only native decoded subsets.
  NCSS succeeded for one probe but imposed a two-connection limit and became
  impractically slow in batch. This costs several GB of transfer while keeping
  only a small subset cache on disk. The source product stays identical.
- Ruling: use GDAL /vsimem for NetCDF, because the Windows library cannot read
  the workspace's accented absolute path. No new runtime dependency remains.
- Tests: 82 research tests passed, including 12 CMORPH tests; the added cache
  recovery regressions were observed failing before fixing them.
- Independent review: core scientific path accepted; one cache-recovery finding
  fixed and re-reviewed. Invalid files are quarantined and refetched boundedly.
- Actual extraction completed: 94 candidate pairs, 159 local days, 3816 hours.
  3696 hours valid, 120 hours unavailable for May2026. Final output has 186 rows,
  93 complete pairs, 48 predictors; train/valid/test 130/20/36. No model fitting.
- Post-run verification PASS: every reviewed source file hash unchanged; all
  original cells across all retained/excluded rows unchanged; complete positive/
  control pairs preserve splits and rainfall windows; every retained rainfall
  mean matches the complete daily table; 3696 cache hashes/timestamps verified.
  The recurring event and its excess control are excluded; unavailable May2026
  removes inventory-0307 and its paired control. Missing values are never zero-filled.
