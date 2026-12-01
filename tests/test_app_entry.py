from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _seed(db):
    for i in range(6):
        db.add_pantun({"tajuk": f"P{i}", "tema": "budi", "era": "Tradisional", "sumber": "ujian",
                       "pembayang": f"Burung terbang {i}, / Hinggap di dahan {i};",
                       "maksud": f"Budi baik {i}, / Jasa sahabat {i}."}, verified=True)


def test_sidebar_shows_saved_count_and_version(temp_db, monkeypatch):
    from ui import state as S

    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    _seed(temp_db)
    S.get_engine.clear()
    try:
        at = AppTest.from_file(APP, default_timeout=120)
        at.session_state["saved"] = [1, 2]
        at.run()
        assert not at.exception
        text = " ".join(c.value for c in at.sidebar.caption)
        assert "Disimpan: 2 pantun" in text and "Versi:" in text
    finally:
        S.get_engine.clear()


def test_app_version_is_text():
    from ui.state import app_version

    assert isinstance(app_version(), str) and app_version()
