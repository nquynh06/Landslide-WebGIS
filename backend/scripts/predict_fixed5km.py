"""Run trusted fixed5km_v1 inference using a PostGIS-derived feature vector."""

import argparse
import json
import math
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.core.feature_contract import (  # noqa: E402
    ANALYSIS_RADIUS_M,
    REGION_FEATURES,
    REGION_SCHEMA,
    RASTER_SCHEMA,
    STORAGE_BACKEND,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--features-json", required=True)
    parser.add_argument("--gis-coverage", required=True, type=float)
    args = parser.parse_args()

    import joblib
    import pandas as pd
    import sklearn

    bundle = joblib.load(args.model)
    if not isinstance(bundle, dict):
        raise ValueError("The configured model bundle has an invalid format.")
    provenance = bundle.get("provenance", {})
    if (
        bundle.get("schema") != REGION_SCHEMA
        or bundle.get("sklearn_version") != sklearn.__version__
        or bundle.get("features") != list(REGION_FEATURES)
        or provenance.get("analysis_radius_m") != ANALYSIS_RADIUS_M
        or provenance.get("storage_backend") != STORAGE_BACKEND
        or provenance.get("raster_schema") != RASTER_SCHEMA
    ):
        raise ValueError("The configured model is not a compatible PostGIS fixed5km_v1 bundle.")

    features = json.loads(args.features_json)
    if not isinstance(features, dict) or tuple(features) != REGION_FEATURES:
        raise ValueError("The PostGIS feature vector does not match the model feature contract.")
    if any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in features.values()):
        raise ValueError("The PostGIS feature vector contains a non-finite value.")
    minimum_coverage = provenance.get("min_coverage")
    if (
        not isinstance(minimum_coverage, (int, float))
        or not math.isfinite(minimum_coverage)
        or not 0 < minimum_coverage <= 1
        or args.gis_coverage < minimum_coverage
    ):
        raise ValueError("The PostGIS feature coverage does not meet the model requirement.")

    score = float(
        bundle["pipeline"].predict_proba(
            pd.DataFrame([features], columns=REGION_FEATURES)
        )[0, 1]
    )
    threshold = float(bundle["threshold"])
    if (
        not math.isfinite(score)
        or not 0 <= score <= 1
        or not math.isfinite(threshold)
        or not 0 <= threshold <= 1
    ):
        raise ValueError("The model returned an invalid score or threshold.")

    print(json.dumps({
        "prediction_status": "ok",
        "score": score,
        "predicted_label": int(score >= threshold),
        "gis_coverage": args.gis_coverage,
    }, allow_nan=False))


if __name__ == "__main__":
    main()
