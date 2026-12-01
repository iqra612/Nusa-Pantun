from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
COLLECTION = str(ROOT / "pages" / "collection.py")
SAVED = str(ROOT / "pages" / "saved.py")


def _seed(db, n=12):
    for i in range(n):
        db.add_pantun({
            "tajuk": f"Pantun {i}",
            "pembayang": f"Burung terbang tinggi nombor {i}, / Hinggap di dahan kayu {i};",
            "maksud": f"Budi baik dikenang selalu {i}, / Jasa sahabat tiada ternilai {i}.",
            "tema": "budi", "era": "Tradisional", "sumber": "ujian",
        }, verified=True)


def test_pantun_saved_in_koleksi_appears_in_simpanan(temp_db, monkeypatch):
    from ui import state as S

    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    _seed(temp_db)
    S.get_engine.clear()
    try:
        at = AppTest.from_file(COLLECTION, default_timeout=120).run()
        assert not at.exception
        save_buttons = [b for b in at.button if b.label == "Simpan"]
        assert save_buttons, "Koleksi shows no Simpan buttons"
        save_buttons[0].click().run()
        saved = at.session_state["saved"]
        assert len(saved) == 1 and isinstance(saved[0], int)

        page = AppTest.from_file(SAVED, default_timeout=120)
        page.session_state["saved"] = saved
        page.run()
        assert not page.exception
        assert page.caption[0].value == "1 pantun"
    finally:
        S.get_engine.clear()


def test_koleksi_count_matches_the_database(temp_db, monkeypatch):
    from ui import state as S

    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    _seed(temp_db, 12)
    S.get_engine.clear()
    try:
        at = AppTest.from_file(COLLECTION, default_timeout=120).run()
        assert not at.exception
        assert any("12 daripada 12 pantun" in c.value for c in at.caption)
    finally:
        S.get_engine.clear()
