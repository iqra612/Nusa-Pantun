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


class _FakeEmbedder:
    """Turns text into a vector of word counts, so texts that share words are similar."""
    VOCAB = ["maaf", "ampun", "kasih", "cinta", "ilmu", "burung", "terbang", "nasi", "meja"]

    def encode(self, texts):
        import numpy as np

        out = np.array([[t.lower().count(w) for w in self.VOCAB] for t in texts], dtype=float) + 1e-6
        return out / np.linalg.norm(out, axis=1, keepdims=True)

    encode_cached = encode


def _model_df():
    return pd.DataFrame({
        "id": [1, 2, 3, 4],
        "pembayang": ["Burung terbang tinggi,"] * 4,
        "maksud": ["Maaf dan ampun dipinta.", "Burung terbang nasi meja.", "Cinta dan kasih sayang.", "Maaf dipinta."],
        "tema": ["", "", "", "Nasihat"],
    })


def test_model_suggestions_cover_only_untagged_rows():
    from ml_engine.tagging import suggest_with_model

    out = suggest_with_model(_model_df(), _FakeEmbedder(), min_score=0.0)
    assert sorted(out["id"]) == [1, 2, 3]
    assert list(out.columns) == ["id", "suggested", "score", "words"]
    assert out.set_index("id").loc[1, "suggested"] == "maaf"
    assert out.set_index("id").loc[3, "suggested"] in {"cinta", "keluarga"}


def test_model_suggestions_respect_the_threshold():
    from ml_engine.tagging import suggest_with_model

    assert suggest_with_model(_model_df(), _FakeEmbedder(), min_score=5.0).empty


def test_model_suggestions_with_nothing_untagged():
    from ml_engine.tagging import suggest_with_model

    df = _model_df().assign(tema="Nasihat")
    assert suggest_with_model(df, _FakeEmbedder()).empty
