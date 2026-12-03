"""Single feature contract for extraction, training and backend inference."""
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

RASTERS = {
    'elevation': 'dem_4provinces_utm48_250m.tif',
    'slope': 'slope_4provinces_utm48_250m.tif',
    'distance_roads': 'distance_roads_250m_corrected.tif',
    'distance_rivers': 'distance_rivers_250m_corrected.tif',
    'clay': 'SoilGrids_clay_15-30cm_utm48_250m_v3.tif',
    'sand': 'SoilGrids_sand_15-30cm_utm48_250m.tif',
    'silt': 'SoilGrids_silt_15-30cm_utm48_250m.tif',
    'soc': 'SoilGrids_soc_15-30cm_utm48_250m.tif',
    'bdod': 'SoilGrids_bdod_15-30cm_utm48_250m.tif',
    'cfvo': 'SoilGrids_cfvo_15-30cm_utm48_250m.tif',
    'lithology': 'GLiM_4provinces_utm48_250m.tif',
    'landcover': 'worldcover_4provinces_utm48_250m.tif',
}
NUMERIC = list(RASTERS)[:10]
CATEGORICAL = ['lithology', 'landcover']
FEATURES = NUMERIC + CATEGORICAL
CATEGORIES = {'lithology': list(range(1, 21)), 'landcover': [10, 30, 40, 50, 60, 80, 90]}
SCHEMA_VERSION = 1


def make_preprocessor():
    # Fixed GIS dictionaries do not use labels. Observed categories are checked separately.
    numeric = Pipeline([('impute', SimpleImputer(strategy='median', keep_empty_features=True)),
                        ('scale', StandardScaler())])
    return ColumnTransformer([
        ('numeric', numeric, NUMERIC),
        ('categorical', OneHotEncoder(categories=[CATEGORIES[c] for c in CATEGORICAL],
                                      drop=None, handle_unknown='error', sparse_output=False), CATEGORICAL),
    ], verbose_feature_names_out=False)
