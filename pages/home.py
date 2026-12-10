import streamlit as st

from ml_engine.lexicon import THEMES
from ui import hero as H
from ui import state as S

st.markdown(H.SCENE_CSS + H.HERO_CSS, unsafe_allow_html=True)

mood = H.mood_or_default(st.session_state.get("mood"))
M = H.MOODS[mood]


@st.cache_data(ttl=3600, show_spinner=False)
def mood_verses(query: str, corpus_size: int) -> list[dict]:
    """A handful of pantun that match a mood, taken from the database through the search engine."""
    found = S.get_engine().search(query, k=12)["results"]
    return [{"id": r["id"], "lines": r["lines"], "tema": r["tema"], "sumber": r["sumber"],
             "rhyme_label": r["rhyme_label"], "tajuk": r.get("tajuk", "")} for r in found]


def search(q: str) -> None:
    if not q.strip():
        st.warning("Tulis satu ayat dahulu, contohnya perasaan atau maksud yang mahu anda sampaikan.")
        return
    S.run_search(q)
    st.switch_page("pages/search.py")


def new_mood() -> None:
    st.session_state["roll"] = 0


def next_verse() -> None:
    st.session_state["roll"] = st.session_state.get("roll", 0) + 1


corpus = S.get_engine().mode()["corpus"]
verse = H.pick(mood_verses(M["query"], corpus), st.session_state.get("roll", 0))
reader = S.current_reader()

with st.container(key="hero"):
    st.markdown(H.scene_html(mood), unsafe_allow_html=True)

    with st.container(horizontal=True, vertical_alignment="center", key="hero-nav"):
        st.markdown('<div class="brand"><b>P</b>PIRS</div>', unsafe_allow_html=True)
        S.page_link("pages/search.py", label="Carian")
        S.page_link("pages/collection.py", label="Koleksi")
        S.page_link("pages/saved.py", label="Simpanan")
        S.page_link("pages/about.py", label="Tentang")
        if reader:
            S.page_link("pages/account.py", label="Akaun")
        else:
            S.page_link("pages/register.py", label="Daftar")

    left, right = st.columns([1.1, 1], gap="large")

    with left:
        st.markdown(
            '<div class="hero-copy"><span class="eyebrow">Khazanah pantun Melayu</span>'
            "<h1>Setiap rasa,<br><em>ada pantunnya.</em></h1>"
            '<p class="lead">Tulis perasaan, pengalaman atau maksud anda dalam satu ayat. PIRS mencari pantun yang '
            "sepadan dan menerangkan kenapa pantun itu dipilih.</p></div>",
            unsafe_allow_html=True,
        )
        st.markdown('<p class="mood-note">Pilih suasana</p>', unsafe_allow_html=True)
        st.pills("Suasana", list(H.MOODS), format_func=lambda k: H.MOODS[k]["label"], selection_mode="single",
                 default=H.DEFAULT_MOOD, key="mood", label_visibility="collapsed", on_change=new_mood)
        st.markdown(f'<p class="tagline">{M["tagline"]}</p>', unsafe_allow_html=True)

        q = st.text_area("Ayat carian", height=96, max_chars=500, label_visibility="collapsed",
                         placeholder="Contoh: Saya berasa sedih kerana gagal dalam peperiksaan...", key="home_q")
        go, explore = st.columns(2)
        if go.button("Cari pantun", type="primary", icon=":material/arrow_outward:", width="stretch", key="go"):
            search(q)
        if explore.button("Terokai koleksi", width="stretch", key="explore"):
            st.switch_page("pages/collection.py")
        st.markdown(
            f'<div class="trust"><span>{corpus:,} pantun dalam koleksi</span><span>{len(THEMES)} tema</span>'
            "<span>Setiap padanan diterangkan</span></div>", unsafe_allow_html=True)

    with right:
        if verse:
            with st.container(key="hero-card"):
                st.markdown(H.verse_html(verse["lines"], verse["rhyme_label"], M["label"]), unsafe_allow_html=True)
                meta = ", ".join(verse["tema"][:3]) or "tiada maklumat tema"
                src = f" · {verse['sumber']}" if verse["sumber"] else ""
                st.markdown(f'<div class="vmeta">Tema: {meta}{src}</div>', unsafe_allow_html=True)
                again, save, similar = st.columns(3)
                again.button("Pantun lain", icon=":material/refresh:", width="stretch", key="again", on_click=next_verse)
                saved = verse["id"] in S.saved_ids()
                save.button("Buang" if saved else "Simpan", icon=":material/bookmark:", width="stretch",
                            key=f"hero_save_{verse['id']}", on_click=S.toggle_saved, args=(verse["id"],))
                if similar.button("Serupa", icon=":material/search:", width="stretch", key="similar"):
                    search(" ".join(verse["lines"][2:]) or " ".join(verse["lines"]))

with st.container(key="home-body"):
    st.markdown('<span class="sec-eyebrow">Mula di sini</span><h2 class="sec-title">Cuba carian ini</h2>',
                unsafe_allow_html=True)
    examples = ["Saya rindu seseorang", "Semangat untuk bangkit", "Menghargai jasa sahabat"]
    for col, text in zip(st.columns(len(examples)), examples):
        if col.button(text, key=f"ex_{text}", icon=":material/auto_awesome:", width="stretch"):
            search(text)

    st.markdown('<span class="sec-eyebrow" style="margin-top:2.6rem">Koleksi</span>'
                '<h2 class="sec-title">Terokai mengikut tema</h2>', unsafe_allow_html=True)
    featured = ["budi", "cinta", "rindu", "motivasi", "persahabatan", "raya"]
    for col, theme in zip(st.columns(len(featured)), featured):
        if col.button(theme.capitalize(), key=f"th_{theme}", icon=":material/sell:", width="stretch"):
            st.session_state["filter_tema"] = theme
            st.switch_page("pages/collection.py")
