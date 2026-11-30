"""Summarize the delivered GIS inputs without changing rasters or the QGIS project.

Run from the course workspace with QGIS's Python environment:
  python-qgis.bat Landslide-WebGIS/qgis/processing/analyze_rubric_inputs.py
The JSON is the source for the draft rubric workbook and report.
"""

from pathlib import Path
from collections import Counter
import csv
import hashlib
import json

import numpy as np
from osgeo import gdal, ogr, osr


ROOT = Path(__file__).resolve().parents[3]
INPUT = ROOT / "QGIS" / "ie402"
OUTPUT = ROOT / "outputs" / "20261130-landslide-rubric"
FACTORS = {
    "elevation": ("dem_4provinces_utm48_250m.tif", "Độ cao", "m", 1),
    "slope": ("slope_4provinces_utm48_250m.tif", "Độ dốc", "degree", 1),
    "lithology": ("GLiM_4provinces_utm48_250m.tif", "Thạch học", "litho_id", 1),
    "landcover": ("worldcover_4provinces_utm48_250m.tif", "Lớp phủ", "WorldCover code", 1),
    "clay": ("SoilGrids_clay_15-30cm_utm48_250m_v3.tif", "Sét", "% if original g/kg", 10),
    "sand": ("SoilGrids_sand_15-30cm_utm48_250m.tif", "Cát", "% if original g/kg", 10),
    "silt": ("SoilGrids_silt_15-30cm_utm48_250m.tif", "Bụi", "% if original g/kg", 10),
    "soc": ("SoilGrids_soc_15-30cm_utm48_250m.tif", "Carbon hữu cơ", "g/kg if original dg/kg", 10),
    "bdod": ("SoilGrids_bdod_15-30cm_utm48_250m.tif", "Dung trọng", "kg/dm3 if original cg/cm3", 100),
    "cfvo": ("SoilGrids_cfvo_15-30cm_utm48_250m.tif", "Mảnh thô", "vol.% if original cm3/dm3", 10),
    "roads": ("distance_roads_250m_corrected.tif", "Khoảng cách đường", "m", 1),
    "rivers": ("distance_rivers_250m_corrected.tif", "Khoảng cách sông/suối", "m", 1),
}


def write_csv(path, rows):
    if not rows:
        return
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    gdal.UseExceptions()
    ogr.UseExceptions()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    reference = gdal.Open(str(INPUT / FACTORS["elevation"][0]))
    srs = osr.SpatialReference(wkt=reference.GetProjection())
    transform = reference.GetGeoTransform()
    assert (reference.RasterXSize, reference.RasterYSize) == (1233, 1004)
    assert transform == (202053.5372, 250, 0, 2526140.8162, 0, -250)
    assert srs.GetAuthorityCode(None) == "32648"
    pixel_area = abs(transform[1] * transform[5]) / 1_000_000
    source = ogr.Open(str(INPUT / "study_area_4_provinces.geojson"))
    boundary = source.GetLayer()
    provinces = sorted({feature.GetField("Province") for feature in boundary})
    assert len(provinces) == 4
    boundary.ResetReading()
    projected = ogr.GetDriverByName("MEM").CreateDataSource("")
    polygons = projected.CreateLayer("aoi", srs=srs, geom_type=ogr.wkbMultiPolygon)
    polygons.CreateField(ogr.FieldDefn("province_id", ogr.OFTInteger))
    conversion = osr.CoordinateTransformation(boundary.GetSpatialRef(), srs)
    for feature in boundary:
        geometry = feature.GetGeometryRef().Clone()
        geometry.Transform(conversion)
        target = ogr.Feature(polygons.GetLayerDefn())
        target.SetGeometry(geometry)
        target.SetField("province_id", provinces.index(feature.GetField("Province")) + 1)
        polygons.CreateFeature(target)
    mask_ds = gdal.GetDriverByName("MEM").Create(
        "", reference.RasterXSize, reference.RasterYSize, 1, gdal.GDT_Byte
    )
    mask_ds.SetGeoTransform(transform)
    mask_ds.SetProjection(reference.GetProjection())
    gdal.RasterizeLayer(mask_ds, [1], polygons, options=["ATTRIBUTE=province_id"])
    province_mask = mask_ds.ReadAsArray()
    aoi = province_mask > 0
    assert int(aoi.sum()) == 633743
    common = aoi.copy()
    report = {
        "date": "2026-11-30", "status": "draft characterization, not validated susceptibility",
        "grid": {"crs": "EPSG:32648", "size": [1233, 1004], "geotransform": transform},
        "pixel_area_km2": pixel_area, "aoi_pixels": int(aoi.sum()),
        "aoi_area_km2": float(aoi.sum() * pixel_area),
        "mask_rule": "pixel centre within existing study area; no water exclusion",
        "factors": [], "province_statistics": [], "descriptive_quantiles": [],
    }
    arrays, valid_masks = {}, {}
    for factor_id, (filename, label, unit, divisor) in FACTORS.items():
        path = INPUT / filename
        dataset = gdal.Open(str(path))
        current_srs = osr.SpatialReference(wkt=dataset.GetProjection())
        assert dataset.GetGeoTransform() == transform and current_srs.IsSame(srs)
        band = dataset.GetRasterBand(1)
        raw = band.ReadAsArray()
        valid = np.isfinite(raw) & (raw != band.GetNoDataValue()) & aoi
        arrays[factor_id] = raw
        valid_masks[factor_id] = valid
        common &= valid
        values = raw[valid].astype(np.float64)
        quantiles = np.percentile(values, [0, 20, 40, 50, 60, 80, 100])
        item = {
            "factor_id": factor_id, "label": label, "file": filename,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "unit": unit, "conversion_divisor_if_original_units": divisor,
            "stored_band_unit": band.GetUnitType(), "stored_band_scale": band.GetScale(),
            "nodata": band.GetNoDataValue(), "valid_pixels_aoi": int(valid.sum()),
            "missing_pixels_aoi": int((aoi & ~valid).sum()),
            "minimum_raw": float(values.min()), "maximum_raw": float(values.max()),
            "mean_raw": float(values.mean()), "median_raw": float(quantiles[3]),
            "quantiles_raw": dict(zip(["min", "p20", "p40", "p50", "p60", "p80", "max"], quantiles.tolist())),
        }
        if factor_id in ["lithology", "landcover"]:
            codes, counts = np.unique(values, return_counts=True)
            item["categories"] = [
                {"code": int(code), "pixel_count": int(count), "area_km2": float(count * pixel_area)}
                for code, count in zip(codes, counts)
            ]
        else:
            histogram, edges = np.histogram(values, bins=40)
            item["histogram"] = {"counts": histogram.tolist(), "edges_raw": edges.tolist()}
        if factor_id in ["clay", "sand", "silt", "soc", "bdod", "cfvo"]:
            edges = quantiles[[0, 1, 2, 4, 5, 6]]
            # These are descriptive data quintiles, not landslide-risk classes.
            assert np.all(np.diff(edges) > 0)
            memberships = np.searchsorted(edges[1:-1], values, side="right")
            for i in range(5):
                count = int((memberships == i).sum())
                report["descriptive_quantiles"].append({
                    "factor_id": factor_id, "class_id": f"Q{i+1}",
                    "lower_raw": float(edges[i]), "upper_raw": float(edges[i+1]),
                    "lower_converted_if_raw": float(edges[i] / divisor),
                    "upper_converted_if_raw": float(edges[i+1] / divisor),
                    "upper_inclusive": i == 4, "pixel_count": count,
                    "area_km2": count * pixel_area, "risk_score": None,
                    "interpretation": "Quintile mô tả; không suy ra mức nhạy cảm từ Q1–Q5",
                })
            assert sum(row["pixel_count"] for row in report["descriptive_quantiles"] if row["factor_id"] == factor_id) == int(valid.sum())
        for index, province in enumerate(provinces, 1):
            inside = province_mask == index
            present = inside & valid
            v = raw[present]
            report["province_statistics"].append({
                "province": province, "factor_id": factor_id,
                "aoi_pixels": int(inside.sum()), "valid_pixels": int(present.sum()),
                "missing_pixels": int((inside & ~valid).sum()),
                "minimum_raw": float(v.min()), "median_raw": float(np.median(v)),
                "maximum_raw": float(v.max()),
            })
        report["factors"].append(item)
    assert len(report["factors"]) == 12
    assert int(common.sum()) == 619828
    report["common_all_12"] = {"valid_pixels": int(common.sum()), "coverage": float(common.sum() / aoi.sum())}
    numerical = [key for key in FACTORS if key not in ["landcover", "lithology"]]
    report["correlation"] = {"variables": numerical, "pearson": np.corrcoef([arrays[key][common] for key in numerical]).tolist(), "pixels": int(common.sum()), "note": "descriptive, spatially autocorrelated; no independence test"}
    geology = ogr.Open(str(INPUT / "GLiM_4provinces_utm48.gpkg"))
    report["lithology_mapping"] = sorted(
        {(f.GetField("litho_id"), f.GetField("Litho")) for f in geology.GetLayer()}, key=lambda row: row[0]
    )
    assert len(report["lithology_mapping"]) == 20
    report["vectors"] = []
    for filename in ["GLiM_4provinces_utm48.gpkg", "study_area_4_provinces.geojson", "district.geojson"]:
        ds = ogr.Open(str(INPUT / filename)); layer = ds.GetLayer()
        report["vectors"].append({"file": filename, "features": layer.GetFeatureCount(), "crs": layer.GetSpatialRef().GetAuthorityCode(None)})
    rain_path = ROOT / "mua_tay_bac_20261122_1900_ICT.tif"
    ds = gdal.Open(str(rain_path)); b = ds.GetRasterBand(1); a = b.ReadAsArray()
    v = a[np.isfinite(a) & (a != b.GetNoDataValue())]
    report["rainfall"] = {"file": rain_path.name, "sha256": hashlib.sha256(rain_path.read_bytes()).hexdigest(), "size": [ds.RasterXSize, ds.RasterYSize], "geotransform": ds.GetGeoTransform(), "crs": osr.SpatialReference(wkt=ds.GetProjection()).GetAuthorityCode(None), "unit": b.GetUnitType(), "valid_pixels": len(v), "minimum": float(v.min()), "maximum": float(v.max()), "unique_values": len(np.unique(v)), "timestamp_source": "filename only; provider and observation/forecast meaning not established"}
    events = json.loads((ROOT / "sat-lo-nui-tay-bac-2016-2026.json").read_text(encoding="utf-8"))
    report["landslide_locations"] = {"rows": len(events), "provinces": dict(Counter(row["tinh"] for row in events)), "fields": list(events[0]), "coordinate_fields": [], "representations": ["json", "jsonl", "md"], "note": "same location inventory in three formats, do not count three times"}
    destination = OUTPUT / "input_analysis.json"
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(OUTPUT / "province_statistics.csv", report["province_statistics"])
    write_csv(OUTPUT / "soil_descriptive_quantiles.csv", report["descriptive_quantiles"])
    print(f"PASS: 12 raster factors, 3 vectors, 48 province/factor rows, 30 soil quintiles; common pixels {common.sum()}.")
    print(f"Saved {destination.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
