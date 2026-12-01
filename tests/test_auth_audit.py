from database import auth


def test_role_permissions():
    assert auth.can("admin", "users") and auth.can("admin", "delete")
    assert auth.can("kurator", "verify") and auth.can("kurator", "tag")
    assert not auth.can("kurator", "delete") and not auth.can("kurator", "add")
    assert auth.can("pemuat_naik", "import") and not auth.can("pemuat_naik", "verify")
    assert not auth.can(None, "usage") and not auth.can("unknown", "add")


def test_owner_login(temp_db, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_USER", "boss")
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", auth.hash_password("correct-horse"))
    assert auth.login("boss", "correct-horse") == {"username": "boss", "role": "admin"}
    assert auth.login("boss", "wrong") is None
    assert auth.login("", "") is None


def test_database_user_login_and_deactivation(temp_db):
    temp_db.create_user("aini", auth.hash_password("password123"), "kurator")
    assert auth.login("aini", "password123") == {"username": "aini", "role": "kurator"}
    assert auth.login("aini", "nope") is None
    temp_db.set_user_active("aini", False)
    assert auth.login("aini", "password123") is None


def test_unknown_role_in_database_cannot_log_in(temp_db):
    temp_db.create_user("x", auth.hash_password("password123"), "superuser")
    assert auth.login("x", "password123") is None


def test_admin_configured_by_database_user(temp_db):
    assert auth.admin_configured() is False
    temp_db.create_user("aini", auth.hash_password("password123"), "admin")
    assert auth.admin_configured() is True


def test_password_rules():
    assert auth.password_problem("short") is not None
    assert auth.password_problem("long-enough-1") is None


def test_audit_log_is_newest_first_and_trimmed(temp_db):
    temp_db.log_audit("aini", "kurator", "verify", "12", "set verified")
    temp_db.log_audit("boss", "admin", "delete", "13", "x" * 5000)
    log = temp_db.recent_audit()
    assert list(log["action"]) == ["delete", "verify"]
    assert len(log.iloc[0]["detail"]) == 2000


def test_update_tema(temp_db):
    pid = temp_db.add_pantun({"pembayang": "a / b", "maksud": "c / d"}, verified=True)
    assert temp_db.update_tema({pid: "rindu,cinta"}) == 1
    assert temp_db.load_pantun().iloc[0]["tema"] == "rindu,cinta"


def test_audit_ids_formatting(temp_db):
    assert temp_db.audit_ids([12, 3, 7]) == "3,7,12"
    assert temp_db.audit_ids({5: "x", 2: "y"}) == "2,5"
    assert temp_db.audit_ids(range(100), limit=3) == "0,1,2,...(100 total)"
    assert temp_db.audit_ids([]) == ""


def _plan(temp_db, edits, can_verify, can_delete):
    import pandas as pd

    before = pd.DataFrame({"id": [1, 2, 3], "verified": [True, False, True]})
    edited = before.assign(delete=False)
    for pid, col, value in edits:
        edited.loc[edited["id"] == pid, col] = value
    return temp_db.plan_changes(before, edited, can_verify, can_delete)


def test_curator_can_verify_but_not_delete(temp_db):
    changes, verified, deleted = _plan(temp_db, [(2, "verified", True), (3, "delete", True)], True, False)
    assert verified == [2] and deleted == []
    assert not changes["delete"].any()
    assert list(changes["verified"]) == [True, True, True]


def test_uploader_changes_are_all_dropped(temp_db):
    changes, verified, deleted = _plan(temp_db, [(2, "verified", True), (1, "delete", True)], False, False)
    assert verified == [] and deleted == []
    assert list(changes["verified"]) == [True, False, True] and not changes["delete"].any()


def test_admin_can_delete_and_unknown_ids_are_ignored(temp_db):
    import pandas as pd

    before = pd.DataFrame({"id": [1, 2], "verified": [True, True]})
    edited = pd.DataFrame({"id": [1, 99], "verified": [True, True], "delete": [True, True]})
    changes, verified, deleted = temp_db.plan_changes(before, edited, True, True)
    assert deleted == [1] and list(changes["id"]) == [1]


def test_find_duplicates_ignores_case_and_punctuation(temp_db):
    import pandas as pd

    df = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "tajuk": ["a", "b", "c", "d"],
        "pembayang": ["Burung terbang,\ntinggi;", "BURUNG TERBANG tinggi", "Ikan di laut", "Ikan di laut"],
        "maksud": ["Budi baik.", "budi   baik", "Hati rindu", "Hati marah"],
    })
    dups = temp_db.find_duplicates(df)
    assert sorted(dups["id"]) == [1, 2]
    assert dups["group"].nunique() == 1
    assert temp_db.find_duplicates(df.iloc[2:]).empty
