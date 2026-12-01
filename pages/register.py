import streamlit as st

from database import auth
from ui import state as S

st.title("Daftar akaun")

if S.current_reader():
    st.info("Anda sudah log masuk.")
    st.stop()

st.caption("Akaun percuma untuk menyimpan senarai pantun kegemaran anda.")
st.markdown(
    "**Maklumat yang disimpan:** nama pengguna, kata laluan (dalam bentuk cincangan, bukan teks asal) dan senarai "
    "pantun yang anda simpan. Tiada e-mel atau nama sebenar diminta.\n\n"
    "**Penting:** tanpa e-mel, kata laluan yang hilang tidak boleh dipulihkan sendiri. "
    "Hubungi pentadbir perpustakaan untuk menetapkan semula kata laluan."
)

wait = S.login_lock_seconds("reader_register")
if wait:
    st.error(f"Terlalu banyak cubaan. Cuba lagi dalam {wait} saat.")
    st.stop()

with st.form("reader_register", border=True):
    name = st.text_input("Nama pengguna", help="3 hingga 30 aksara: huruf kecil, nombor, titik atau garis bawah.")
    pw = st.text_input("Kata laluan", type="password", help=f"Sekurang-kurangnya {auth.MIN_PASSWORD_LENGTH} aksara.")
    pw2 = st.text_input("Sahkan kata laluan", type="password")
    submitted = st.form_submit_button("Daftar", type="primary")

if submitted:
    if pw != pw2:
        S.note_login_failure("reader_register")
        st.error("Kata laluan tidak sama.")
    else:
        try:
            created = auth.register_reader(name, pw)
        except ValueError as exc:
            S.note_login_failure("reader_register")
            st.error(str(exc))
        else:
            moved = S.sign_in_reader(created)
            S.flash(f"Akaun {created['username']} dicipta." +
                    (f" {moved} pantun yang anda simpan tadi dimasukkan ke akaun." if moved else ""))
            st.rerun()

S.page_link("pages/login.py", label="Sudah ada akaun? Log masuk", icon=":material/login:")
