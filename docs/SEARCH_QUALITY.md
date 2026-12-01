# Search quality

This page explains how search quality is measured and what the current numbers mean.

## Labelled queries

`data/relevance_labels.csv` holds 184 rated pairs for 23 queries. Each row is `query, pantun_id, relevance`:

- `2`: the pantun clearly expresses what the query asks for.
- `1`: the pantun is partly related.
- Pairs that are not listed count as `0`.

The queries are natural Malay sentences about common themes: longing, failure and encouragement, gratitude, teachers, parents, patience, travel for work, festive greetings, love, welcoming guests, patriotism, pride, knowledge, loyalty, community, humour, culture, hopes and prayers, and the environment.

### How the labels were made

For each query, the top 8 results from word-only search and the top 8 from semantic search were pooled. The ratings were then written by reading each pantun. **The ratings were written by an AI assistant, not by a Malay-language curator.** Treat them as a starting set. A human reviewer should check them and correct any rating that is wrong.

A query with no relevant pantun in its pool ("perpisahan dengan teman sekolah") was left out.

## Running the measurement

```bash
python -m ml_engine.run_eval --dense        # word similarity vs the current ranker
python -m ml_engine.run_eval --dense --cv   # also train on some queries, test on others
```

Semantic (`--dense`) mode downloads a Sentence-BERT model on first use. Without `--dense`, only word-based matching is used.

## Results (23 queries, top 5)

| Method | Precision@5 | NDCG@5 |
|---|---|---|
| Word similarity only | 0.739 | 0.729 |
| Current ranker, word-based features only | 0.748 | 0.734 |
| Current ranker with Sentence-BERT | **0.870** | **0.846** |
| LightGBM trained on these labels (cross-validated), with Sentence-BERT | 0.800 | 0.794 |

What this shows:

1. **Semantic search clearly helps.** Turning on Sentence-BERT raised precision at 5 from 0.74 to 0.87.
2. **Training the ranker on 23 queries does not help.** The cross-validated trained model scored lower than the untrained one. The labelled set is too small. `ui/state.py` trains automatically when `data/relevance_seed.csv` exists, so the labels live in a differently named file. Do not rename them to `relevance_seed.csv` until there are many more rated queries.

## Limits of these numbers

- **Small sample.** 23 queries is enough to see a large difference, not a small one.
- **Pooling bias.** Only pantun that the two search methods ranked highly were rated. A pantun that both missed could be relevant and is counted as `0`.
- **AI-written ratings.** See above.
- **Empty field.** The `makna` (meaning) column is empty for every pantun, so search cannot use it yet. Filling it in is likely to improve results further.

## Next steps

1. Have a Malay-language curator review and correct the ratings.
2. Add at least 100 more queries, written by library users.
3. Fill in `makna` for as many pantun as possible, starting with the most-searched themes.
4. Rerun `--cv`. Only turn on training if it beats the untrained ranker.
