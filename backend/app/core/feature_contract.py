RASTER_SCHEMA = "raster_data"
RASTER_SRID = 32648
ANALYSIS_RADIUS_M = 3500
MIN_GIS_COVERAGE = 0.9
REGION_SCHEMA = "regional-cmorph-v1"
STORAGE_BACKEND = "postgis"

NUMERIC_LAYERS = (
    "elevation",
    "slope",
    "distance_roads",
    "distance_rivers",
    "clay",
    "sand",
    "silt",
    "soc",
    "bdod",
    "cfvo",
)
CATEGORICAL_LAYERS = {
    "lithology": tuple(range(1, 21)),
    "landcover": (10, 30, 40, 50, 60, 80, 90),
}
RASTER_LAYERS = (*NUMERIC_LAYERS, *CATEGORICAL_LAYERS)
REGION_FEATURES = tuple(
    f"{layer}_{statistic}"
    for layer in NUMERIC_LAYERS
    for statistic in ("mean", "p90")
) + tuple(
    f"{layer}_fraction_{code}"
    for layer, codes in CATEGORICAL_LAYERS.items()
    for code in codes
)
MODEL_FEATURES = (*REGION_FEATURES, 'rain_24h_mm')
PREDICTION_SCOPE = 'susceptibility_with_input_rainfall'
RASTER_FILES = dict(zip(RASTER_LAYERS, (
    'dem_4provinces_utm48_250m.tif', 'slope_4provinces_utm48_250m.tif',
    'distance_roads_250m_corrected.tif', 'distance_rivers_250m_corrected.tif',
    'SoilGrids_clay_15-30cm_utm48_250m_v3.tif', 'SoilGrids_sand_15-30cm_utm48_250m.tif',
    'SoilGrids_silt_15-30cm_utm48_250m.tif', 'SoilGrids_soc_15-30cm_utm48_250m.tif',
    'SoilGrids_bdod_15-30cm_utm48_250m.tif', 'SoilGrids_cfvo_15-30cm_utm48_250m.tif',
    'GLiM_4provinces_utm48_250m.tif', 'worldcover_4provinces_utm48_250m.tif',
)))
