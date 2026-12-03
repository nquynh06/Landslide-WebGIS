"""Copy the frozen LR release and derive PostGIS pixel fingerprints (QGIS Python)."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.feature_contract import RASTER_FILES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', required=True, type=Path)
    parser.add_argument('--gis-dir', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    from osgeo import gdal
    gdal.UseExceptions()

    release = json.loads((args.release / 'release.json').read_text(encoding='utf-8'))
    schema = json.loads((args.release / 'weights/feature_schema.json').read_text(encoding='utf-8'))
    for filename, expected in schema['gis']['sha256'].items():
        if hashlib.sha256((args.gis_dir / filename).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Training source checksum mismatch: {filename}')
    model = args.release / 'weights/model.joblib'
    if hashlib.sha256(model.read_bytes()).hexdigest() != release['files_sha256']['weights/model.joblib']:
        raise ValueError('Final model checksum mismatch.')
    fingerprints = {}
    for layer, filename in RASTER_FILES.items():
        ds = gdal.Open(str(args.gis_dir / filename))
        band = ds.GetRasterBand(1)
        values = band.ReadAsArray().astype(float)
        invalid = band.GetMaskBand().ReadAsArray() == 0
        nodata = band.GetNoDataValue()
        if nodata is not None:
            invalid |= values == nodata
        # PostgreSQL binary float8[][]: dimensions, null flag, element OID,
        # row/column lengths and lower bounds, then length-prefixed values.
        digest = hashlib.sha256(struct.pack('!7i', 2, int(invalid.any()), 701,
                                           ds.RasterYSize, 1, ds.RasterXSize, 1))
        for value, missing in zip(values.flat, invalid.flat):
            digest.update(struct.pack('!i', -1) if missing else struct.pack('!id', 8, value))
        fingerprints[layer] = digest.hexdigest()
    args.output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(model, args.output / 'landslide_lr.joblib')
    shutil.copyfile(args.release / 'weights/feature_schema.json', args.output / 'feature_schema.json')
    shutil.copyfile(args.release / 'release.json', args.output / 'release.json')
    shutil.copyfile(args.gis_dir / 'study_area_4_provinces.geojson', args.output / 'aoi.geojson')
    (args.output / 'postgis_fingerprint.json').write_text(json.dumps({
        'model_sha256': release['files_sha256']['weights/model.joblib'],
        'gis': schema['gis'], 'pixel_sha256': fingerprints,
    }, indent=2) + '\n', encoding='utf-8')
    print('Packaged frozen LR and 12 checksum-verified PostGIS pixel fingerprints.')


if __name__ == '__main__':
    main()
