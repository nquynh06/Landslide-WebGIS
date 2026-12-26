# CMORPH rainfall augmentation

186 rows / 93 complete positive-control pairs.

dataset.csv has the original GIS fields plus rain_24h_mm and rainfall quality metadata. Missing pairs and the recurring event remain in excluded_rows.csv. Rainfall windows are separate from original event dates, especially for controls. cmorph_daily_regions.csv and source_files.csv permit auditing. Read rainfall_report.json for availability and per-split counts. No model training was run. The current GIS-only trainer does not accept this schema.
