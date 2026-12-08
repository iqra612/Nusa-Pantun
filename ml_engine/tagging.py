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
import numpy as np
import pandas as pd

from .lexicon import THEME_DESCRIPTIONS, THEME_STEMS
from .preprocess import tokenize

MIN_SCORE = 1.6  # one normal-weight maksud word (2 x 0.8) is enough; one pembayang word is not

# With the language model, a pantun's score for a theme is its similarity to the theme description
# plus LEXICON_WEIGHT x the word-list score (capped at 4). Checked against hand-picked themes for
# two random samples of 40 untagged pantun (labels written by an AI assistant, so treat them as a
# guide): at or above CONFIDENT the suggestion was right 81% of the time on the first sample (the
# one the settings were tuned on) and 57% on a fresh sample, about 68% overall. The word list alone
# was right 50% and 36% of the time. Suggestions are for a curator to confirm, never to apply
# automatically. See docs/SEARCH_QUALITY.md.
LEXICON_WEIGHT = 0.1
CONFIDENT = 0.55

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


def suggest_with_model(df: pd.DataFrame, embedder, min_score: float = CONFIDENT) -> pd.DataFrame:
    """Better suggestions for untagged rows, using the Sentence-BERT model plus the word lists.

    One theme per pantun, and only when the combined score is at least `min_score`; otherwise the
    pantun is left alone. Columns: id, suggested, score, words.
    """
    empty = df["tema"].fillna("").astype(str).str.strip() == ""
    rows = df[empty]
    if rows.empty:
        return pd.DataFrame(columns=["id", "suggested", "score", "words"])
    themes = list(THEME_DESCRIPTIONS)
    theme_vecs = embedder.encode([THEME_DESCRIPTIONS[t] for t in themes])
    texts = [f"{r.maksud} {r.pembayang}".replace("\n", " ") for r in rows.itertuples()]
    sims = embedder.encode_cached(texts) @ theme_vecs.T
    weights = stem_weights(df)
    out = []
    for k, r in enumerate(rows.itertuples()):
        lex = {s["tema"]: s for s in suggest_tags(r.pembayang, r.maksud, weights, top=len(themes), min_score=0)}
        combined = np.array([sims[k, j] + LEXICON_WEIGHT * min(lex[t]["score"], 4.0) if t in lex else sims[k, j]
                             for j, t in enumerate(themes)])
        best = int(combined.argmax())
        if combined[best] >= min_score:
            out.append({"id": int(r.id), "suggested": themes[best], "score": round(float(combined[best]), 2),
                        "words": ", ".join(lex[themes[best]]["words"]) if themes[best] in lex else ""})
    return pd.DataFrame(out, columns=["id", "suggested", "score", "words"])
