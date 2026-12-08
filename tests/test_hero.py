import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from ui import hero as H

HOME = str(Path(__file__).resolve().parents[1] / "pages" / "home.py")
FOUR = ["Buah badam di atas talam,", "Jangan disisih si buah pauh;", "Rindu dendam hati di dalam,", "Mengenang kekasih berpisah jauh."]


def test_every_mood_defines_the_same_colours():
    keys = {frozenset(m["vars"]) for m in H.MOODS.values()}
    assert len(keys) == 1
    for name, m in H.MOODS.items():
        assert m["label"] and m["tagline"] and m["query"] and len(m["query"]) < 500
        for key, value in m["vars"].items():
            assert re.fullmatch(r"#[0-9a-fA-F]{6}|rgba\(\d+,\d+,\d+,\.?\d+\)", value), (name, key, value)


def test_unknown_moods_fall_back_to_the_default():
    assert H.mood_or_default(None) == H.DEFAULT_MOOD
    assert H.mood_or_default("bukan-suasana") == H.DEFAULT_MOOD
    assert H.mood_or_default("sedih") == "sedih"


def test_scene_effects_follow_the_mood():
    assert 'class="rain"' in H.scene_html("sedih") and 'class="flies"' not in H.scene_html("sedih")
    assert 'class="flies"' in H.scene_html("rindu") and 'class="rain"' not in H.scene_html("rindu")
    assert "--sky-top:#" in H.scene_html("semangat")
    assert "<svg" in H.scene_html("budi") and "<script" not in H.scene_html("budi")


def test_the_scene_is_drawn_in_code_with_nothing_loaded_from_outside():
    html = H.scene_html("rindu") + H.HERO_CSS
    assert not re.search(r"https?://", html.replace("http://www.w3.org", ""))
    assert "url(http" not in html and "<img" not in html


def test_verse_marks_the_rhyming_words_and_the_two_halves():
    html = H.verse_html(FOUR, "Rima a-b-a-b", "Rindu")
    assert html.count('class="vl pb"') == 2 and html.count('class="vl mk"') == 2
    assert html.count('class="ra"') == 2 and html.count('class="rb"') == 2
    assert '<span class="ra">talam</span>,' in html and '<span class="rb">jauh</span>.' in html
    assert "suasana rindu" in html and "maksud" in html


def test_no_rhyme_highlight_when_there_is_no_rhyme():
    html = H.verse_html(FOUR, "Tiada rima", "Rindu")
    assert 'class="ra"' not in html and 'class="rb"' not in html


def test_verses_without_four_lines_are_shown_plainly():
    html = H.verse_html(["Satu baris sahaja,", "Dua baris."], "Rima a-b-a-b")
    assert html.count('class="vl') == 2 and 'class="ra"' not in html and "vsep" not in html


def test_verse_text_is_escaped():
    html = H.verse_html(["<script>alert(1)</script> tinggi,", "b", "c", "<img src=x onerror=1> hari."], "Rima a-b-a-b", "<b>x</b>")
    assert "<script" not in html and "<img" not in html and "&lt;script&gt;" in html


def test_pick_cycles_and_handles_nothing():
    results = [{"lines": ["a"], "id": i} for i in range(3)]
    assert [H.pick(results, n)["id"] for n in range(5)] == [0, 1, 2, 0, 1]
    assert H.pick([], 3) is None and H.pick([{"lines": []}], 0) is None


# ---- the page ---------------------------------------------------------------------------------
@pytest.fixture()
def home(temp_db, monkeypatch):
    from ui import state as S

    monkeypatch.setenv("PIRS_USE_DENSE", "0")
    for i in range(12):
        temp_db.add_pantun({
            "tajuk": f"P{i}", "tema": "rindu", "era": "Tradisional", "sumber": "ujian",
            "pembayang": f"Burung terbang nombor {i}, / Hinggap di dahan kayu {i};",
            "maksud": f"Hati rindu pada kekasih {i}, / Jauh di mata dekat di hati {i}."}, verified=True)
    S.get_engine.clear()
    S.get_engine()
    yield
    S.get_engine.clear()


def _page():
    return AppTest.from_file(HOME, default_timeout=120).run()


def test_home_page_loads_with_a_verse_from_the_database(home):
    at = _page()
    assert not at.exception
    html = " ".join(m.value for m in at.markdown)
    assert "Setiap rasa" in html and 'class="verse"' in html and 'class="scene"' in html
    assert "12 pantun dalam koleksi" in html


def test_choosing_a_mood_changes_the_scene(home):
    at = AppTest.from_file(HOME, default_timeout=120)
    at.session_state["mood"] = "sedih"
    at.run()
    html = " ".join(m.value for m in at.markdown)
    assert not at.exception and 'class="rain"' in html and "Hujan turun" in html


def test_pantun_lain_moves_to_another_verse(home):
    at = _page()
    first = [m.value for m in at.markdown if 'class="verse"' in m.value][0]
    at.button(key="again").click().run()
    second = [m.value for m in at.markdown if 'class="verse"' in m.value][0]
    assert at.session_state["roll"] == 1 and first != second


def test_the_hero_save_button_saves_and_unsaves(home):
    at = _page()
    key = [b.key for b in at.button if b.key and b.key.startswith("hero_save_")][0]
    at.button(key=key).click().run()
    assert len(at.session_state["saved"]) == 1
    at.button(key=key).click().run()
    assert at.session_state["saved"] == []
