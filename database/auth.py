"""Role-based access for the admin area.

The owner account comes from .env (PIRS_ADMIN_USER and PIRS_ADMIN_PASSWORD_HASH) and always has the
admin role. It can create more users in the Admin page. Those users are stored in the database with
one of the roles below. Create a password hash for .env with:
    python -m database.auth "your-password"
"""
import hashlib
import hmac
import os
import re
import secrets
import sys

ITERATIONS = 200_000
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

# What each role may do. Actions: add (one pantun), import (CSV), verify (publish / unpublish),
# delete, tag (set tema), usage (usage figures), evaluate (quality measurement), users, audit.
ROLES = {
    "admin": {"label": "Pentadbir",
              "can": {"add", "import", "verify", "delete", "tag", "usage", "evaluate", "users", "audit"}},
    "kurator": {"label": "Kurator", "can": {"verify", "tag", "usage"}},
    "pemuat_naik": {"label": "Pemuat naik", "can": {"add", "import"}},
}


def can(role: str | None, action: str) -> bool:
    return action in ROLES.get(role or "", {}).get("can", set())


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), ITERATIONS).hex()
    return f"pbkdf2${ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt, digest = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iters)).hex()
        return hmac.compare_digest(calc, digest)
    except Exception:
        return False


def owner_configured() -> bool:
    return bool(os.getenv("PIRS_ADMIN_PASSWORD_HASH"))


def admin_configured() -> bool:
    """True when somebody can log in: the .env owner, or at least one active database user."""
    if owner_configured():
        return True
    try:
        from . import db

        users = db.list_users()
        return bool(len(users) and users["active"].any())
    except Exception:
        return False


def check_admin(username: str, password: str) -> bool:
    """Check the .env owner account only."""
    if not owner_configured():
        return False
    user_ok = hmac.compare_digest(username, os.getenv("PIRS_ADMIN_USER", "admin"))
    return verify_password(password, os.environ["PIRS_ADMIN_PASSWORD_HASH"]) and user_ok


def login(username: str, password: str) -> dict | None:
    """Return {"username", "role"} for a valid login, else None. The owner is checked first."""
    username = (username or "").strip()
    if not username or not password:
        return None
    if check_admin(username, password):
        return {"username": username, "role": "admin"}
    from . import db

    user = db.get_user(username)
    if user and user["active"] and user["role"] in ROLES and verify_password(password, user["password_hash"]):
        return {"username": user["username"], "role": user["role"]}
    return None


def password_problem(password: str) -> str | None:
    """A message in Malay when the password is too weak or too long, else None."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Kata laluan mesti sekurang-kurangnya {MIN_PASSWORD_LENGTH} aksara."
    if len(password) > MAX_PASSWORD_LENGTH:
        return f"Kata laluan tidak boleh melebihi {MAX_PASSWORD_LENGTH} aksara."
    return None


# ---- reader accounts (people who use the search and want to keep a saved list) ----------------
# Readers are kept apart from staff accounts. A reader can never open the Admin page.
USERNAME_PATTERN = re.compile(r"^[a-z0-9_.]{3,30}$")
RESERVED_USERNAMES = {"admin", "administrator", "pentadbir", "kurator", "root", "pirs", "sistem", "system"}
_dummy_hash: str | None = None


def normalise_username(name: str | None) -> str:
    return (name or "").strip().lower()


def username_problem(name: str | None) -> str | None:
    """A message in Malay when the username cannot be used, else None."""
    name = normalise_username(name)
    if not USERNAME_PATTERN.match(name):
        return "Nama pengguna 3 hingga 30 aksara: huruf kecil, nombor, titik atau garis bawah sahaja."
    if name in RESERVED_USERNAMES:
        return "Nama pengguna itu tidak boleh digunakan."
    return None


def register_reader(username: str, password: str) -> dict:
    """Create a reader account. Returns {"id", "username"}. Raises ValueError with a message in Malay."""
    from . import db

    problem = username_problem(username) or password_problem(password)
    if problem:
        raise ValueError(problem)
    name = normalise_username(username)
    try:
        reader_id = db.create_reader(name, hash_password(password))
    except ValueError as exc:
        raise ValueError("Nama pengguna itu sudah digunakan.") from exc
    return {"id": reader_id, "username": name}


def login_reader(username: str, password: str) -> dict | None:
    """Return {"id", "username"} for a valid reader login, else None."""
    global _dummy_hash
    from . import db

    name = normalise_username(username)
    if not name or not password or len(password) > MAX_PASSWORD_LENGTH:
        return None
    reader = db.get_reader(name)
    if reader is None:
        # Spend the same time as a real check so the answer does not reveal which usernames exist.
        _dummy_hash = _dummy_hash or hash_password("tidak-digunakan")
        verify_password(password, _dummy_hash)
        return None
    if reader["active"] and verify_password(password, reader["password_hash"]):
        db.touch_reader_login(reader["id"])
        return {"id": int(reader["id"]), "username": reader["username"]}
    return None


def change_reader_password(reader_id: int, current_password: str, new_password: str) -> None:
    """Change a reader's password. Raises ValueError with a message in Malay."""
    from . import db

    reader = db.get_reader_by_id(reader_id)
    if reader is None or not verify_password(current_password or "", reader["password_hash"]):
        raise ValueError("Kata laluan semasa tidak betul.")
    problem = password_problem(new_password)
    if problem:
        raise ValueError(problem)
    db.set_reader_password(reader_id, hash_password(new_password))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('Usage: python -m database.auth "your-password"')
    print(f"PIRS_ADMIN_PASSWORD_HASH={hash_password(sys.argv[1])}")
