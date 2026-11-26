import cv2
import numpy as np
import pytest
import sys
from pathlib import Path
import shutil
import tempfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app


@pytest.fixture
def app(request):
    root = Path(tempfile.mkdtemp(prefix="aa-")) / "a"
    request.addfinalizer(lambda: shutil.rmtree(root.parent, ignore_errors=True))
    return create_app({
        "TESTING": True,
        "DATA_ROOT": root,
        "DATASET_ROOT": root / "dataset",
        "ORIGINAL_ROOT": root / "dataset" / "original",
        "AUGMENTED_ROOT": root / "dataset" / "augmented",
        "DATABASE": root / "artifactaugment.sqlite3",
        "MAX_IMAGE_BYTES": 16 * 1024 * 1024,
    })


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def encoded_image():
    yy, xx = np.mgrid[0:180, 0:220]
    image = np.zeros((180, 220, 3), dtype=np.uint8)
    image[:, :, 0] = (xx * 1.1 + yy * .4).clip(0, 255).astype(np.uint8)
    image[:, :, 1] = (40 + yy * .75).clip(0, 255).astype(np.uint8)
    image[:, :, 2] = (225 - xx * .55).clip(0, 255).astype(np.uint8)
    cv2.ellipse(image, (112, 91), (42, 64), 0, 0, 360, (180, 130, 77), -1)
    ok, data = cv2.imencode(".png", image)
    assert ok
    return image, data.tobytes()
