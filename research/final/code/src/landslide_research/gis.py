"""GDAL feature sampling on the existing common raster grid; no QGIS project edits."""
from pathlib import Path
import hashlib
import math

import numpy as np
import pandas as pd
from osgeo import gdal, ogr, osr

from .schema import RASTERS, FEATURES, NUMERIC, CATEGORIES

gdal.UseExceptions()
ogr.UseExceptions()
osr.UseExceptions()


def srs(epsg):
    ref = osr.SpatialReference()
    ref.ImportFromEPSG(epsg)
    ref.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return ref


class GIS:
    def __init__(self, root, aoi='study_area_4_provinces.geojson'):
        self.root = Path(root).resolve()
        self.aoi_path = self.root / aoi
        self.arrays = {}
        reference = None
        for name, filename in RASTERS.items():
            path = self.root / filename
            ds = gdal.Open(str(path))
            grid = (ds.RasterXSize, ds.RasterYSize, ds.GetGeoTransform())
            crs = osr.SpatialReference(wkt=ds.GetProjection())
            crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
            if reference is None:
                reference = grid
                self.width, self.height, self.gt = grid
                self.crs = crs
                self.projection = ds.GetProjection()
                if not crs.IsSame(srs(32648)):
                    raise ValueError('Expected metric grid EPSG:32648; check GIS input version.')
                if self.gt[2] or self.gt[4] or self.gt[1] <= 0 or self.gt[5] >= 0:
                    raise ValueError('Expected north-up grid.')
            elif grid[:2] != reference[:2] or not np.allclose(grid[2], reference[2], rtol=0, atol=1e-7) or not crs.IsSame(self.crs):
                raise ValueError(f'Raster grid mismatch: {filename}')
            band = ds.GetRasterBand(1)
            a = band.ReadAsArray().astype(np.float64)
            nodata = band.GetNoDataValue()
            invalid = ~np.isfinite(a) | (band.GetMaskBand().ReadAsArray() == 0)
            if nodata is not None:
                invalid |= a == nodata
            a[invalid] = np.nan
            self.arrays[name] = a
        self.to_grid = osr.CoordinateTransformation(srs(4326), self.crs)
        self.to_wgs = osr.CoordinateTransformation(self.crs, srs(4326))
        source = ogr.Open(str(self.aoi_path))
        layer = source.GetLayer(0)
        aoi_crs = layer.GetSpatialRef()
        if aoi_crs is None:
            raise ValueError('AOI has no CRS.')
        aoi_crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        transform = osr.CoordinateTransformation(aoi_crs, self.crs)
        mem = ogr.GetDriverByName('MEM').CreateDataSource('')
        target = mem.CreateLayer('aoi', self.crs, ogr.wkbUnknown)
        self.polygons = []
        for f in layer:
            geom = f.GetGeometryRef().Clone()
            geom.Transform(transform)
            self.polygons.append(geom)
            feature = ogr.Feature(target.GetLayerDefn())
            feature.SetGeometry(geom)
            target.CreateFeature(feature)
        raster = gdal.GetDriverByName('MEM').Create('', self.width, self.height, 1, gdal.GDT_Byte)
        raster.SetGeoTransform(self.gt)
        raster.SetProjection(self.projection)
        gdal.RasterizeLayer(raster, [1], target, burn_values=[1])
        self.aoi = raster.ReadAsArray().astype(bool)
        self.valid = self.aoi.copy()
        for name, a in self.arrays.items():
            self.valid &= np.isfinite(a)
            if name in CATEGORIES:
                self.valid &= np.isin(a, CATEGORIES[name])
        self.lithology_names = {}
        self.support_files = []
        litho = self.root / 'GLiM_4provinces_utm48.gpkg'
        if litho.exists():
            source = ogr.Open(str(litho))
            for feature in source.GetLayer(0):
                code, name = int(feature['litho_id']), str(feature['Litho'])
                if code not in CATEGORIES['lithology'] or (code in self.lithology_names and self.lithology_names[code] != name):
                    raise ValueError('GLiM vector codebook is inconsistent with the raster feature schema.')
                self.lithology_names[code] = name
            self.support_files.append(litho)
        self.district_source = None
        district = self.root / 'district.geojson'
        if district.exists():
            self.district_source = ogr.Open(str(district))
            self.district_layer = self.district_source.GetLayer(0)
            district_crs = self.district_layer.GetSpatialRef()
            district_crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
            self.to_district = osr.CoordinateTransformation(self.crs, district_crs)
            self.support_files.append(district)

    def cell_xy(self, row, col):
        return self.gt[0] + (col + .5) * self.gt[1], self.gt[3] + (row + .5) * self.gt[5]

    @staticmethod
    def block_id(x, y, block_size):
        if not math.isfinite(block_size) or block_size <= 0:
            raise ValueError('block_size must be positive.')
        return f'{math.floor(x / block_size)}:{math.floor(y / block_size)}'

    def blocks(self, block_size):
        rr, cc = np.where(self.aoi)
        xx, yy = self.cell_xy(rr, cc)
        return sorted({self.block_id(x, y, block_size) for x, y in zip(xx, yy)})

    def fingerprint(self):
        paths = [self.root / filename for filename in RASTERS.values()] + [self.aoi_path, *self.support_files]
        result = {}
        for path in paths:
            digest = hashlib.sha256()
            with path.open('rb') as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                    digest.update(chunk)
            result[path.name] = digest.hexdigest()
        return dict(crs='EPSG:32648', grid=list(self.gt), width=self.width,
                    height=self.height, sha256=result)

    def extract(self, points, block_size=20000):
        for key in ['record_id', 'longitude', 'latitude']:
            if key not in points:
                raise ValueError(f'Missing input column: {key}')
        if points.record_id.isna().any() or not points.record_id.is_unique:
            raise ValueError('record_id must be present and unique.')
        rows = []
        for source in points.to_dict('records'):
            row = {**source, **{f: np.nan for f in FEATURES}, 'x': np.nan, 'y': np.nan,
                   'cell_id': '', 'block_id': '', 'gis_status': 'invalid_coordinate'}
            try:
                lon, lat = float(source['longitude']), float(source['latitude'])
                if not np.isfinite([lon, lat]).all() or not (-180 <= lon <= 180 and -90 <= lat <= 90):
                    raise ValueError('invalid_coordinate')
                x, y, _ = self.to_grid.TransformPoint(lon, lat)
                if not np.isfinite([x, y]).all():
                    raise ValueError('invalid_coordinate')
                col = math.floor((x - self.gt[0]) / self.gt[1])
                r = math.floor((y - self.gt[3]) / self.gt[5])
                row.update(x=x, y=y)
                if not (0 <= r < self.height and 0 <= col < self.width):
                    row['gis_status'] = 'outside_grid'
                else:
                    # Allocate the raster sampling unit consistently, even at block edges.
                    cx, cy = self.cell_xy(r, col)
                    row.update(cell_id=f'{r}:{col}', block_id=self.block_id(cx, cy, block_size))
                    point = ogr.Geometry(ogr.wkbPoint)
                    point.AddPoint_2D(x, y)
                    if not self.aoi[r, col] or not any(p.Intersects(point) for p in self.polygons):
                        row['gis_status'] = 'outside_aoi'
                    else:
                        row.update({name: a[r, col] for name, a in self.arrays.items()})
                        if np.isfinite(row['lithology']):
                            row['gis_lithology_name'] = self.lithology_names.get(row['lithology'], '')
                        if self.district_source is not None:
                            administrative_point = point.Clone()
                            administrative_point.Transform(self.to_district)
                            self.district_layer.SetSpatialFilter(administrative_point)
                            self.district_layer.ResetReading()
                            district = self.district_layer.GetNextFeature()
                            if district is not None:
                                row['gis_province'] = district['Province']
                                row['gis_district'] = district['District']
                        if any(not np.isfinite(row[k]) for k in CATEGORIES):
                            row['gis_status'] = 'missing_categorical'
                        elif any(row[k] not in allowed for k, allowed in CATEGORIES.items()):
                            row['gis_status'] = 'invalid_category'
                        else:
                            missing = sum(not np.isfinite(row[k]) for k in NUMERIC)
                            row['gis_status'] = 'no_features' if missing == len(NUMERIC) else ('partial_numeric' if missing else 'ok')
            except (ValueError, TypeError, RuntimeError):
                row['gis_status'] = 'invalid_coordinate'
            rows.append(row)
        return pd.DataFrame(rows)
