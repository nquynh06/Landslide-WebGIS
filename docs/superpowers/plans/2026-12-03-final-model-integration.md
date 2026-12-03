# Final LR integration

Implement the user's requested BE/FE synchronization in the current checkout.

## Contract

- Preserve the frozen LR checkpoint, rename its BE copy `backend/models/landslide_lr.joblib`.
- Fixed 3500 m radius; 47 GIS features plus required, finite, nonnegative `rain_24h_mm`.
- Keep PostGIS raster extraction. Verify its grid, pixel values and AOI against the frozen model's original GIS sources before scoring. Do not trust a file name or metadata-only match.
- Run the complete sklearn pipeline and original threshold, without training.
- Accept rainfall directly; future rainfall providers can supply the same field. The date describes the supplied daily rainfall, with no automatic fetch.
- FE provides a rainfall input, clears outdated results and displays the score, threshold label and coverage.

## Steps

1. Write failing API tests for rain validation, ready status, scoring and unsupported GIS coverage; test final model scores against saved predictions.
2. Copy and checksum the model, schema and release. Generate a compact PostGIS fingerprint from checksum-verified source rasters and AOI. Add a compatible inference worker and wire the API.
3. Update FE request/result types, required rainfall input, copy and request lifecycle. Typecheck and build.
4. Update current API/setup docs and examples. Run backend tests, real DB checks where available, compare the original 36 test scores, then request an independent review.

## Review focus

Missing/negative/nonfinite rain must never silently become zero; GIS/model mismatch must disable scoring; unsupported coverage returns null scores; model failures/timeouts are explicit; late responses must not appear under changed inputs.

## Progress

- Initial inspection: BE scoring is hard-disabled; FE uses a static 5 km contract. Frozen LR is 3.5 km/48 features. Working tree initially clean, branch `Research`.
- Implementation uses the current checkout so local ignored GIS/model artifacts remain available.
- Implemented BE model packaging/inference, repeatable-read provenance checks, FE rain input and invalidation, and import/run documentation. No user GIS data was imported.
- Final verification: 29 related API/model/PostGIS-synthetic tests passed; all 36 saved LR scores/labels reproduced; frozen model checksum unchanged. FE TypeScript/build and git diff --check passed.
- Actual API before imports: model_configured=true, runtime_configured=true, gis_configured=false; predictions/features return explicit 503 responses rather than fabricated scores.
- Full legacy suite was attempted: catalog/database tests require landslide_webgis_test, which is absent; the expected separate database roles are also absent. No shared roles or application data were created/changed for testing.
- Independent review found GIS-error fail-open, boundary eligibility, missing/duplicate-tile semantics and boolean/nonfinite-rain validation cases. Corrected and verified with regressions and read-only synthetic PostGIS SQL.
- Decision: retain fresh full-mosaic source verification rather than an unsafe cache. It can add request latency; introduce caching only with an immutable/versioned database release identity.
- User handoff: docs/qgis_postgis_setup.md explains vector staging, all 12 raster imports, permissions and API/FE checks. Operational rainfall-provider integration is intentionally deferred as requested.

## Authorized follow-up: GIS import and full verification

- User explicitly requested importing all GIS layers and retesting. Added 12 rasters (19 tiles each), country (1561), four-province districts (38), AOI (38), GLiM (100), and 16 real catalog entries. Existing business/sample records were preserved; source checksums rechecked. Filled previously null study-area geometries.
- Created a project NOLOGIN read-only role and separate landslide_webgis_test with schema/synthetic fixtures. Full suite now passes: 60/60. A legacy pagination assertion had reversed the existing ascending negative-ID order; corrected test and documented ordering.
- Live parity exposed a one-ULP difference between PostGIS and training GDAL projection, changing a circle-edge cell. Shared worker now supplies the exact GDAL projected point; raster pixels/statistics remain in PostGIS. Added a frozen runtime projection control, outside-domain guard and regression tests.
- Verified all 47 GIS features and cell counts on all 36 saved test locations, then reproduced every LR label and score with maximum absolute error 8.104628079763643e-15. API ready/features/scoring/outside-AOI/invalid-rain checks passed. FE production build passed.
- Focused independent review found outside-projection-domain handling and unchecked projection-rounding drift; both fixed and covered by RED→GREEN tests. No deferred code findings.
- Machine-readable evidence: docs/reports/2026-12-03-postgis-import-verification.json. Source files/model weights unchanged; raster loader used temporary ASCII copies to support the Vietnamese workspace path.
