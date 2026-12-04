import os
from pathlib import Path


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    DATA_DIR = Path(
        os.environ.get("DATA_DIR", Path(__file__).resolve().parents[1] / "database")
    ).expanduser().resolve()
    DEBUG = os.environ.get("FLASK_DEBUG", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    TESTING = False
