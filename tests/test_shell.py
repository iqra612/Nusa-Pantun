import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from ui import components as C
from ui import shell

PAGES = Path(__file__).resolve().parents[1] / "pages"
PUBLIC = ["search.py", "collection.py", "saved.py", "about.py", "login.py", "register.py", "account.py"]


@pytest.fixture()
def library(temp_db):
    from ui import state as S

    for i in range(6):
        temp_db.add_pantun({"tajuk": f"P{i}", "tema": "budi", "era": "Tradisional", "sumber": "ujian",
                            "pembayang": f"Burung terbang {i}, / Hinggap di dahan {i};",
                            "maksud": f"Budi baik {i}, / Jasa sahabat {i}."}, verified=True)
    S.get_engine.clear()
    yield
    S.get_engine.clear()


def _markdown(name):
    at = AppTest.from_file(str(PAGES / name), default_timeout=120).run()
    assert not at.exception, [e.value for e in at.exception]
    return " ".join(m.value for m in at.markdown)


@pytest.mark.parametrize("name", PUBLIC)
def test_every_public_page_uses_the_shared_look(library, name):
    html = _markdown(name)
    assert 'class="pg-banner"' in html and 'class="page-scene"' in html and "--cta" in html


def test_the_admin_page_keeps_its_own_look(library, monkeypatch):
    monkeypatch.setenv("PIRS_ADMIN_PASSWORD_HASH", "pbkdf2$1$a$b")
    html = _markdown("admin.py")
    assert "pg-banner" not in html and "page-scene" not in html and "--cta" not in html


def test_the_home_page_has_its_own_hero_not_the_banner(library):
    html = _markdown("home.py")
    assert 'class="scene"' in html and "pg-banner" not in html


def _banner_script():
    from ui import shell

    shell.page("<script>x</script>", "<b>y</b>", "<i>z</i>")


def test_the_banner_text_is_escaped(library):
    at = AppTest.from_function(_banner_script, default_timeout=60).run()
    assert not at.exception
    html = " ".join(m.value for m in at.markdown)
    assert "<script>x" not in html and "&lt;script&gt;" in html and "<b>y" not in html


def test_the_shared_css_loads_nothing_from_outside():
    css = shell.SHELL_CSS
    assert not re.search(r"https?://(?!www\.w3\.org)", css)
    assert "@import" not in css and "<img" not in css


def test_motion_can_be_switched_off():
    assert "prefers-reduced-motion" in shell.SHELL_CSS


def test_match_ring_clamps_and_survives_bad_scores():
    assert "--v:100" in C.ring_html(250) and "--v:0" in C.ring_html(-3)
    assert "--v:0" in C.ring_html(float("nan")) and "--v:0" in C.ring_html(None) and "--v:0" in C.ring_html("abc")
    assert "--v:68" in C.ring_html(68.4) and "Padanan" in C.ring_html(68.4)


def test_verse_block_marks_rhymes_and_escapes():
    lines = ["Buah badam di atas talam,", "Jangan disisih si buah pauh;", "Rindu dendam hati di dalam,", "Mengenang kekasih berpisah jauh."]
    html = C.verse_block(lines, "Rima a-b-a-b")
    assert html.count('class="ra"') == 2 and html.count('class="rb"') == 2 and html.count("<br>") == 2
    assert 'class="ra"' not in C.verse_block(lines, "Tiada rima")
    assert 'class="ra"' not in C.verse_block(lines[:2], "Rima a-b-a-b")
    assert "<script" not in C.verse_block(["<script>x</script> tinggi,", "b", "c", "d"], "Rima a-b-a-b")


def test_the_about_page_still_states_what_is_stored(library):
    html = _markdown("about.py")
    assert "kata laluan dalam bentuk cincangan" in html and "tanpa nama pengguna" in html
