"""Shared engine and session state for all pages."""
import os
import subprocess
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitPageNotFoundError

from database import db
from ml_engine import PantunEngine

ROOT = Path(__file__).resolve().parents[1]
REL_CSV = ROOT / "data" / "relevance_seed.csv"


def load_relevance() -> pd.DataFrame | None:
    return pd.read_csv(REL_CSV) if REL_CSV.exists() else None


@st.cache_resource(show_spinner="Menyediakan enjin PIRS...")
def get_engine() -> PantunEngine:
    db.init_db()
    return PantunEngine(db.load_pantun(), load_relevance(), use_dense=os.getenv("PIRS_USE_DENSE", "1") != "0")


def refresh_engine() -> None:
    """Call after the admin changes the corpus so the index is rebuilt."""
    get_engine.clear()


def run_search(query: str, k: int = 20) -> dict:
    result = get_engine().search(query.strip(), k=k)
    sid = None
    if result["tokens"]:
        top = result["results"][0]["match_pct"] if result["results"] else 0
        sid = db.log_search(query, len(result["results"]), top, result["latency_ms"])
    st.session_state.update(
        query=query.strip(), result=result, search_id=sid,
        sel=result["results"][0]["id"] if result["results"] else None,
    )
    return result


@st.cache_data
def app_version() -> str:
    """Short git commit of the code that is running, so a stale copy is easy to spot."""
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=3)
        return out.stdout.strip() or "tidak diketahui"
    except Exception:
        return "tidak diketahui"


READER_KEY = "reader"
LOGIN_FAIL_LIMIT = 5
LOGIN_LOCK_SECONDS = 30


def current_reader() -> dict | None:
    """The signed-in reader as {"id", "username"}, or None for a guest."""
    return st.session_state.get(READER_KEY)


def saved_ids() -> list[int]:
    """Pantun ids saved in this session, oldest first. For a signed-in reader they match the database."""
    return st.session_state.setdefault("saved", [])


def toggle_saved(pid: int) -> None:
    """Save or unsave a pantun. A signed-in reader's change is also written to the database."""
    ids = saved_ids()
    reader = current_reader()
    if pid in ids:
        ids.remove(pid)
        if reader:
            db.reader_remove_saved(reader["id"], pid)
    else:
        ids.append(pid)
        if reader:
            db.reader_add_saved(reader["id"], pid)


def restore_saved(pantun_ids) -> int:
    """Add several pantun to the saved list, for example from a downloaded CSV. Returns how many were new."""
    ids = saved_ids()
    reader = current_reader()
    added = [int(i) for i in dict.fromkeys(pantun_ids) if int(i) not in ids]
    for pid in added:
        ids.append(pid)
        if reader:
            db.reader_add_saved(reader["id"], pid)
    return len(added)


def sign_in_reader(reader: dict) -> int:
    """Sign a reader in. Pantun saved as a guest during this visit are moved into the account.

    Returns how many guest saves were added to the account.
    """
    guest = list(saved_ids())
    st.session_state[READER_KEY] = {"id": int(reader["id"]), "username": reader["username"]}
    stored = db.reader_saved_ids(reader["id"])
    added = [i for i in guest if i not in stored]
    for pid in added:
        db.reader_add_saved(reader["id"], pid)
    st.session_state["saved"] = stored + added
    return len(added)


def sign_out_reader() -> None:
    """Sign out and clear everything personal from the session, because library computers are shared."""
    for key in (READER_KEY, "saved", "feedback_given", "query", "result", "sel", "search_id"):
        st.session_state.pop(key, None)


def page_link(path: str, **kwargs) -> None:
    """A link to another page. Does nothing when that page is not in the menu (for example when
    a page is run on its own), instead of stopping the whole page with an error."""
    try:
        st.page_link(path, **kwargs)
    except StreamlitPageNotFoundError:
        pass


def flash(message: str) -> None:
    """Show a short message on the next page load (a page change would otherwise erase it)."""
    st.session_state["flash"] = message


def login_lock_seconds(form: str) -> int:
    """Seconds left before another attempt on this form is allowed, or 0."""
    import time

    left = st.session_state.get(f"{form}_locked_until", 0) - time.time()
    return int(left) + 1 if left > 0 else 0


def note_login_failure(form: str) -> None:
    """Count a failed attempt. After five in a row the form is locked for 30 seconds."""
    import time

    key = f"{form}_failures"
    st.session_state[key] = st.session_state.get(key, 0) + 1
    if st.session_state[key] >= LOGIN_FAIL_LIMIT:
        st.session_state[f"{form}_locked_until"] = time.time() + LOGIN_LOCK_SECONDS
        st.session_state[key] = 0


def parse_saved_csv(data: bytes, valid_ids: set[int]) -> tuple[list[int], int]:
    """Read the ids from a saved-pantun CSV (the file Simpanan lets you download).

    Returns (ids that exist in the collection, count of ids that were ignored).
    Raises ValueError when the file has no usable `id` column.
    """
    import io

    try:
        table = pd.read_csv(io.BytesIO(data))
    except Exception as exc:
        raise ValueError("Fail CSV tidak dapat dibaca.") from exc
    if "id" not in table.columns:
        raise ValueError("Fail ini tiada lajur id. Gunakan fail yang dimuat turun daripada halaman Simpanan.")
    found, ignored = [], 0
    for value in table["id"]:
        try:
            pid = int(value)
        except (TypeError, ValueError):
            ignored += 1
            continue
        if pid in valid_ids and pid not in found:
            found.append(pid)
        else:
            ignored += 1
    return found, ignored


def select(pid: int) -> None:
    st.session_state["sel"] = pid


def send_feedback(pid: int, helpful: bool) -> None:
    db.log_feedback(st.session_state.get("search_id"), pid, helpful)
    st.session_state["feedback_given"] = {**st.session_state.get("feedback_given", {}), pid: helpful}


def collection_records() -> list[dict]:
    """All pantun in the index as display records (same shape as search results, without scores)."""
    from ml_engine.rhyme import rhyme_label, rhyme_score

    eng = get_engine()
    if hasattr(eng, "_collection_records"):  # built once per engine; a rebuilt engine starts fresh
        return eng._collection_records
    out = []
    for i, row in eng.df.iterrows():
        out.append({
            "id": int(row["id"]), "tajuk": row.get("tajuk", ""), "lines": eng.lines[i], "makna": row.get("makna", ""),
            "tema": [t.strip() for t in str(row["tema"]).split(",") if t.strip()], "era": row.get("era", ""),
            "sumber": row.get("sumber", ""), "rhyme_label": rhyme_label(rhyme_score(eng.lines[i])),
        })
    eng._collection_records = out
    return out
