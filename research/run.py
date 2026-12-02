"""Local entry point; QGIS supplies GDAL/numpy, .deps supplies isolated ML packages."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / '.deps')]

if __name__ == '__main__':
    if sys.argv[1:2] == ['test']:
        import pytest
        raise SystemExit(pytest.main([str(ROOT / 'tests'), *sys.argv[2:]]))
    from landslide_research.cli import main
    main()
