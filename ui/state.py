"""Shared engine and session state for all pages."""
import os
import subprocess
from pathlib import Path

import pandas as pd
import streamlit as st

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


def saved_ids() -> list[int]:
    return st.session_state.setdefault("saved", [])


def toggle_saved(pid: int) -> None:
    ids = saved_ids()
    ids.remove(pid) if pid in ids else ids.append(pid)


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
