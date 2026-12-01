"""Suggest themes (tema) for pantun that have none.

Each theme in ml_engine/lexicon.py has a list of signal words. A pantun's words are stemmed and
compared with every theme's stems:

- A matching word in the maksud (closing lines) counts 2, in the pembayang 1.
- Words that appear in many pantun (such as "orang" or "hati") count for less, so they cannot
  decide a suggestion on their own. The weights come from the corpus passed in.

Suggestions are for a curator to confirm in the Admin page. They are never saved automatically.
The existing tema values in the data cannot be used to test them: most are collection-level labels
(for example "Agama, Nasihat, Adat, Filsafat"), not per-verse themes.
"""
import pandas as pd

from .lexicon import THEME_STEMS
from .preprocess import tokenize

MIN_SCORE = 1.6  # one normal-weight maksud word (2 x 0.8) is enough; one pembayang word is not

# The stemmer turns "makan" (to eat) into "mak", the same as the family word "mak" (mother).
# Stems like this cannot be told apart, so they are ignored when suggesting themes.
AMBIGUOUS_STEMS = {"mak"}


def stem_weights(df: pd.DataFrame) -> dict[str, float]:
    """Weight of each theme stem: 1.0 for rare words, falling toward 0.15 for very common ones."""
    texts = [set(tokenize(f"{p or ''} {m or ''}")) for p, m in zip(df["pembayang"], df["maksud"])]
    n = max(len(texts), 1)
    stems = {s for group in THEME_STEMS.values() for s in group}
    return {s: max(0.15, 1.0 - 4.0 * sum(s in t for t in texts) / n) for s in stems}


def suggest_tags(pembayang: str, maksud: str, weights: dict[str, float] | None = None,
                 top: int = 2, min_score: float = MIN_SCORE) -> list[dict]:
    """Return up to `top` themes as [{"tema", "score", "words"}], best first."""
    w = weights or {}
    pb = set(tokenize(pembayang or "")) - AMBIGUOUS_STEMS
    mk = set(tokenize(maksud or "")) - AMBIGUOUS_STEMS
    scored = []
    for tema, stems in THEME_STEMS.items():
        in_mk, in_pb = mk & stems, (pb & stems) - mk
        score = sum(2 * w.get(s, 1.0) for s in in_mk) + sum(w.get(s, 1.0) for s in in_pb)
        if score >= min_score:
            scored.append({"tema": tema, "score": round(score, 2), "words": sorted(in_mk | in_pb)})
    scored.sort(key=lambda s: (-s["score"], s["tema"]))
    return scored[:top]


def suggest_for_untagged(df: pd.DataFrame, top: int = 2, min_score: float = MIN_SCORE) -> pd.DataFrame:
    """Suggestions for every row whose tema is empty. Columns: id, suggested, score, words."""
    weights = stem_weights(df)
    empty = df["tema"].fillna("").astype(str).str.strip() == ""
    rows = []
    for r in df[empty].itertuples():
        sug = suggest_tags(r.pembayang, r.maksud, weights, top=top, min_score=min_score)
        if sug:
            rows.append({"id": int(r.id), "suggested": ", ".join(s["tema"] for s in sug),
                         "score": sug[0]["score"], "words": ", ".join(sug[0]["words"])})
    return pd.DataFrame(rows, columns=["id", "suggested", "score", "words"])
