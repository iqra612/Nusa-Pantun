import streamlit as st

from database import auth
from ui import state as S

st.title("Log masuk")

reader = S.current_reader()
if reader:
    st.info(f"Anda sudah log masuk sebagai {reader['username']}.")
    st.stop()

st.caption("Log masuk untuk menyimpan pantun kegemaran dalam akaun anda dan melihatnya semula pada lawatan akan datang.")

wait = S.login_lock_seconds("reader_login")
if wait:
    st.error(f"Terlalu banyak cubaan gagal. Cuba lagi dalam {wait} saat.")
    st.stop()

with st.form("reader_login", border=True):
    name = st.text_input("Nama pengguna")
    pw = st.text_input("Kata laluan", type="password")
    submitted = st.form_submit_button("Log masuk", type="primary")

if submitted:
    found = auth.login_reader(name, pw)
    if found is None:
        S.note_login_failure("reader_login")
        st.error("Nama pengguna atau kata laluan tidak betul.")
    else:
        moved = S.sign_in_reader(found)
        S.flash(f"Selamat datang, {found['username']}." +
                (f" {moved} pantun yang anda simpan tadi dimasukkan ke akaun." if moved else ""))
        st.rerun()

S.page_link("pages/register.py", label="Belum ada akaun? Daftar", icon=":material/person_add:")
