import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    """A fresh empty SQLite database for one test. Nothing is imported from data/Dataset."""
    from database import db

    monkeypatch.setenv("PIRS_DB_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    monkeypatch.delenv("PIRS_ADMIN_PASSWORD_HASH", raising=False)
    monkeypatch.setattr(db, "_engine", None)
    db.init_db(seed=False)
    yield db
    if db._engine is not None:
        db._engine.dispose()
    db._engine = None


@pytest.fixture(autouse=True)
def no_language_model(monkeypatch):
    """Tests never load the large Sentence-BERT model (it is slow and not installed on GitHub's runners)."""
    monkeypatch.setenv("PIRS_USE_DENSE", "0")
