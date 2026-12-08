import pytest
from dotenv import dotenv_values

from database import auth


def test_setup_creates_a_env_file_the_app_can_log_in_with(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    auth.setup_owner("pemilik", "kata-laluan-uji", env)
    values = dotenv_values(env)
    assert values["PIRS_ADMIN_USER"] == "pemilik"
    assert values["PIRS_ADMIN_PASSWORD_HASH"].startswith("pbkdf2$")      # the $ signs survived
    monkeypatch.setenv("PIRS_ADMIN_USER", values["PIRS_ADMIN_USER"])
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", values["PIRS_ADMIN_PASSWORD_HASH"])
    assert auth.check_admin("pemilik", "kata-laluan-uji")
    assert not auth.check_admin("pemilik", "salah-salah")


def test_setup_keeps_other_settings_and_replaces_old_values(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# my notes\nPIRS_USE_DENSE=0\nPIRS_ADMIN_USER=lama\nPIRS_DB_URL=sqlite:///x.db\n", encoding="utf-8")
    auth.setup_owner("baru", "kata-laluan-uji", env)
    text = env.read_text(encoding="utf-8")
    assert "# my notes" in text and "PIRS_USE_DENSE=0" in text and "PIRS_DB_URL=sqlite:///x.db" in text
    assert text.count("PIRS_ADMIN_USER") == 1 and dotenv_values(env)["PIRS_ADMIN_USER"] == "baru"


def test_running_setup_twice_changes_the_password(tmp_path):
    env = tmp_path / ".env"
    auth.setup_owner("pemilik", "kata-laluan-satu", env)
    auth.setup_owner("pemilik", "kata-laluan-dua", env)
    h = dotenv_values(env)["PIRS_ADMIN_PASSWORD_HASH"]
    assert auth.verify_password("kata-laluan-dua", h) and not auth.verify_password("kata-laluan-satu", h)


@pytest.mark.parametrize("name,password", [("", "kata-laluan-uji"), ("a'b", "kata-laluan-uji"),
                                          ("a=b", "kata-laluan-uji"), ("pemilik", "pendek")])
def test_bad_input_changes_nothing(tmp_path, name, password):
    env = tmp_path / ".env"
    with pytest.raises(ValueError):
        auth.setup_owner(name, password, env)
    assert not env.exists()
