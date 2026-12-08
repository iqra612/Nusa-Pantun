"""Check that the app is ready to run, or ready to be put online.

Run:  python -m database.check_setup

It reads .env (and .streamlit/secrets.toml if you made one to try your online settings) and reports
what it finds. Nothing is changed. Passwords are never printed.
"""
import importlib.util
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import func, inspect, select
from sqlalchemy.engine import make_url

from . import auth, db
from .config import apply_secrets

ROOT = Path(__file__).resolve().parents[1]
OK, WARN, FAIL = "OK       ", "PERHATIAN", "MASALAH  "


def _load_settings() -> None:
    load_dotenv(ROOT / ".env")
    secrets = ROOT / ".streamlit" / "secrets.toml"
    if secrets.exists():
        import tomllib

        apply_secrets(tomllib.loads(secrets.read_text(encoding="utf-8")))


def _hide(text: str, url: str | None) -> str:
    """Remove the database password from a message."""
    if url:
        try:
            password = make_url(url).password
            if password:
                text = text.replace(password, "***")
        except Exception:
            pass
    return text


def run_checks() -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    url = db.normalise_db_url(os.getenv("PIRS_DB_URL"))

    if url is None:
        results.append((WARN, "Pangkalan data: fail SQLite di komputer ini (data/pirs.db). Sesuai untuk komputer anda. "
                              "Untuk aplikasi dalam talian, gunakan PostgreSQL (tetapkan PIRS_DB_URL)."))
    else:
        shown = make_url(url).render_as_string(hide_password=True)
        results.append((OK, f"Alamat pangkalan data: {shown}"))
        if make_url(url).get_backend_name() != "sqlite" and "sslmode" not in url and "ssl" not in url:
            results.append((WARN, "Alamat tiada sslmode. Kebanyakan pangkalan data dalam talian memerlukan "
                                  "'?sslmode=require' di hujung alamat."))

    try:
        engine = db.get_engine()
        with engine.connect() as con:
            con.execute(select(1))
        results.append((OK, "Sambungan ke pangkalan data berjaya."))
        tables = set(inspect(engine).get_table_names())
        if "pantun" in tables:
            with engine.connect() as con:
                count = con.execute(select(func.count()).select_from(db.pantun)).scalar() or 0
            results.append((OK if count else WARN, f"Pantun dalam pangkalan data: {count}."
                            + ("" if count else " Kosong: dataset akan diimport pada permulaan pertama.")))
        else:
            results.append((WARN, "Jadual belum dicipta. Aplikasi akan mencipta dan mengisinya pada permulaan pertama."))
    except Exception as exc:
        message = _hide(str(exc).splitlines()[0] if str(exc) else type(exc).__name__, url)
        results.append((FAIL, f"Tidak dapat bersambung ke pangkalan data: {type(exc).__name__}: {message[:200]}"))

    dataset = list(db.DATASET_DIR.glob("*")) if db.DATASET_DIR.is_dir() else []
    usable = [p for p in dataset if p.suffix.lower() in db.SUPPORTED_FORMATS and not p.name.startswith("~$")]
    results.append((OK if usable else FAIL, f"Fail dataset dalam {db.DATASET_DIR.relative_to(ROOT)}: {len(usable)}."
                    + ("" if usable else " Diperlukan untuk mengisi pangkalan data kali pertama.")))

    if auth.admin_configured():
        results.append((OK, "Akaun pentadbir sudah ditetapkan."))
    else:
        results.append((WARN, "Akaun pentadbir belum ditetapkan. Jalankan: python -m database.setup_admin "
                              "(atau dengan --print untuk aplikasi dalam talian)."))

    if os.getenv("PIRS_USE_DENSE", "1") == "0":
        results.append((WARN, "Model bahasa dimatikan (PIRS_USE_DENSE=0). Hanya padanan perkataan: ringan "
                              "(kira-kira 300 MB memori) tetapi carian kurang tepat."))
    elif importlib.util.find_spec("sentence_transformers") is None:
        results.append((WARN, "Model bahasa dihidupkan tetapi sentence-transformers tidak dipasang, jadi hanya padanan "
                              "perkataan digunakan."))
    else:
        results.append((OK, "Model bahasa dihidupkan. Ia memerlukan kira-kira 1.4 GB memori dan memuat turun model "
                            "(kira-kira 470 MB) pada permulaan pertama."))
    return results


def main() -> None:
    _load_settings()
    results = run_checks()
    for status, text in results:
        print(f"{status} {text}")
    problems = sum(status == FAIL for status, _ in results)
    print("\nSiap: tiada masalah." if not problems else f"\n{problems} masalah perlu dibetulkan.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
