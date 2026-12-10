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
    """Menu entries of the section picker, without the overview that everyone gets."""
    pills = [g for g in at.button_group if g.key == "admin_section"][0]
    return [o for o in pills.options if o != "Ringkasan"]


def test_not_configured_shows_setup_message(temp_db):
    at = _run()
    assert not at.exception
    assert "belum dicipta" in at.warning[0].value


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


def test_a_section_the_role_may_not_open_is_ignored(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("x" * 10))
    at = AppTest.from_file(PAGE, default_timeout=60)
    at.session_state["user"] = {"username": "u", "role": "pemuat_naik"}
    at.session_state["admin_section"] = "users"
    at.run()
    assert not at.exception
    assert at.session_state["admin_section"] == "ringkasan"
    assert not at.dataframe


def test_every_section_renders_for_the_admin(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("x" * 10))
    for key in ["ringkasan", "add", "manage", "tag", "perf", "use", "users", "audit"]:
        at = AppTest.from_file(PAGE, default_timeout=90)
        at.session_state["user"] = {"username": "a", "role": "admin"}
        at.session_state["admin_section"] = key
        at.run()
        assert not at.exception, key


def test_dashboard_helpers():
    from datetime import date, datetime

    from ui import admin_dash as D

    assert D.greeting(datetime(2026, 1, 1, 8)) == "Selamat pagi"
    assert D.greeting(datetime(2026, 1, 1, 16)) == "Selamat petang"
    assert D.greeting(datetime(2026, 1, 1, 22)) == "Selamat malam"
    assert D.short_date(date(2026, 12, 10)) == "Khamis, 10 Dis 2026"
    assert D.initials("iqra_izz") == "II" and D.initials("") == "?"
    assert D.sections_for("pemuat_naik") == ["ringkasan", "add"]
    assert "audit" in D.sections_for("admin") and "audit" not in D.sections_for("kurator")
    assert "http" not in D.CSS and "@import" not in D.CSS
    assert "pg-banner" not in D.CSS and "--cta" not in D.CSS


def test_dashboard_html_escapes_user_text():
    import pandas as pd

    from ui import admin_dash as D

    log = pd.DataFrame({"query": ["<script>alert(1)</script>"], "n_results": [3], "top_pct": [80.0]})
    assert "<script>" not in D.searches_html(log, 50)
    html = D.queue_html([{"id": 1, "tajuk": "<b>x</b>", "pembayang": "a", "maksud": "b", "verified": False}], 1)
    assert "<b>x</b>" not in html
