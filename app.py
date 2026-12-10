"""PIRS: Pantun Information Retrieval System (entry point and navigation)."""
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
try:  # settings given as secrets by the hosting service (see docs/DEPLOY.md)
    from database.config import apply_secrets

    apply_secrets(dict(st.secrets))
except Exception:  # no secrets file: normal on a laptop
    pass
st.set_page_config(page_title="PIRS | Khazanah Pantun Melayu", page_icon=":material/auto_stories:", layout="wide")

from ui import theme  # noqa: E402  (must come after set_page_config)
from ui.state import app_version, current_reader, get_engine, saved_ids  # noqa: E402

theme.inject_css()
theme.inject_mood(st.session_state.get("mood"))
get_engine()  # warm the search engine before the sidebar is drawn
reader = current_reader()
theme.sidebar_profile(reader["username"] if reader else "Tetamu", "Pembaca" if reader else "Belum log masuk",
                      (f"Akaun: {reader['username']}. " if reader else "Tetamu. ")
                      + f"Disimpan: {len(saved_ids())} pantun. Versi: {app_version()}")
if message := st.session_state.pop("flash", None):
    st.toast(message)

pages = {
    "": [
        st.Page("pages/home.py", title="Utama", icon=":material/home:", default=True),
        st.Page("pages/search.py", title="Carian Pantun", icon=":material/search:"),
        st.Page("pages/collection.py", title="Koleksi", icon=":material/menu_book:"),
        st.Page("pages/saved.py", title="Simpanan", icon=":material/bookmark:"),
        st.Page("pages/about.py", title="Tentang", icon=":material/info:"),
    ],
    "Akaun": ([st.Page("pages/account.py", title="Akaun", icon=":material/person:")] if reader else
              [st.Page("pages/login.py", title="Log masuk", icon=":material/login:"),
               st.Page("pages/register.py", title="Daftar", icon=":material/person_add:")]),
    "Pentadbir": [st.Page("pages/admin.py", title="Admin", icon=":material/lock:")],
}
st.navigation(pages).run()
