"""Reader accounts, tested through the real pages."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from database import auth

PAGES = Path(__file__).resolve().parents[1] / "pages"


def page(name):
    return AppTest.from_file(str(PAGES / name), default_timeout=120)


@pytest.fixture()
def library(temp_db, monkeypatch):
    """A small database with 6 pantun, the engine reset before and after."""
    from ui import state as S

    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    ids = [temp_db.add_pantun({
        "tajuk": f"Pantun {i}", "tema": "budi", "era": "Tradisional", "sumber": "ujian",
        "pembayang": f"Burung terbang nombor {i}, / Hinggap di dahan {i};",
        "maksud": f"Budi baik dikenang {i}, / Jasa sahabat ternilai {i}."}, verified=True) for i in range(6)]
    S.get_engine.clear()
    yield temp_db, ids
    S.get_engine.clear()


def fill_and_submit(at, **values):
    labels = {t.label: t for t in at.text_input}
    for label, value in values.items():
        labels[label].set_value(value)
    at.button[0].click().run()
    return at


def test_register_signs_the_reader_in(temp_db):
    at = fill_and_submit(page("register.py").run(), **{
        "Nama pengguna": "Siti_99", "Kata laluan": "password123", "Sahkan kata laluan": "password123"})
    assert not at.exception
    assert at.session_state["reader"]["username"] == "siti_99"
    assert temp_db.get_reader("siti_99") is not None
    assert "siti_99" in at.session_state["flash"]


def test_register_shows_clear_errors(temp_db):
    at = fill_and_submit(page("register.py").run(), **{
        "Nama pengguna": "ab", "Kata laluan": "password123", "Sahkan kata laluan": "password123"})
    assert "3 hingga 30" in at.error[0].value
    at = fill_and_submit(page("register.py").run(), **{
        "Nama pengguna": "siti_99", "Kata laluan": "password123", "Sahkan kata laluan": "different123"})
    assert "tidak sama" in at.error[0].value
    assert temp_db.get_reader("siti_99") is None


def test_login_wrong_then_right(temp_db):
    auth.register_reader("siti_99", "password123")
    at = fill_and_submit(page("login.py").run(), **{"Nama pengguna": "siti_99", "Kata laluan": "nope-nope-1"})
    assert "tidak betul" in at.error[0].value and "reader" not in at.session_state
    at = fill_and_submit(page("login.py").run(), **{"Nama pengguna": "SITI_99", "Kata laluan": "password123"})
    assert at.session_state["reader"]["username"] == "siti_99"


def test_login_locks_after_five_failures(temp_db):
    auth.register_reader("siti_99", "password123")
    at = page("login.py").run()
    for _ in range(5):
        at = fill_and_submit(at, **{"Nama pengguna": "siti_99", "Kata laluan": "wrong-pass-1"})
    at.run()
    assert "Terlalu banyak" in at.error[0].value


def test_saving_while_signed_in_is_stored_in_the_database(library):
    db, ids = library
    reader = auth.register_reader("siti_99", "password123")
    at = page("collection.py")
    at.session_state["reader"] = reader
    at.run()
    [b for b in at.button if b.label == "Simpan"][0].click().run()
    assert db.reader_saved_ids(reader["id"]) == at.session_state["saved"] and len(at.session_state["saved"]) == 1
    [b for b in at.button if b.label == "Buang dari simpanan"][0].click().run()
    assert db.reader_saved_ids(reader["id"]) == []


def test_saved_list_comes_back_in_a_brand_new_session(library):
    db, ids = library
    reader = auth.register_reader("siti_99", "password123")
    db.reader_add_saved(reader["id"], ids[1])
    db.reader_add_saved(reader["id"], ids[4])
    login = fill_and_submit(page("login.py").run(), **{"Nama pengguna": "siti_99", "Kata laluan": "password123"})
    assert login.session_state["saved"] == [ids[1], ids[4]]

    saved = page("saved.py")
    saved.session_state["reader"] = login.session_state["reader"]
    saved.session_state["saved"] = login.session_state["saved"]
    saved.run()
    assert not saved.exception
    assert any(c.value == "2 pantun" for c in saved.caption)


def test_guest_saves_are_moved_into_the_account_at_login(library):
    db, ids = library
    reader = auth.register_reader("siti_99", "password123")
    db.reader_add_saved(reader["id"], ids[0])
    at = page("login.py")
    at.session_state["saved"] = [ids[3], ids[0]]  # saved as a guest; ids[0] is already in the account
    at.run()
    fill_and_submit(at, **{"Nama pengguna": "siti_99", "Kata laluan": "password123"})
    assert at.session_state["saved"] == [ids[0], ids[3]]
    assert db.reader_saved_ids(reader["id"]) == [ids[0], ids[3]]
    assert "1 pantun" in at.session_state["flash"]


def test_two_readers_do_not_see_each_others_saves(library):
    db, ids = library
    a = auth.register_reader("aini_1", "password123")
    b = auth.register_reader("budi_2", "password123")
    db.reader_add_saved(a["id"], ids[0])
    login_b = fill_and_submit(page("login.py").run(), **{"Nama pengguna": "budi_2", "Kata laluan": "password123"})
    assert login_b.session_state["saved"] == []
    assert db.reader_saved_ids(b["id"]) == []


def test_logout_clears_the_session(library):
    db, ids = library
    reader = auth.register_reader("siti_99", "password123")
    at = page("account.py")
    at.session_state["reader"] = reader
    at.session_state["saved"] = [ids[0]]
    at.session_state["query"] = "rindu"
    at.run()
    [b for b in at.button if b.label == "Log keluar"][0].click().run()
    assert "reader" not in at.session_state and "saved" not in at.session_state and "query" not in at.session_state


def test_account_page_for_a_guest_does_not_crash(temp_db):
    at = page("account.py").run()
    assert not at.exception and at.info


def test_delete_account_needs_the_password(library):
    db, ids = library
    reader = auth.register_reader("siti_99", "password123")
    db.reader_add_saved(reader["id"], ids[0])
    at = page("account.py")
    at.session_state["reader"] = reader
    at.run()
    at.text_input(key="delete_pw").set_value("wrong-pass-1")
    [b for b in at.button if b.label == "Padam akaun saya"][0].click().run()
    assert db.get_reader("siti_99") is not None
    at.text_input(key="delete_pw").set_value("password123")
    [b for b in at.button if b.label == "Padam akaun saya"][0].click().run()
    assert db.get_reader("siti_99") is None and db.reader_saved_ids(reader["id"]) == []


def test_a_reader_cannot_use_the_admin_page(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("owner-password-1"))
    auth.register_reader("siti_99", "password123")
    at = page("admin.py").run()
    fill_and_submit(at, **{"Nama pengguna": "siti_99", "Kata laluan": "password123"})
    assert "user" not in at.session_state or not at.session_state["user"]
