from pathlib import Path

from streamlit.testing.v1 import AppTest

from database import auth

PAGE = str(Path(__file__).resolve().parents[1] / "pages" / "admin.py")


def _run(user=None):
    at = AppTest.from_file(PAGE, default_timeout=60)
    if user:
        at.session_state["user"] = user
    return at.run()


def _tab_labels(at):
    return [t.label for t in at.tabs]


def test_not_configured_shows_setup_message(temp_db):
    at = _run()
    assert not at.exception
    assert "belum ditetapkan" in at.warning[0].value


def test_login_form_when_configured(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("correct-horse"))
    at = _run()
    assert not at.exception
    assert [t.label for t in at.text_input] == ["Nama pengguna", "Kata laluan"]


def test_wrong_password_is_rejected_and_not_logged(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_USER", "boss")
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("correct-horse"))
    at = _run()
    at.text_input[0].set_value("boss")
    at.text_input[1].set_value("wrong")
    at.button[0].click().run()
    assert at.error and "tidak betul" in at.error[0].value
    assert "user" not in at.session_state or not at.session_state["user"]
    assert len(temp_db.recent_audit()) == 0


def test_correct_login_is_audited(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_USER", "boss")
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("correct-horse"))
    at = _run()
    at.text_input[0].set_value("boss")
    at.text_input[1].set_value("correct-horse")
    at.button[0].click().run()
    assert not at.exception
    assert at.session_state["user"] == {"username": "boss", "role": "admin"}
    assert list(temp_db.recent_audit()["action"]) == ["login"]


def test_uploader_sees_only_the_add_tab(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("x" * 10))
    at = _run({"username": "u", "role": "pemuat_naik"})
    assert not at.exception
    assert _tab_labels(at) == ["Tambah pantun"]


def test_curator_tabs(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("x" * 10))
    at = _run({"username": "k", "role": "kurator"})
    assert not at.exception
    assert _tab_labels(at) == ["Urus data", "Cadangan tema", "Penggunaan"]


def test_admin_sees_all_tabs(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("x" * 10))
    at = _run({"username": "a", "role": "admin"})
    assert not at.exception
    assert _tab_labels(at) == ["Tambah pantun", "Urus data", "Cadangan tema", "Prestasi", "Penggunaan", "Pengguna", "Log audit"]
