"""Build display-only quantized-mesh tiles using GDAL and the pinned CTB image."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


CTB_IMAGE = "ghcr.io/tum-gis/ctb-quantized-mesh@sha256:a92959a12402dd9929a7969b791d1765e2c61e8bf1bb28a1a90b079e1c6cc953"


def build(dem: Path, output: Path, max_zoom: int, docker: str = "docker") -> dict:
    from osgeo import gdal

    gdal.UseExceptions()
    dem = dem.resolve(strict=True)
    output = output.resolve()
    if output.exists():
        raise ValueError(f"Output already exists; choose a new directory: {output}")
    if not 1 <= max_zoom <= 14:
        raise ValueError("max_zoom must be between 1 and 14.")
    subprocess.run([docker, "info", "--format", "{{.OSType}}"], check=True)
    source_hash = hashlib.sha256(dem.read_bytes()).hexdigest()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".build-terrain-", dir=output.parent) as temporary:
        work = Path(temporary).resolve()
        source = gdal.Open(str(dem), gdal.GA_ReadOnly)
        if source.RasterCount != 1 or source.GetSpatialRef() is None:
            raise ValueError("DEM must have one elevation band and a declared CRS.")
        source_size = [source.RasterXSize, source.RasterYSize]
        # This derived copy is for rendering only; never update the model raster.
        prepared = gdal.Warp(
            str(work / "dem-wgs84.tif"), source, dstSRS="EPSG:4326",
            resampleAlg="bilinear", dstNodata=-9999, outputType=gdal.GDT_Float32,
            creationOptions=["TILED=YES"],
        )
        source = None
        band = prepared.GetRasterBand(1)
        filled_pixels = int((band.GetMaskBand().ReadAsArray() == 0).sum())
        # CTB cannot consume NoData. Fill the display copy, including outside the AOI.
        gdal.FillNodata(band, None, max(prepared.RasterXSize, prepared.RasterYSize), 0)
        if not band.GetMaskBand().ReadAsArray().all():
            raise ValueError("DEM still contains NoData after preparing the display copy.")
        band.DeleteNoDataValue()
        prepared.FlushCache()
        band = None
        prepared = None
        staging = work / "tiles"
        staging.mkdir()
        base = [
            docker, "run", "--rm", "--network", "none", "--cpus", "2", "--memory", "1g",
            "--mount", f"type=bind,source={work},target=/data",
            "-e", "GDAL_CACHEMAX=128", CTB_IMAGE, "ctb-tile",
            "-f", "Mesh", "-C", "-N", "-c", "2", "-s", str(max_zoom), "-e", "0",
            "-r", "bilinear", "-o", "/data/tiles",
        ]
        subprocess.run([*base, "/data/dem-wgs84.tif"], check=True)
        subprocess.run([*base, "-l", "/data/dem-wgs84.tif"], check=True)
        metadata = json.loads((staging / "layer.json").read_text(encoding="utf-8"))
        if metadata.get("format") != "quantized-mesh-1.0":
            raise ValueError("Generator did not produce quantized-mesh metadata.")
        for x in (0, 1):
            if not (staging / f"0/{x}/0.terrain").is_file():
                raise ValueError("Generator did not produce both Cesium root tiles.")
        tiles = list(staging.rglob("*.terrain"))
        if hashlib.sha256(dem.read_bytes()).hexdigest() != source_hash:
            raise ValueError("Source DEM changed while building terrain.")
        report = {
            "source": str(dem), "source_sha256": source_hash, "source_unchanged": True,
            "source_size": source_size, "format": metadata["format"], "max_zoom": max_zoom,
            "display_nodata_pixels_filled": filled_pixels,
            "tile_count": len(tiles), "tile_bytes": sum(tile.stat().st_size for tile in tiles),
            "ctb_image": CTB_IMAGE,
        }
        (staging / "build-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        if not staging.resolve().is_relative_to(work) or output.exists():
            raise ValueError("Output changed while building; refusing to overwrite it.")
        staging.rename(output)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dem", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="New tileset directory, e.g. data/terrain/dem")
    parser.add_argument("--max-zoom", type=int, default=11)
    parser.add_argument("--docker", default="docker", help="Docker executable when not on PATH")
    args = parser.parse_args()
    try:
        report = build(args.dem, args.output, args.max_zoom, args.docker)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Terrain build failed: {error}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
