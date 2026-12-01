"""Every page must load without an exception. This is the check that would have caught a broken page."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = sorted(p.name for p in (ROOT / "pages").glob("*.py"))


@pytest.mark.parametrize("page", PAGES)
def test_page_loads(page, temp_db, monkeypatch):
    from ui import state as S

    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    for i in range(12):
        temp_db.add_pantun({
            "tajuk": f"Pantun {i}", "tema": "budi", "era": "Tradisional", "sumber": "ujian",
            "pembayang": f"Burung terbang nombor {i}, / Hinggap di dahan {i};",
            "maksud": f"Budi baik dikenang {i}, / Jasa sahabat ternilai {i}.",
        }, verified=True)
    S.get_engine.clear()
    try:
        at = AppTest.from_file(str(ROOT / "pages" / page), default_timeout=120).run()
        assert not at.exception, [e.value for e in at.exception]
    finally:
        S.get_engine.clear()


def test_there_are_pages_to_check():
    assert len(PAGES) >= 6
