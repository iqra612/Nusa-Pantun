import pandas as pd

from database import auth


def _add(db, pembayang, maksud, tema="", sumber=""):
    return db.add_pantun({"pembayang": pembayang, "maksud": maksud, "tema": tema, "sumber": sumber}, verified=True)


def _duplicate_pair(db):
    a = _add(db, "Baik-baik bertanam ubi,\nBiar rapat jangan jarang;", "Baik budi, jangan lupa.",
             "Pantun Budi", "Pantun Serbaneka, hlm. 102")
    b = _add(db, "Baik-baik bertanam ubi, Biar rapat jangan jarang!", "baik budi jangan lupa",
             "Pantun Peribahasa, Pantun Budi", "Sekalung Budi")
    other = _add(db, "Lain sama sekali,", "Bukan salinan.", "Nasihat", "X")
    return a, b, other


def test_plan_keeps_the_oldest_and_merges_theme_and_source(temp_db):
    a, b, other = _duplicate_pair(temp_db)
    plans = temp_db.plan_duplicate_merges(temp_db.load_pantun(False))
    assert len(plans) == 1
    plan = plans[0]
    assert plan["keep"] == a and plan["remove"] == [b]
    assert plan["tema"] == "Pantun Budi,Pantun Peribahasa"      # no repeated theme
    assert plan["sumber"] == "Pantun Serbaneka, hlm. 102 | Sekalung Budi"


def test_merge_removes_the_copy_and_keeps_everything_else(temp_db):
    a, b, other = _duplicate_pair(temp_db)
    removed = temp_db.apply_duplicate_merges(temp_db.plan_duplicate_merges(temp_db.load_pantun(False)))
    df = temp_db.load_pantun(False).set_index("id")
    assert removed == 1 and sorted(df.index) == [a, other]
    assert df.loc[a, "tema"] == "Pantun Budi,Pantun Peribahasa" and "Sekalung Budi" in df.loc[a, "sumber"]
    assert df.loc[other, "tema"] == "Nasihat"                    # untouched


def test_merge_is_safe_to_run_twice(temp_db):
    _duplicate_pair(temp_db)
    temp_db.apply_duplicate_merges(temp_db.plan_duplicate_merges(temp_db.load_pantun(False)))
    assert temp_db.plan_duplicate_merges(temp_db.load_pantun(False)) == []


def test_readers_saves_move_to_the_kept_pantun(temp_db):
    a, b, other = _duplicate_pair(temp_db)
    only_copy = auth.register_reader("aini_1", "password123")["id"]
    both = auth.register_reader("budi_2", "password123")["id"]
    temp_db.reader_add_saved(only_copy, b)
    temp_db.reader_add_saved(both, a)
    temp_db.reader_add_saved(both, b)
    temp_db.apply_duplicate_merges(temp_db.plan_duplicate_merges(temp_db.load_pantun(False)))
    assert temp_db.reader_saved_ids(only_copy) == [a]            # not lost
    assert temp_db.reader_saved_ids(both) == [a]                 # no double entry


def test_feedback_moves_to_the_kept_pantun(temp_db):
    a, b, _ = _duplicate_pair(temp_db)
    temp_db.log_feedback(None, b, True)
    temp_db.apply_duplicate_merges(temp_db.plan_duplicate_merges(temp_db.load_pantun(False)))
    assert temp_db.usage_stats()["feedback"] == 1
    from sqlalchemy import select
    with temp_db.get_engine().connect() as con:
        assert [r[0] for r in con.execute(select(temp_db.feedback.c.pantun_id))] == [a]


def test_long_values_are_cut_at_whole_items():
    from database.db import _merge_values

    out = _merge_values(["alpha,beta", "gamma,delta"], ",", 12)
    assert out == "alpha,beta" and len(out) <= 12
    assert _merge_values(["", None], ",", 50) == ""


def test_backup_is_a_working_copy_of_the_database(temp_db):
    pid = _add(temp_db, "a / b", "c / d", "Nasihat")
    path = temp_db.backup_database()
    assert path is not None and path.exists() and path.parent.name == "backups"
    import sqlite3

    assert sqlite3.connect(path).execute("select count(*) from pantun").fetchone()[0] == 1
    assert pid


# ---- through the Admin page ------------------------------------------------------------------
from pathlib import Path  # noqa: E402

from streamlit.testing.v1 import AppTest  # noqa: E402

ADMIN = str(Path(__file__).resolve().parents[1] / "pages" / "admin.py")


def _admin(role, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("x" * 10))
    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    at = AppTest.from_file(ADMIN, default_timeout=120)
    at.session_state["user"] = {"username": "tester", "role": role}
    at.session_state["admin_section"] = "manage"
    return at.run()


def test_admin_can_merge_duplicates_from_the_page(temp_db, monkeypatch):
    from ui import state as S

    a, b, other = _duplicate_pair(temp_db)
    S.get_engine.clear()
    try:
        at = _admin("admin", monkeypatch)
        assert not at.exception
        at.checkbox(key="dup_sure").check().run()
        at.button(key="dup_merge").click().run()
        assert not at.exception
        assert sorted(temp_db.load_pantun(False)["id"]) == [a, other]
        assert "digabungkan" in at.session_state["flash"]
        assert list(temp_db.recent_audit()["action"]) == ["merge_duplicates"]
        assert any(temp_db.get_engine().url.database and p.suffix == ".db"
                   for p in (Path(temp_db.get_engine().url.database).parent / "backups").iterdir())
    finally:
        S.get_engine.clear()


def test_merge_button_needs_the_confirmation_tick(temp_db, monkeypatch):
    from ui import state as S

    _duplicate_pair(temp_db)
    S.get_engine.clear()
    try:
        at = _admin("admin", monkeypatch)
        assert at.button(key="dup_merge").disabled
    finally:
        S.get_engine.clear()


def test_curator_cannot_merge_duplicates(temp_db, monkeypatch):
    from ui import state as S

    _duplicate_pair(temp_db)
    S.get_engine.clear()
    try:
        at = _admin("kurator", monkeypatch)
        assert not at.exception
        assert not [b for b in at.button if b.key == "dup_merge"]
        assert len(temp_db.load_pantun(False)) == 3
    finally:
        S.get_engine.clear()
