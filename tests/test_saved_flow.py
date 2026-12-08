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


def _seed_mixed(db):
    rows = [("Zaitun", "budi", "Tradisional"), ("Anggur", "cinta", "Kontemporari"), ("Mangga", "budi", "Kontemporari")]
    ids = []
    for i, (tajuk, tema, era) in enumerate(rows):
        ids.append(db.add_pantun({
            "tajuk": tajuk, "tema": tema, "era": era, "sumber": "ujian",
            "pembayang": f"Burung terbang nombor {i}, / Hinggap di dahan {i};",
            "maksud": f"Hati senang {tajuk}, / Budi bahasa {i}.",
        }, verified=True))
    return ids


def _saved_page(ids):
    page = AppTest.from_file(SAVED, default_timeout=120)
    page.session_state["saved"] = list(ids)
    return page.run()


def _titles(page):
    return [m.value for m in page.markdown if 'class="ptitle"' in m.value]


def test_simpanan_filters_and_sorting(temp_db, monkeypatch):
    from ui import state as S

    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    ids = _seed_mixed(temp_db)
    S.get_engine.clear()
    try:
        page = _saved_page(ids)
        assert not page.exception
        assert page.caption[0].value == "3 pantun"
        by_name = {s.label: s for s in page.selectbox}
        by_name["Tema"].set_value("budi")
        page.run()
        assert page.caption[0].value == "2 pantun daripada 3 yang disimpan"
        by_name = {s.label: s for s in page.selectbox}
        by_name["Era"].set_value("Kontemporari")
        page.run()
        assert page.caption[0].value == "1 pantun daripada 3 yang disimpan"
    finally:
        S.get_engine.clear()


def test_simpanan_title_sort_and_newest_first(temp_db, monkeypatch):
    from ui import state as S

    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    ids = _seed_mixed(temp_db)  # saved in this order: Zaitun, Anggur, Mangga
    S.get_engine.clear()
    try:
        page = _saved_page(ids)
        assert [t.split(">")[1].split("<")[0] for t in _titles(page)] == ["Mangga", "Anggur", "Zaitun"]
        {s.label: s for s in page.selectbox}["Susunan"].set_value("Tajuk A-Z")
        page.run()
        assert [t.split(">")[1].split("<")[0] for t in _titles(page)] == ["Anggur", "Mangga", "Zaitun"]
    finally:
        S.get_engine.clear()


def test_parse_saved_csv_keeps_valid_ids_only():
    from ui.state import parse_saved_csv

    data = b"id,tajuk\n5,a\n9,b\n5,dup\nx,bad\n7,c\n"
    assert parse_saved_csv(data, {5, 7}) == ([5, 7], 3)


def test_parse_saved_csv_rejects_wrong_files():
    import pytest

    from ui.state import parse_saved_csv

    with pytest.raises(ValueError):
        parse_saved_csv(b"tajuk,tema\na,b\n", {1})
    with pytest.raises(ValueError):
        parse_saved_csv(b"", {1})
