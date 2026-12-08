from pathlib import Path

import pytest

from database import auth, check_setup, config, db
from database.setup_admin import secrets_text

ROOT = Path(__file__).resolve().parents[1]


# ---- secrets from the hosting service ---------------------------------------------------------
def test_secrets_are_copied_into_the_environment():
    env = {}
    applied = config.apply_secrets({"PIRS_DB_URL": "postgresql://u:p@h/d", "PIRS_USE_DENSE": 0,
                                    "PIRS_SUCCESS_PCT": 60, "UNRELATED": "x"}, env)
    assert env == {"PIRS_DB_URL": "postgresql://u:p@h/d", "PIRS_USE_DENSE": "0", "PIRS_SUCCESS_PCT": "60"}
    assert "UNRELATED" not in env and set(applied) == {"PIRS_DB_URL", "PIRS_USE_DENSE", "PIRS_SUCCESS_PCT"}


def test_existing_settings_are_never_overwritten():
    env = {"PIRS_DB_URL": "from-env"}
    config.apply_secrets({"PIRS_DB_URL": "from-secrets"}, env)
    assert env["PIRS_DB_URL"] == "from-env"


def test_empty_and_nested_secrets_are_ignored():
    env = {}
    config.apply_secrets({"PIRS_DB_URL": "  ", "PIRS_ADMIN_USER": {"nested": "x"}, "PIRS_USE_DENSE": ""}, env)
    assert env == {}


# ---- database address -------------------------------------------------------------------------
@pytest.mark.parametrize("given,expected", [
    ("postgres://u:p@h/d", "postgresql+psycopg2://u:p@h/d"),
    ("postgresql://u:p@h/d", "postgresql+psycopg2://u:p@h/d"),
    ("  postgresql://u:p@h/d?sslmode=require \n", "postgresql+psycopg2://u:p@h/d?sslmode=require"),
    ('"postgresql://u:p@h/d"', "postgresql+psycopg2://u:p@h/d"),
    ("postgresql+psycopg2://u:p@h/d", "postgresql+psycopg2://u:p@h/d"),
    ("postgresql+psycopg://u:p@h/d", "postgresql+psycopg://u:p@h/d"),
    ("sqlite:///x.db", "sqlite:///x.db"),
    ("", None), ("   ", None), (None, None),
])
def test_database_address_is_cleaned_up(given, expected):
    assert db.normalise_db_url(given) == expected


# ---- admin password for a host's Secrets panel ------------------------------------------------
def test_secrets_text_contains_a_working_hash_and_no_password():
    text = secrets_text("pemilik", "kata-laluan-uji")
    assert "kata-laluan-uji" not in text
    values = dict(line.split(" = ", 1) for line in text.strip().splitlines())
    assert values["PIRS_ADMIN_USER"] == "'pemilik'"
    assert auth.verify_password("kata-laluan-uji", values["PIRS_ADMIN_PASSWORD_HASH"].strip("'"))


def test_secrets_text_survives_toml_parsing():
    import tomllib

    parsed = tomllib.loads(secrets_text("pemilik", "kata-laluan-uji"))
    assert parsed["PIRS_ADMIN_PASSWORD_HASH"].startswith("pbkdf2$")


@pytest.mark.parametrize("name,password", [("", "kata-laluan-uji"), ("a'b", "kata-laluan-uji"), ("ok", "pendek")])
def test_secrets_text_rejects_bad_input(name, password):
    with pytest.raises(ValueError):
        secrets_text(name, password)


# ---- the check command ------------------------------------------------------------------------
def _statuses(results):
    return {text.split(":")[0]: status.strip() for status, text in results}


def test_check_on_a_working_local_setup(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("x" * 10))
    results = check_setup.run_checks()
    assert not [r for r in results if r[0] == check_setup.FAIL]
    assert any("Sambungan" in text and status == check_setup.OK for status, text in results)
    assert any("pentadbir sudah" in text for _, text in results)


def test_check_reports_a_bad_database_without_leaking_the_password(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_DB_URL", "postgresql://pirs:SuperSecret99@127.0.0.1:1/pirs?sslmode=require")
    monkeypatch.setattr(db, "_engine", None)
    results = check_setup.run_checks()
    failed = [text for status, text in results if status == check_setup.FAIL]
    assert any("Tidak dapat bersambung" in t for t in failed)
    assert "SuperSecret99" not in " ".join(text for _, text in results)


def test_check_warns_when_a_hosted_address_has_no_ssl(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_DB_URL", "postgresql://pirs:pw@127.0.0.1:1/pirs")
    monkeypatch.setattr(db, "_engine", None)
    assert any("sslmode" in text for _, text in check_setup.run_checks())


# ---- the lite requirements file must not drift ------------------------------------------------
def _pins(name):
    return [l for l in (ROOT / name).read_text().splitlines() if l.strip() and not l.startswith("#")]


def test_lite_requirements_are_the_full_list_minus_the_language_model():
    full, lite = _pins("requirements.txt"), _pins("requirements-lite.txt")
    assert [l for l in full if not l.startswith("sentence-transformers")] == lite


def test_real_secrets_file_is_ignored_by_git():
    assert ".streamlit/secrets.toml" in (ROOT / ".gitignore").read_text()
