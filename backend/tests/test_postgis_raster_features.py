import pytest

from app.core.feature_contract import NUMERIC_LAYERS, REGION_FEATURES
from app.services.postgis_raster_features import extract_region_features


@pytest.fixture(autouse=True)
def fixed_projection(monkeypatch):
    monkeypatch.setattr('app.services.postgis_raster_features.project_point', lambda *args: (350000, 2350000))


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def mappings(self):
        return self

    def all(self):
        return self.rows


class FakeDatabase:
    def __init__(self, rows, point_in_aoi=True):
        self.rows = rows
        self.point_in_aoi = point_in_aoi

    def scalar(self, query, parameters=None):
        return self.point_in_aoi

    def execute(self, query, parameters=None):
        return FakeResult(self.rows)


def test_extract_region_features_uses_common_mask_and_linear_p90():
    rows = []
    for cell in range(10):
        row = {layer: float(cell) for layer in NUMERIC_LAYERS}
        row.update(lithology=1, landcover=10)
        if cell == 9:
            row["landcover"] = None
        rows.append(row)

    result = extract_region_features(FakeDatabase(rows), 103.5, 21.5)

    assert result["prediction_status"] == "ok"
    assert result["aoi_cell_count"] == 10
    assert result["valid_cell_count"] == 9
    assert result["gis_coverage"] == 0.9
    assert len(result["features"]) == 47
    assert tuple(result["features"]) == REGION_FEATURES
    assert result["features"]["elevation_mean"] == 4
    assert result["features"]["elevation_p90"] == 7.2
    assert result["features"]["landcover_fraction_10"] == 1


def test_extract_region_features_withholds_vector_below_coverage_threshold():
    rows = []
    for cell in range(10):
        row = {layer: float(cell) for layer in NUMERIC_LAYERS}
        row.update(lithology=1, landcover=10)
        if cell == 9:
            row["landcover"] = None
        rows.append(row)

    result = extract_region_features(
        FakeDatabase(rows),
        103.5,
        21.5,
        minimum_coverage=0.91,
    )

    assert result["prediction_status"] == "insufficient_coverage"
    assert result["gis_coverage"] == 0.9
    assert result["features"] is None


def test_far_outside_aoi_does_not_invoke_utm_projection(monkeypatch):
    def unexpected(*args):
        pytest.fail('A point far outside the AOI must be rejected before UTM projection.')
    monkeypatch.setattr('app.services.postgis_raster_features.project_point', unexpected)
    result = extract_region_features(FakeDatabase([], point_in_aoi=False), 15, 0)
    assert result['prediction_status'] == 'outside_aoi'
    assert result['features'] is None
