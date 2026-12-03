RASTER_SCHEMA = "raster_data"
RASTER_SRID = 32648
ANALYSIS_RADIUS_M = 5000
MIN_GIS_COVERAGE = 0.9
REGION_SCHEMA = "regional-fixed5km-v1"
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
