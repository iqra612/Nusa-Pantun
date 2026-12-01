import pandas as pd
import pytest

from database import auth


def _pantun(db, n):
    return [db.add_pantun({"pembayang": f"a{i} / b{i}", "maksud": f"c{i} / d{i}"}, verified=True) for i in range(n)]


def test_register_then_login_ignores_case(temp_db):
    reader = auth.register_reader("  Siti_99 ", "password123")
    assert reader["username"] == "siti_99"
    assert auth.login_reader("SITI_99", "password123")["id"] == reader["id"]
    assert auth.login_reader("siti_99", "wrong-password") is None
    assert auth.login_reader("nobody", "password123") is None


@pytest.mark.parametrize("name", ["ab", "has space", "UPPER!!", "x" * 31, "", "admin", "Pentadbir", "kurator"])
def test_bad_usernames_are_rejected(temp_db, name):
    with pytest.raises(ValueError):
        auth.register_reader(name, "password123")


def test_bad_passwords_are_rejected(temp_db):
    for pw in ("short", "x" * 129):
        with pytest.raises(ValueError):
            auth.register_reader("siti_99", pw)
    assert temp_db.get_reader("siti_99") is None


def test_duplicate_username_is_rejected(temp_db):
    auth.register_reader("siti_99", "password123")
    with pytest.raises(ValueError, match="sudah digunakan"):
        auth.register_reader("SITI_99", "another-pass-1")


def test_password_is_stored_as_a_hash(temp_db):
    auth.register_reader("siti_99", "password123")
    stored = temp_db.get_reader("siti_99")["password_hash"]
    assert "password123" not in stored and stored.startswith("pbkdf2$")


def test_inactive_reader_cannot_log_in(temp_db):
    reader = auth.register_reader("siti_99", "password123")
    temp_db.set_reader_active(reader["id"], False)
    assert auth.login_reader("siti_99", "password123") is None
    temp_db.set_reader_active(reader["id"], True)
    assert auth.login_reader("siti_99", "password123") is not None


def test_reader_cannot_log_in_as_staff_and_staff_not_as_reader(temp_db):
    temp_db.create_user("aini", auth.hash_password("password123"), "admin")
    assert auth.login_reader("aini", "password123") is None
    auth.register_reader("siti_99", "password123")
    assert auth.login("siti_99", "password123") is None


def test_change_password(temp_db):
    reader = auth.register_reader("siti_99", "password123")
    with pytest.raises(ValueError, match="semasa"):
        auth.change_reader_password(reader["id"], "wrong", "new-password-1")
    with pytest.raises(ValueError):
        auth.change_reader_password(reader["id"], "password123", "short")
    auth.change_reader_password(reader["id"], "password123", "new-password-1")
    assert auth.login_reader("siti_99", "password123") is None
    assert auth.login_reader("siti_99", "new-password-1") is not None


def test_saved_pantun_are_kept_per_reader_in_order(temp_db):
    p = _pantun(temp_db, 4)
    a = auth.register_reader("aini_1", "password123")["id"]
    b = auth.register_reader("budi_2", "password123")["id"]
    for pid in (p[2], p[0], p[2], p[1]):  # saving the same pantun twice does nothing
        temp_db.reader_add_saved(a, pid)
    temp_db.reader_add_saved(b, p[3])
    assert temp_db.reader_saved_ids(a) == [p[2], p[0], p[1]]
    assert temp_db.reader_saved_ids(b) == [p[3]]
    temp_db.reader_remove_saved(a, p[0])
    assert temp_db.reader_saved_ids(a) == [p[2], p[1]]


def test_deleting_a_pantun_removes_it_from_saved_lists(temp_db):
    p = _pantun(temp_db, 2)
    a = auth.register_reader("aini_1", "password123")["id"]
    temp_db.reader_add_saved(a, p[0])
    temp_db.reader_add_saved(a, p[1])
    temp_db.apply_changes(pd.DataFrame({"id": [p[0]], "verified": [True], "delete": [True]}))
    assert temp_db.reader_saved_ids(a) == [p[1]]


def test_deleting_a_reader_deletes_their_saved_list(temp_db):
    p = _pantun(temp_db, 1)
    a = auth.register_reader("aini_1", "password123")["id"]
    temp_db.reader_add_saved(a, p[0])
    temp_db.delete_reader(a)
    assert temp_db.get_reader("aini_1") is None
    assert temp_db.reader_saved_ids(a) == []


def test_reader_list_for_admin_has_no_password_hash(temp_db):
    p = _pantun(temp_db, 2)
    a = auth.register_reader("aini_1", "password123")["id"]
    temp_db.reader_add_saved(a, p[0])
    temp_db.reader_add_saved(a, p[1])
    listing = temp_db.list_readers()
    assert "password_hash" not in listing.columns
    assert listing.iloc[0]["saved"] == 2
