import pandas as pd
import streamlit as st

from ui import components as C
from ui import shell
from ui import state as S

SORTS = ["Terbaru disimpan", "Terawal disimpan", "Tajuk A-Z"]

shell.page("Pantun Disimpan", "Pantun kegemaran anda, di satu tempat.", "Simpanan")
records = {r["id"]: r for r in S.collection_records()}

# Restore a list saved earlier. Saved pantun only live in this session unless they are downloaded.
with st.expander("Pulihkan simpanan daripada fail"):
    up = st.file_uploader("Fail CSV yang dimuat turun daripada halaman ini", type="csv", key="restore_saved")
    if up is not None and st.button("Pulihkan", key="restore_btn"):
        try:
            restored, ignored = S.parse_saved_csv(up.getvalue(), set(records))
        except ValueError as exc:
            st.error(str(exc))
        else:
            added = S.restore_saved(restored)
            st.success(f"{added} pantun dipulihkan." + (f" {ignored} baris diabaikan." if ignored else ""))

reader = S.current_reader()
if reader is None:
    st.info("Anda belum log masuk. Pantun yang anda simpan hilang apabila tab ini ditutup. "
            "Log masuk atau daftar akaun percuma untuk menyimpannya.")
    c1, c2 = st.columns(2)
    with c1:
        S.page_link("pages/login.py", label="Log masuk", icon=":material/login:", width="stretch")
    with c2:
        S.page_link("pages/register.py", label="Daftar akaun", icon=":material/person_add:", width="stretch")
else:
    st.caption(f"Log masuk sebagai {reader['username']}. Simpanan anda disimpan dalam akaun.")

ids = S.saved_ids()
saved_rows = [records[i] for i in ids if i in records]  # in the order they were saved

if not saved_rows:
    st.caption("0 pantun")
    st.markdown(C.empty_state("Belum ada pantun disimpan", "Simpan pantun kegemaran anda daripada hasil carian atau koleksi."),
                unsafe_allow_html=True)
    if st.button("Terokai koleksi", type="primary"):
        st.switch_page("pages/collection.py")
    st.stop()

# Filters and sorting
themes = sorted({t for r in saved_rows for t in r["tema"]}, key=str.casefold)
eras = sorted({r["era"] for r in saved_rows if r["era"]}, key=str.casefold)
f1, f2, f3 = st.columns(3)
chosen_theme = f1.selectbox("Tema", ["Semua tema"] + themes)
chosen_era = f2.selectbox("Era", ["Semua era"] + eras)
order = f3.selectbox("Susunan", SORTS)

rows = [r for r in saved_rows
        if (chosen_theme == "Semua tema" or chosen_theme in r["tema"])
        and (chosen_era == "Semua era" or r["era"] == chosen_era)]
if order == "Terbaru disimpan":
    rows = rows[::-1]
elif order == "Tajuk A-Z":
    rows = sorted(rows, key=lambda r: (r["tajuk"] or " ".join(r["lines"])).casefold())

st.caption(f"{len(rows)} pantun" + (f" daripada {len(saved_rows)} yang disimpan" if len(rows) != len(saved_rows) else ""))

if not rows:
    st.markdown(C.empty_state("Tiada pantun sepadan", "Cuba tukar penapis tema atau era."), unsafe_allow_html=True)
    st.stop()

for r in rows:
    with st.container(border=True, key=f"card-s{r['id']}"):
        st.markdown(C.collection_card_html(r), unsafe_allow_html=True)
        st.button("Buang", key=f"rm_{r['id']}", icon=":material/delete:", on_click=S.toggle_saved, args=(r["id"],))

export = pd.DataFrame([{"id": r["id"], "tajuk": r["tajuk"], "pantun": " / ".join(r["lines"]),
                        "tema": ", ".join(r["tema"]), "era": r["era"]} for r in saved_rows])
st.download_button("Muat turun simpanan (CSV)", export.to_csv(index=False).encode("utf-8"), "pantun_disimpan.csv", "text/csv")
if reader is None:
    st.caption("Muat turun fail CSV, kemudian pulihkan di atas pada lawatan akan datang, atau log masuk untuk menyimpannya dalam akaun.")
