"""Application paths and safe upload limits."""
from pathlib import Path
import os


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_ROOT = Path(os.environ.get("ARTIFACTAUGMENT_HOME", PROJECT_ROOT)).resolve()


class Config:
    SECRET_KEY = os.environ.get("ARTIFACTAUGMENT_SECRET", "local-artifactaugment-development-key")
    MAX_CONTENT_LENGTH = 140 * 1024 * 1024
    DATA_ROOT = DATA_ROOT
    DATASET_ROOT = DATA_ROOT / "dataset"
    ORIGINAL_ROOT = DATASET_ROOT / "original"
    AUGMENTED_ROOT = DATASET_ROOT / "augmented"
    DATABASE = DATA_ROOT / "artifactaugment.sqlite3"
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
    MAX_IMAGE_BYTES = 16 * 1024 * 1024
    MAX_BATCH_FILES = 24

