"""A Windows Git checkout must not change checksum-verified release bytes."""
from pathlib import Path
import shutil
import subprocess

import pytest

from app.core.config import settings
from app.services.model_provenance import model_artifacts


@pytest.mark.skipif(shutil.which("git") is None, reason="Git is needed to reproduce checkout conversion")
def test_autocrlf_checkout_preserves_frozen_release(tmp_path, monkeypatch):
    project = Path(__file__).resolve().parents[2]
    repository = tmp_path / "checkout"
    model_dir = repository / "backend/models"
    model_dir.mkdir(parents=True)
    paths = [f"backend/models/{name}" for name in (
        "landslide_lr.joblib", "release.json", "feature_schema.json", "postgis_fingerprint.json", "aoi.geojson",
    )]
    paths.append("research/final/code/cmorph_rainfall.py")
    expected = {}
    for name in paths:
        expected[name] = (project / name).read_bytes()
        target = repository / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(expected[name])
    attributes = project / ".gitattributes"
    (repository / ".gitattributes").write_bytes(attributes.read_bytes() if attributes.exists() else b"")

    def git(*args):
        subprocess.run(["git", *args], cwd=repository, check=True, capture_output=True)

    git("init")
    git("config", "core.autocrlf", "true")
    git("add", ".gitattributes", *paths)
    for name in paths:
        (repository / name).unlink()
    git("checkout-index", "--all", "--force")
    monkeypatch.setattr(settings, "research_model_path", str(model_dir / "landslide_lr.joblib"))
    model_artifacts()
    for name, original in expected.items():
        assert (repository / name).read_bytes() == original, f"Git changed frozen bytes: {name}"


def test_frozen_research_files_still_match_release_checksums():
    import hashlib
    import json
    root = Path(__file__).resolve().parents[2] / "research/final"
    release = json.loads((root / "release.json").read_text(encoding="utf-8"))
    for name, expected in release["files_sha256"].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
