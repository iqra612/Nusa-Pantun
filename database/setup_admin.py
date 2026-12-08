"""Create the admin (owner) account. Run:  python -m database.setup_admin

Asks for a username and a password and saves them, with the password as a hash, in the .env file
in the project folder. Run it again to change the password.
"""
import getpass
import sys

from .auth import ENV_FILE, MIN_PASSWORD_LENGTH, setup_owner


def main() -> None:
    print("Cipta akaun pentadbir (pemilik). Ia disimpan dalam fail .env di folder projek.")
    username = input("Nama pengguna [admin]: ").strip() or "admin"
    password = getpass.getpass(f"Kata laluan (sekurang-kurangnya {MIN_PASSWORD_LENGTH} aksara): ")
    if password != getpass.getpass("Sahkan kata laluan: "):
        sys.exit("Kata laluan tidak sama. Tiada apa yang diubah.")
    try:
        setup_owner(username, password)
    except ValueError as exc:
        sys.exit(f"{exc} Tiada apa yang diubah.")
    print(f"Siap. Akaun '{username}' disimpan dalam {ENV_FILE}.")
    print("Mulakan semula aplikasi (Ctrl+C, kemudian python -m streamlit run app.py) dan log masuk di halaman Admin.")


if __name__ == "__main__":
    main()
