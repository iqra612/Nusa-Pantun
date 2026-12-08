"""Create the admin (owner) account. Run:  python -m database.setup_admin

Asks for a username and a password and saves them, with the password as a hash, in the .env file
in the project folder. Run it again to change the password.

For an app hosted online there is no .env file. Run  python -m database.setup_admin --print  instead:
it prints the two lines to paste into the host's Secrets panel and writes nothing.
"""
import getpass
import sys

from .auth import ENV_FILE, MIN_PASSWORD_LENGTH, hash_password, password_problem, setup_owner


def secrets_text(username: str, password: str) -> str:
    """The two lines for a hosting service's Secrets panel (TOML). Raises ValueError for bad input."""
    username = (username or "").strip()
    if not username or any(ch in username for ch in "'\"\n="):
        raise ValueError("Nama pengguna tidak sah.")
    problem = password_problem(password)
    if problem:
        raise ValueError(problem)
    return f"PIRS_ADMIN_USER = '{username}'\nPIRS_ADMIN_PASSWORD_HASH = '{hash_password(password)}'\n"


def main() -> None:
    print_only = "--print" in sys.argv[1:]
    if print_only:
        print("Cipta kata laluan pentadbir untuk aplikasi dalam talian. Tiada fail ditulis.")
    else:
        print("Cipta akaun pentadbir (pemilik). Ia disimpan dalam fail .env di folder projek.")
    username = input("Nama pengguna [admin]: ").strip() or "admin"
    password = getpass.getpass(f"Kata laluan (sekurang-kurangnya {MIN_PASSWORD_LENGTH} aksara): ")
    if password != getpass.getpass("Sahkan kata laluan: "):
        sys.exit("Kata laluan tidak sama. Tiada apa yang diubah.")
    try:
        if print_only:
            print("\nSalin dua baris ini ke panel Secrets perkhidmatan hosting anda:\n")
            print(secrets_text(username, password))
            return
        setup_owner(username, password)
    except ValueError as exc:
        sys.exit(f"{exc} Tiada apa yang diubah.")
    print(f"Siap. Akaun '{username}' disimpan dalam {ENV_FILE}.")
    print("Mulakan semula aplikasi (Ctrl+C, kemudian python -m streamlit run app.py) dan log masuk di halaman Admin.")


if __name__ == "__main__":
    main()
