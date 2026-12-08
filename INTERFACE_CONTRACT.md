# INTERFACE CONTRACT — PIRS

This document is the source of truth for interfaces between team modules. Version 0.5 describes the code on the `feature/data-cleanup` branch. Version 0.1 described a plan that was not built.

- **Owner:** Iqra Izz (Project Manager & Lead Systems Analyst)
- **Schema implementer:** Muhaimin (`database/`)
- **Engine implementer:** Aidil Haqkim (`ml_engine/`)
- **Consumers:** Muhammad Nabil (`ui/`, `pages/`)

**Change rule:** Any change to this file goes through a PR. All owners and consumers listed above must approve it before merging.

---

## 1. Database

Owned by `database/`. Defined with SQLAlchemy in `database/db.py`. The default backend is SQLite at `data/pirs.db`. PostgreSQL is used when `PIRS_DB_URL` is set. Tables are created by `init_db()`.

### 1.1 `pantun` table

```
id          INTEGER  PRIMARY KEY (autoincrement)
tajuk       VARCHAR(200)   -- title
pembayang   TEXT     NOT NULL   -- opening lines, joined with newlines
maksud      TEXT     NOT NULL   -- closing lines, joined with newlines
makna       TEXT               -- plain-language meaning (Maksud interpretation)
tema        VARCHAR(200)       -- comma-separated themes, e.g. "rindu, cinta"
era         VARCHAR(60)        -- e.g. "Klasik", "Moden"
sumber      VARCHAR(300)       -- source reference
lesen       VARCHAR(200)       -- licence
verified    BOOLEAN            -- curated by Admin; the search uses verified rows only
created_at  DATETIME
```

Field rules:

| Field | Rule |
|---|---|
| `pembayang`, `maksud` | Stored as written, with lines joined by newlines. The engine splits them into four lines. |
| `tema` | Comma-separated. The engine splits on commas. |
| `verified` | `load_pantun()` returns only verified rows by default. |
| Text fields | Cleaned by `_clean()`: lists are joined, `NaN` becomes an empty string, values are trimmed. |

### 1.2 `search_log` table

```
id, ts, query (TEXT, max 500 chars), n_results, top_pct, latency_ms
```

### 1.3 `feedback` table

```
id, ts, search_id, pantun_id, helpful (BOOLEAN)
```

### 1.4 `users` and `audit_log` tables

```
users:      id, username (unique), password_hash, role, active, created_at
audit_log:  id, ts, username, role, action, target, detail
```

- `role` is one of `admin`, `kurator`, `pemuat_naik`. What each role may do is defined in `database/auth.py` (`ROLES`).
- The owner account comes from `.env` (`PIRS_ADMIN_USER`, `PIRS_ADMIN_PASSWORD_HASH`) and is always an administrator. It is not stored in `users`.
- Passwords are stored only as PBKDF2 hashes. `audit_log.detail` must never contain a password or a hash.

### 1.4a `readers` and `reader_saved` tables

```
readers:       id, username (unique, lower case), password_hash, active, created_at, last_login
reader_saved:  id, reader_id, pantun_id, saved_at   (unique on reader_id + pantun_id)
```

- Readers are the public users who register to keep a saved list. They are separate from `users` (staff) and have no admin access.
- Deleting a pantun removes it from every saved list. Deleting a reader removes their saved list.
- Reader functions: `create_reader`, `get_reader`, `get_reader_by_id`, `touch_reader_login`, `set_reader_password`, `set_reader_active`, `delete_reader`, `list_readers`, `reader_saved_ids`, `reader_add_saved`, `reader_remove_saved`.
- Login and registration rules live in `database/auth.py`: `register_reader`, `login_reader`, `change_reader_password`, `username_problem`, `password_problem`.

### 1.5 Database functions (`database/db.py`)

| Function | Purpose |
|---|---|
| `init_db(seed=True)` | Create tables. If `pantun` is empty, import `data/Dataset/`. |
| `load_pantun(verified_only=True) -> DataFrame` | Read the corpus for the engine. |
| `add_pantun(record, verified=False) -> int` | Insert one row and return its id. |
| `bulk_add(df, verified=False) -> int` | Insert many rows. |
| `apply_changes(edited_df)` | Admin edits: set `verified`, or delete rows where `delete` is true. |
| `log_search(query, n_results, top_pct, latency_ms) -> int` | Record a search and return its id. |
| `log_feedback(search_id, pantun_id, helpful)` | Record a helpful or not-helpful vote. |
| `usage_stats() -> dict` | Totals for the Admin dashboard. |
| `database_info() -> dict` | Counts of total, verified, and unverified rows. |
| `update_tema(updates: dict[int, str]) -> int` | Set the tema of pantun. |
| `plan_changes(before, edited, can_verify, can_delete)` | Work out which admin edits a role may apply. Returns `(changes, verified_ids, deleted_ids)`. |
| `find_duplicates(df) -> DataFrame` | Pantun whose text matches once case and punctuation are ignored. |
| `plan_duplicate_merges(df) -> list[dict]` | For each duplicate group: keep the oldest id, merge the themes and sources. |
| `apply_duplicate_merges(plans) -> int` | Carry out the plan; move readers' saved lists and feedback to the kept pantun. |
| `backup_database() -> Path \| None` | Copy the SQLite database to `data/backups/`. Returns None on PostgreSQL. |
| `log_audit(username, role, action, target, detail)` | Record an admin action. |
| `recent_audit(limit) -> DataFrame` | Newest audit entries first. |
| `create_user`, `get_user`, `list_users`, `set_user_active` | Manage database users. |

### 1.6 Dataset import

`init_db()` reads `data/Dataset/` on first run. Supported formats are `.csv`, `.tsv`, `.xlsx`, `.xls`, `.json`, `.jsonl`, and `.parquet`. Rows that cannot be used are written to `data/pantun_import_review.csv`.

---

## 2. Search engine

Owned by `ml_engine/`. The public class is `PantunEngine`, in `ml_engine/pipeline.py`. It is exported from `ml_engine/__init__.py`.

```python
from ml_engine import PantunEngine

engine = PantunEngine(df, rel=None, use_dense=True)
result = engine.search(query, k=5, tema=None, era=None)
```

- `df`: the DataFrame returned by `database.db.load_pantun()`.
- `rel`: optional relevance labels, used to train the ranker. Format is set by `ml_engine/`.
- `use_dense`: `False` uses TF-IDF only and skips the Sentence-BERT model.

The app builds the engine once per process through `ui/state.get_engine()`.

### 2.1 Input

| Parameter | Type | Rules |
|---|---|---|
| `query` | `str` | Natural-language sentence, mood, or keywords. The engine tokenises it. |
| `k` | `int` | Number of results to return. Default 5. The UI requests 20. |
| `tema` | `str \| None` | Keep only pantun whose `tema` list contains this value. |
| `era` | `str \| None` | Keep only pantun whose `era` equals this value. |

### 2.2 Output

`search()` returns a plain `dict`.

```python
{
    "query": "saya rindu seseorang",
    "tokens": ["rindu", "seseorang"],
    "themes_detected": ["rindu"],
    "results": [
        {
            "rank": 1,
            "id": 412,                      # pantun.id
            "tajuk": "...",
            "lines": ["...", "...", "...", "..."],   # four lines
            "pembayang": "...",
            "maksud": "...",
            "makna": "...",
            "tema": ["rindu"],              # list, split from the comma-separated field
            "era": "Klasik",
            "sumber": "...",
            "match_pct": 39,                # int, 0 to 100
            "rhyme_label": "Tiada rima",
            "syllables": [9, 9, 9, 9],
            "explanation": {
                "base_pct": 12.0,           # model baseline, in percent
                "features": [               # sorted by abs(shap_pct), descending
                    {"name": "...", "label": "...", "value": 0.4, "shap_pct": 3.2}
                ],
                "keywords": [...]           # from Retriever.keyword_contributions()
            }
        }
    ],
    "weak": False,                          # True when the top match is below WEAK_MATCH_PCT
    "mode": {
        "semantic": "TF-IDF (tanpa embedding)",
        "ranker": "Linear + SHAP tepat",
        "corpus": 9764
    },
    "latency_ms": 42.0,
    "error": None                           # set only when the query has no usable words
}
```

### 2.3 Output rules

- `results` is ordered by `rank`, which follows `match_pct` descending.
- `weak` is `True` when there are no results or the top `match_pct` is below `WEAK_MATCH_PCT`.
- An empty or unusable query is not an exception. `results` is `[]` and `error` holds a message in Malay.
- `mode.ranker` says which ranker is active: `"LightGBM + TreeSHAP"` or `"Linear + SHAP tepat"`.

### 2.4 Search quality and open items

Measured with `python -m ml_engine.run_eval --dense` on 23 labelled queries (see `docs/SEARCH_QUALITY.md`):
precision at 5 is 0.74 for word similarity only and 0.87 with Sentence-BERT.

| # | Item | Status | Owner to decide |
|---|---|---|---|
| 1 | Training the ranker on the 23 labelled queries made results worse (0.80 against 0.87). `data/relevance_seed.csv` does not exist, so the app uses the untrained ranker. The labels are in `data/relevance_labels.csv`. | Open: needs about 100 more queries rated by people | Aidil |
| 2 | The labels were written by an AI assistant and need review by a Malay-language curator. | Open | Iqra, Aidil |
| 3 | The 500-character limit is enforced only by the search text boxes. `search()` does not check it. | Open | Aidil |
| 4 | Rhyme and syllable checks returned no result for any pantun because verse lines were split wrongly. | Fixed in 0.3 | |
| 5 | Sentence-BERT is optional. Without it, search quality drops to the word-only figure above. | Works; first use downloads about 470 MB | Aidil |
| 6 | The `makna` field is empty for all pantun, so search cannot use it yet. | Open: needs writing | Muhaimin |
| 7 | 5 groups of duplicate pantun (10 rows) are in the shipped data. The Admin data tab can merge them. | Tool ready: an administrator must run it on each database | Muhaimin |

---

## 3. Environment variables

Defined in `.env.example`. Read with `python-dotenv`.

| Variable | Default | Used by |
|---|---|---|
| `PIRS_DB_URL` | empty (SQLite at `data/pirs.db`) | `database/db.py` |
| `PIRS_USE_DENSE` | `1` | `ui/state.py` (set `0` for TF-IDF only) |
| `PIRS_EMBED_MODEL` | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` | `ml_engine/embedder.py` |
| `PIRS_SUCCESS_PCT` | `50` | `database/db.py` (usage dashboard) |
| `PIRS_ADMIN_USER` | `admin` | Admin login |
| `PIRS_ADMIN_PASSWORD_HASH` | empty | Admin login. Create with `python -m database.auth "password"`. |

`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, and `SECRET_KEY` from version 0.1 are not used by the code and have been removed from `.env.example`.

`PIRS_DB_PASSWORD` is read only by `docker-compose.yml` (default `pirs_dev_password`).

---

## 4. Version history

| Version | Date | Change | Approved by |
|---|---|---|---|
| 0.1 | 2026-11-20 | Initial draft (`pantuns` table and `search_pantun()` plan) | Iqra Izz |
| 0.2 | 2026-12-01 | Rewritten to match the code on `main`: `pantun` table, `PantunEngine.search()`, and open gaps | Pending: Iqra Izz, Muhaimin, Aidil Haqkim, Muhammad Nabil |
| 0.3 | 2026-12-01 | Added users and audit_log tables, roles, new database functions, search quality figures, and updated open items | Pending: Iqra Izz, Muhaimin, Aidil Haqkim, Muhammad Nabil |
| 0.4 | 2026-12-01 | Added reader accounts: `readers` and `reader_saved` tables and their functions | Pending: Iqra Izz, Muhaimin, Aidil Haqkim, Muhammad Nabil |
| 0.5 | 2026-12-08 | Duplicate merging and database backup functions; model-based theme suggestions (`ml_engine/tagging.py`) | Pending: Iqra Izz, Muhaimin, Aidil Haqkim, Muhammad Nabil |
