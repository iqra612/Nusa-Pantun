import os
import time

import pandas as pd
import streamlit as st

from database import auth, db
from ml_engine.evaluate import cross_validate
from ml_engine.lexicon import THEMES
from ml_engine.rhyme import check_pantun, split_lines
from ml_engine.tagging import suggest_for_untagged, suggest_with_model
from ui import admin_dash as D
from ui import state as S

MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 30

st.markdown(D.CSS, unsafe_allow_html=True)

if not auth.admin_configured():
    st.warning("Akaun pentadbir belum dicipta. Tutup aplikasi (Ctrl+C), jalankan arahan di bawah dalam terminal "
               "di folder projek, jawab soalan nama pengguna dan kata laluan, kemudian mulakan aplikasi semula.")
    st.code("python -m database.setup_admin", language="bash")
    st.stop()

# ---- login ------------------------------------------------------------------------------------
user = st.session_state.get("user")
if not user:
    locked_until = st.session_state.get("login_locked_until", 0.0)
    with st.container(key="adc_login"):
        st.markdown(D.login_html(), unsafe_allow_html=True)
        if time.time() < locked_until:
            st.error(f"Terlalu banyak cubaan gagal. Cuba lagi dalam {int(locked_until - time.time()) + 1} saat.")
            st.stop()
        with st.form("login", border=False):
            name = st.text_input("Nama pengguna")
            pw = st.text_input("Kata laluan", type="password")
            if st.form_submit_button("Log masuk", type="primary", width="stretch"):
                found = auth.login(name, pw)
                if found:
                    st.session_state["user"] = found
                    st.session_state["failed_logins"] = 0
                    db.log_audit(found["username"], found["role"], "login")
                    st.rerun()
                else:
                    st.session_state["failed_logins"] = st.session_state.get("failed_logins", 0) + 1
                    if st.session_state["failed_logins"] >= MAX_FAILED_LOGINS:
                        st.session_state["login_locked_until"] = time.time() + LOCKOUT_SECONDS
                        st.session_state["failed_logins"] = 0
                    st.error("Nama pengguna atau kata laluan tidak betul.")
    st.stop()

role = user["role"]
actor = user["username"]


def audit(action: str, target: str = "", detail: str = "") -> None:
    db.log_audit(actor, role, action, target, detail)


# ---- header and navigation (only sections this role may use; checked again on the server below) ---
head = st.columns([6, 1], vertical_alignment="bottom")
head[0].markdown(D.header_html(actor, role), unsafe_allow_html=True)
if head[1].button("Log keluar", width="stretch"):
    audit("logout")
    st.session_state["user"] = None
    st.rerun()

allowed = D.sections_for(role)
if st.session_state.get("admin_section") not in allowed:
    st.session_state["admin_section"] = "ringkasan"


def go(key: str) -> None:
    st.session_state["admin_section"] = key


picked = st.pills("Bahagian", allowed, format_func=D.LABELS.get, key="admin_section", label_visibility="collapsed")
section = picked if picked in allowed else "ringkasan"

if section == "ringkasan":
    ov = db.admin_overview()
    days = db.searches_by_day(7)
    c1, c2, c3 = st.columns(3)
    with c1, st.container(key="adc_queue"):
        st.markdown(D.queue_html(db.untagged_sample(3), ov["untagged"]), unsafe_allow_html=True)
        if "manage" in allowed:
            st.button("Urus data", key="go_manage", on_click=go, args=("manage",))
    with c2, st.container(key="adc_insight"):
        st.markdown(D.insight_html(ov["untagged"], ov["total"]), unsafe_allow_html=True)
        if "tag" in allowed:
            st.button("Semak cadangan", key="go_tag", type="primary", on_click=go, args=("tag",))
    with c3, st.container(key="adc_usage"):
        if auth.can(role, "usage"):
            st.markdown(D.usage_html(days, {}), unsafe_allow_html=True)
            st.button("Lihat penggunaan", key="go_use", on_click=go, args=("use",))
        else:
            st.markdown('<div class="ad-kicker">Peranan anda</div><p class="ad-lead">'
                        + D.escape(auth.ROLES[role]["label"]) + ': ' + D.escape(", ".join(sorted(auth.ROLES[role]["can"])))
                        + ".</p>", unsafe_allow_html=True)
    st.markdown(D.kpi_html([("Jumlah pantun", ov["total"]), ("Disahkan", ov["verified"]),
                            ("Belum disahkan", ov["unverified"]), ("Belum bertema", ov["untagged"]),
                            ("Pembaca", ov["readers"]), ("Simpanan pembaca", ov["saved"])]), unsafe_allow_html=True)
    c4, c5 = st.columns(2)
    with c4, st.container(key="adc_act"):
        own = not auth.can(role, "audit")
        st.markdown(D.activity_html(db.recent_audit(6, actor=actor if own else None), own), unsafe_allow_html=True)
    with c5, st.container(key="adc_search"):
        if auth.can(role, "usage"):
            st.markdown(D.searches_html(db.recent_searches(6), db.SUCCESS_PCT), unsafe_allow_html=True)
        else:
            st.markdown('<div class="ad-kicker">Petua</div><p class="ad-lead">Pantun yang belum disahkan tidak muncul dalam '
                        'carian. Gunakan bahagian di atas untuk bekerja.</p>', unsafe_allow_html=True)

if section == "add":
    with st.container(key="adp_add"):
        if auth.can(role, "add"):
            with st.form("add_pantun"):
                tajuk = st.text_input("Tajuk")
                lines = [st.text_input(f"Baris {i}") for i in range(1, 5)]
                makna = st.text_area("Maksud dalam bahasa mudah", height=80)
                c1, c2 = st.columns(2)
                tema = c1.multiselect("Tema", THEMES)
                era = c2.selectbox("Era", ["Tradisional", "Kontemporari"])
                sumber = st.text_input("Sumber")
                lesen = st.text_input("Lesen atau kebenaran")
                verified = st.checkbox("Disahkan oleh pakar bahasa", disabled=not auth.can(role, "verify"))
                submitted = st.form_submit_button("Tambah pantun", type="primary")
            if submitted:
                chk = check_pantun(lines)
                if not chk["complete"] or not tajuk.strip():
                    st.error("Isi tajuk dan keempat-empat baris.")
                else:
                    new_id = db.add_pantun(
                        {"tajuk": tajuk, "pembayang": f"{lines[0]} / {lines[1]}", "maksud": f"{lines[2]} / {lines[3]}",
                         "makna": makna, "tema": ",".join(tema), "era": era, "sumber": sumber, "lesen": lesen},
                        verified and auth.can(role, "verify"))
                    audit("add_pantun", str(new_id), tajuk[:100])
                    S.refresh_engine()
                    st.success(f"Pantun ditambah. {chk['rhyme_label']}; suku kata {chk['syllables']}.")
                    if chk["structure_score"] < 1 or chk["rhyme_score"] < 0.95:
                        st.warning("Struktur tidak sepenuhnya mengikut pola a-b-a-b dan 8 hingga 12 suku kata. "
                                   "Semak semula.")

        if auth.can(role, "import"):
            st.subheader("Import CSV")
            st.caption("Lajur wajib: pembayang, maksud (gunakan ' / ' antara dua baris). "
                       "Pilihan: tajuk, makna, tema, era, sumber, lesen.")
            up = st.file_uploader("Fail CSV", type="csv")
            if up is not None:
                try:
                    df = pd.read_csv(up)
                except Exception as exc:
                    st.error(f"Fail tidak dapat dibaca: {exc}")
                    df = None
                if df is not None:
                    if not {"pembayang", "maksud"} <= set(df.columns):
                        st.error("Lajur pembayang dan maksud diperlukan.")
                    else:
                        chk = [check_pantun(split_lines(str(r.pembayang), str(r.maksud))) for r in df.itertuples()]
                        prev = df.assign(rima=[c["rhyme_label"] for c in chk],
                                         suku_kata=[c["syllables"] for c in chk])
                        st.dataframe(prev, width="stretch")
                        if st.button("Import sebagai belum disahkan"):
                            n = db.bulk_add(df)
                            audit("import_csv", up.name[:100], f"{n} pantun")
                            S.refresh_engine()
                            st.success(f"{n} pantun diimport. Sahkan di bahagian Urus data supaya muncul dalam carian.")

if section == "manage":
    with st.container(key="adp_manage"):
        can_verify, can_delete = auth.can(role, "verify"), auth.can(role, "delete")
        full = db.load_pantun(verified_only=False)
        view = full[["id", "tajuk", "tema", "era", "sumber", "lesen", "verified"]].assign(delete=False)
        locked = ["id", "tajuk", "tema", "era", "sumber", "lesen"]
        if not can_verify:
            locked.append("verified")
        if not can_delete:
            locked.append("delete")
        dups = db.find_duplicates(full)
        if len(dups):
            plans = db.plan_duplicate_merges(full)
            with st.expander(f"Pantun berulang ({dups['group'].nunique()} kumpulan, {len(dups)} baris)"):
                st.caption("Pantun dengan teks yang sama selepas huruf besar, tanda baca dan jarak diabaikan. Biasanya pantun "
                           "yang sama muncul dalam dua buku. Menggabungkan mengekalkan yang paling awal, menambah tema dan "
                           "sumber salinan ke dalamnya, dan memindahkan pantun simpanan pembaca.")
                st.dataframe(pd.DataFrame([{"kekalkan": p["keep"], "padam": ", ".join(map(str, p["remove"])),
                                            "tema selepas gabung": p["tema"], "sumber selepas gabung": p["sumber"]}
                                           for p in plans]), hide_index=True, width="stretch")
                if can_delete:
                    sure = st.checkbox("Saya faham salinan akan dipadam dan sandaran dibuat dahulu", key="dup_sure")
                    if st.button("Gabungkan pantun berulang", disabled=not sure, key="dup_merge"):
                        backup = db.backup_database()
                        merged = db.apply_duplicate_merges(plans)
                        audit("merge_duplicates", db.audit_ids(p["keep"] for p in plans), f"{merged} salinan digabungkan")
                        S.refresh_engine()
                        S.flash(f"{merged} salinan digabungkan." + (f" Sandaran: {backup.name}." if backup else
                                                                     " Buat sandaran PostgreSQL dengan pg_dump."))
                        st.rerun()
        edited = st.data_editor(view, hide_index=True, width="stretch", disabled=locked, key="manage_editor")
        st.caption("Hanya pantun yang disahkan muncul dalam carian dan koleksi.")
        if st.button("Simpan perubahan", type="primary"):
            changes, verified_now, deleted_now = db.plan_changes(full, edited, can_verify, can_delete)
            db.apply_changes(changes)
            if verified_now:
                audit("verify", db.audit_ids(verified_now), f"{len(verified_now)} pantun diubah")
            if deleted_now:
                audit("delete", db.audit_ids(deleted_now), f"{len(deleted_now)} pantun dipadam")
            S.refresh_engine()
            st.success("Perubahan disimpan dan indeks dibina semula.")
            st.rerun()
        if st.button("Bina semula indeks"):
            audit("rebuild_index")
            S.refresh_engine()
            st.success("Indeks akan dibina semula pada carian seterusnya.")

if section == "tag":
    with st.container(key="adp_tag"):
        st.write("Cadangan tema untuk pantun yang belum ada tema. Cadangan dibuat daripada senarai perkataan tema dan "
                 "hanya panduan. Semak setiap satu sebelum menerima.")
        full = db.load_pantun(verified_only=False)
        embedder = S.get_engine().embedder
        if embedder is not None:
            sug = suggest_with_model(full, embedder, min_score=0.45)
            how = ("Disusun mengikut skor gabungan model bahasa dan senarai perkataan. Dalam ujian pada 80 pantun, "
                   "kira-kira dua pertiga cadangan teratas betul, jadi semak setiap satu.")
        else:
            sug = suggest_for_untagged(full)
            how = ("Model bahasa tidak aktif, jadi hanya senarai perkataan digunakan. Dalam ujian, kira-kira "
                   "separuh cadangan betul atau kurang. Aktifkan model bahasa untuk cadangan yang lebih baik.")
        st.caption(how)
        if sug.empty:
            st.info("Tiada cadangan. Semua pantun sudah ada tema, atau tiada perkataan tema yang sepadan.")
        else:
            info = full.set_index("id")[["pembayang", "maksud"]].apply(lambda col: col.str.replace("\n", " / "))
            table = sug.join(info, on="id").sort_values("score", ascending=False).head(200)
            table.insert(0, "terima", False)
            table = table[["terima", "id", "pembayang", "maksud", "suggested", "words", "score"]]
            st.caption(f"{len(sug)} pantun mempunyai cadangan. Menunjukkan 200 yang paling yakin. "
                       f"Tema yang dibenarkan: {', '.join(THEMES)}.")
            picked = st.data_editor(table, hide_index=True, width="stretch", key="tag_editor",
                                    disabled=["id", "pembayang", "maksud", "words", "score"],
                                    column_config={"suggested": st.column_config.TextColumn("tema (boleh diubah)")})
            if st.button("Simpan tema yang diterima", type="primary"):
                chosen = picked[picked["terima"]]
                updates, bad = {}, []
                for r in chosen.itertuples():
                    themes = [t.strip().lower() for t in str(r.suggested).split(",") if t.strip()]
                    if themes and all(t in THEMES for t in themes):
                        updates[int(r.id)] = ",".join(dict.fromkeys(themes))
                    else:
                        bad.append(int(r.id))
                if bad:
                    st.error(f"Tema tidak sah untuk pantun {bad[:10]}. Gunakan hanya: {', '.join(THEMES)}.")
                elif not updates:
                    st.info("Tiada baris dipilih.")
                else:
                    backup = db.backup_database()
                    db.update_tema(updates)
                    audit("tag", db.audit_ids(updates), f"{len(updates)} pantun diberi tema")
                    S.refresh_engine()
                    S.flash(f"{len(updates)} pantun diberi tema." + (f" Sandaran: {backup.name}." if backup else ""))
                    st.rerun()

if section == "perf":
    with st.container(key="adp_perf"):
        st.write("Penilaian menggunakan pengesahan silang mengikut query: model dilatih pada sebahagian query dan diuji "
                 "pada query yang tidak pernah dilihat. Garis dasar ialah kesamaan TF-IDF sahaja.")
        st.caption("Dalam pengujian dengan 23 query, melatih penyusun menjadi lebih buruk daripada tidak melatih. "
                   "Lihat docs/SEARCH_QUALITY.md. Untuk mengukur kualiti carian sekarang, jalankan "
                   "python -m ml_engine.run_eval --dense")
        rel = S.load_relevance()
        if rel is None:
            st.info("Letakkan data/relevance_seed.csv (query, pantun_id, relevance 0-2) untuk menjalankan penilaian latihan.")
        elif st.button("Jalankan penilaian"):
            with st.spinner("Menilai..."):
                res = cross_validate(db.load_pantun(), rel)
            st.table(pd.DataFrame({
                "Kaedah": ["TF-IDF sahaja (garis dasar)", "PIRS (dilatih)"],
                f"Precision@{res['k']}": [res["baseline"]["precision"], res["model"]["precision"]],
                f"NDCG@{res['k']}": [res["baseline"]["ndcg"], res["model"]["ndcg"]],
            }).round(3))
            st.caption(f"{res['n_queries']} query. Gunakan label daripada pakar bahasa untuk laporan sebenar.")

if section == "use":
    with st.container(key="adp_use"):
        s = db.usage_stats()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Jumlah carian", s["searches"])
        m2.metric(f"Carian berjaya (padanan teratas ≥ {db.SUCCESS_PCT:.0f}%)", s["successful"])
        m3.metric("Purata masa (ms)", f"{s['avg_latency_ms']:.0f}")
        m4.metric("Penjelasan membantu", "-" if s["helpful_rate"] is None else f"{s['helpful_rate'] * 100:.0f}%")
        if len(s["per_day"]):
            st.bar_chart(s["per_day"].set_index("day"))
        st.dataframe(s["log"].tail(200), width="stretch", hide_index=True)
        st.download_button("Muat turun log carian (CSV)", s["log"].to_csv(index=False).encode("utf-8"),
                           "search_log.csv", "text/csv")
        st.caption("Log hanya menyimpan ayat carian, masa dan skor. Tiada pengenalan pengguna.")

if section == "users":
    with st.container(key="adp_users"):
        st.write("Akaun pemilik ditetapkan dalam fail .env dan sentiasa pentadbir. Akaun lain disimpan dalam pangkalan data.")
        st.table(pd.DataFrame({"Peranan": [v["label"] for v in auth.ROLES.values()],
                               "Boleh": [", ".join(sorted(v["can"])) for v in auth.ROLES.values()]}))
        st.dataframe(db.list_users(), hide_index=True, width="stretch")
        with st.form("new_user", clear_on_submit=True):
            new_name = st.text_input("Nama pengguna baharu")
            new_pw = st.text_input("Kata laluan", type="password")
            new_role = st.selectbox("Peranan", list(auth.ROLES), format_func=lambda r: auth.ROLES[r]["label"])
            if st.form_submit_button("Cipta pengguna", type="primary"):
                name = new_name.strip()
                problem = auth.password_problem(new_pw)
                if not name:
                    st.error("Isi nama pengguna.")
                elif problem:
                    st.error(problem)
                elif name == os.environ.get("PIRS_ADMIN_USER", "admin") or db.get_user(name):
                    st.error("Nama pengguna itu sudah digunakan.")
                else:
                    db.create_user(name, auth.hash_password(new_pw), new_role)
                    audit("create_user", name, new_role)
                    st.success(f"Pengguna {name} dicipta.")
                    st.rerun()
        st.subheader("Nyahaktif atau aktifkan semula")
        existing = db.list_users()
        if len(existing):
            pick = st.selectbox("Pengguna", list(existing["username"]))
            active_now = bool(existing.set_index("username").loc[pick, "active"])
            if st.button("Nyahaktifkan" if active_now else "Aktifkan semula"):
                db.set_user_active(pick, not active_now)
                audit("deactivate_user" if active_now else "activate_user", pick)
                st.rerun()

if section == "users":
    with st.container(key="adp_readers"):
        st.subheader("Akaun pembaca")
        st.caption("Pembaca ialah pengguna biasa yang mendaftar untuk menyimpan pantun. Mereka tidak boleh masuk ke halaman ini. "
                   "Tanpa e-mel, kata laluan yang hilang hanya boleh ditetapkan semula di sini.")
        readers_df = db.list_readers()
        st.dataframe(readers_df, hide_index=True, width="stretch")
        if len(readers_df):
            pick_reader = st.selectbox("Pembaca", list(readers_df["username"]), key="reader_pick")
            row = readers_df.set_index("username").loc[pick_reader]
            rid, active_now = int(row["id"]), bool(row["active"])
            r1, r2 = st.columns(2)
            if r1.button("Nyahaktifkan pembaca" if active_now else "Aktifkan semula pembaca", key="reader_toggle"):
                db.set_reader_active(rid, not active_now)
                audit("deactivate_reader" if active_now else "activate_reader", pick_reader)
                st.rerun()
            with st.form("reader_reset", clear_on_submit=True):
                temp_pw = st.text_input("Kata laluan sementara baharu", type="password")
                if st.form_submit_button("Tetapkan semula kata laluan"):
                    problem = auth.password_problem(temp_pw)
                    if problem:
                        st.error(problem)
                    else:
                        db.set_reader_password(rid, auth.hash_password(temp_pw))
                        audit("reset_reader_password", pick_reader)
                        st.success(f"Kata laluan {pick_reader} ditetapkan semula. Beritahu pembaca dan minta mereka menukarnya.")
            with st.expander("Padam akaun pembaca"):
                st.warning("Akaun dan senarai simpanan pembaca ini dipadam dan tidak boleh dipulihkan.")
                if st.checkbox(f"Saya pasti mahu memadam {pick_reader}", key="reader_delete_ok") and \
                        st.button("Padam akaun", key="reader_delete"):
                    db.delete_reader(rid)
                    audit("delete_reader", pick_reader)
                    st.rerun()

if section == "audit":
    with st.container(key="adp_audit"):
        log = db.recent_audit(500)
        st.caption("500 tindakan terkini. Log tidak menyimpan kata laluan.")
        st.dataframe(log, hide_index=True, width="stretch")
        st.download_button("Muat turun log audit (CSV)", log.to_csv(index=False).encode("utf-8"), "audit_log.csv", "text/csv")
