import streamlit as st

from database import auth, db
from ui import shell
from ui import state as S

shell.page("Akaun anda", "Urus kata laluan dan simpanan anda.", "Akaun")

reader = S.current_reader()
if reader is None:
    st.info("Anda belum log masuk.")
    S.page_link("pages/login.py", label="Log masuk", icon=":material/login:")
    st.stop()

st.write(f"Nama pengguna: **{reader['username']}**")
st.write(f"Pantun disimpan: **{len(S.saved_ids())}**")
S.page_link("pages/saved.py", label="Lihat pantun disimpan", icon=":material/bookmark:")

if st.button("Log keluar", icon=":material/logout:"):
    S.sign_out_reader()
    S.flash("Anda telah log keluar.")
    st.rerun()

st.subheader("Tukar kata laluan")
with st.form("change_password", clear_on_submit=True):
    current = st.text_input("Kata laluan semasa", type="password")
    new = st.text_input("Kata laluan baharu", type="password", help=f"Sekurang-kurangnya {auth.MIN_PASSWORD_LENGTH} aksara.")
    new2 = st.text_input("Sahkan kata laluan baharu", type="password")
    changed = st.form_submit_button("Tukar kata laluan")
if changed:
    if new != new2:
        st.error("Kata laluan baharu tidak sama.")
    else:
        try:
            auth.change_reader_password(reader["id"], current, new)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.success("Kata laluan ditukar.")

st.subheader("Padam akaun")
with st.expander("Padam akaun dan semua pantun yang disimpan"):
    st.warning("Ini tidak boleh dibatalkan. Akaun dan senarai simpanan anda dipadam sepenuhnya.")
    confirm_pw = st.text_input("Masukkan kata laluan untuk mengesahkan", type="password", key="delete_pw")
    if st.button("Padam akaun saya", type="primary"):
        if auth.login_reader(reader["username"], confirm_pw) is None:
            st.error("Kata laluan tidak betul.")
        else:
            db.delete_reader(reader["id"])
            S.sign_out_reader()
            S.flash("Akaun anda telah dipadam.")
            st.rerun()
