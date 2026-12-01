import pandas as pd

from ml_engine.tagging import stem_weights, suggest_for_untagged, suggest_tags


def test_clear_theme_is_suggested():
    out = suggest_tags("Pucuk turi si pisang punti,", "Sepuluh jari meminta diri,\nMaaf dipinta terkasar kata.")
    assert out and out[0]["tema"] == "maaf"
    assert "maaf" in out[0]["words"]


def test_no_theme_words_gives_no_suggestion():
    assert suggest_tags("Lalu lorong lecah,", "Busuk kerbau seekor.") == []


def test_one_pembayang_word_is_not_enough():
    assert suggest_tags("Burung terbang rindu", "Makan nasi di meja") == []


def test_common_words_count_for_less():
    df = pd.DataFrame({"pembayang": ["orang itu pergi"] * 50, "maksud": ["orang datang"] * 50})
    weights = stem_weights(df)
    assert weights["orang"] < 0.5
    assert suggest_tags("a", "orang datang", weights) == []


def test_only_untagged_rows_are_suggested():
    filler = pd.DataFrame({"id": range(10, 40), "pembayang": ["Burung terbang tinggi,"] * 30,
                           "maksud": ["Makan nasi di meja."] * 30, "tema": ["Nasihat"] * 30})
    target = pd.DataFrame({
        "id": [1, 2],
        "pembayang": ["Burung terbang tinggi,", "Burung terbang tinggi,"],
        "maksud": ["Maaf dipinta, ampun dipohon.", "Maaf dipinta, ampun dipohon."],
        "tema": ["Nasihat", ""],
    })
    out = suggest_for_untagged(pd.concat([target, filler], ignore_index=True))
    assert list(out["id"]) == [2]
