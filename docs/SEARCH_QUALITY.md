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

## Theme suggestions for untagged pantun

1,722 pantun have no theme. The Admin tab "Cadangan tema" suggests one of the 18 themes for each. Suggestions are always confirmed by a person; they are never applied automatically.

How well do they work? I read two random samples of 40 untagged pantun and picked the themes that fit (an empty answer when none of the 18 fits). The labels were written by an AI assistant, so treat the numbers as a guide. The settings were chosen using the first sample, and the second sample was labelled afterwards and not used for tuning.

| Method | Right, sample 1 | Right, fresh sample 2 |
|---|---|---|
| Word lists only | 11 of 22 (50%) | 8 of 22 (36%) |
| Language model plus word lists, score of 0.55 or more | 13 of 16 (81%) | 12 of 21 (57%) |

My first measurement of the combined method said 87%. That number came from the same sample I tuned on, and the fresh sample shows it was too optimistic. The honest figure is roughly two thirds right overall, with one third needing a correction. For that reason the Admin tab ranks suggestions by confidence and asks the curator to tick each one, instead of offering a bulk "accept all".

Also worth knowing: the existing `tema` values in the data cannot be used to test the suggestions. Most are labels for a whole book (for example "Agama, Nasihat, Adat, Filsafat"), not themes for a single verse.

## Duplicate pantun

After the importer removes exact copies, 5 groups remain that differ only in punctuation or line breaks. They are the same pantun printed in two books, each with its own source and theme label. The Admin tab "Urus data" lists them and can merge each group: the oldest entry is kept, the other entry's theme and source are added to it, and any reader's saved copy moves to the kept pantun. A backup of the database is made first. Run on the real data, 9,764 pantun become 9,759 with no duplicates left.
