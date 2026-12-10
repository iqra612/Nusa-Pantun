# CLAUDE.md — PIRS (Pantun Information Retrieval System)

Project context for Claude Code sessions. Read this before making changes.

## Project

- **Name:** PIRS — Khazanah Pantun Melayu
- **Client:** Nusa Digital Solutions Sdn. Bhd., for a university library
- **Goal:** A web-based semantic search repository for traditional Malay *pantun*. Users search with natural-language sentences, moods, emotions, or keywords (up to 500 characters) and get ranked pantun results, each with an Explainable AI explanation of why it matched.
- **Dataset:** 2,000+ pantun, curated and tagged through the Admin Portal.

## Tech stack

- Python
- Streamlit (web UI)
- PostgreSQL (database)
- Sentence-BERT (`sentence-transformers`) for semantic embeddings and retrieval
- LightGBM for relevance ranking
- SHAP for per-result feature contribution bars

## UI pages and theme

Theme: minimalist cream background with dark-green accents.

1. **Utama** (Home): natural-language search box and sample mood/intent suggestions.
2. **Carian Pantun** (Search Results): ranked cards showing match percentage, theme/era filters, *Maksud* (interpretation), SHAP feature contribution bar chart, and Save/Copy/Share buttons.
3. **Simpanan** (Saved Poems): bookmarked collection with theme/era filters and sorting.
4. **Tentang** and **Admin Portal**: role-based access control (RBAC) for uploading, curating, and tagging the pantun dataset.

## Domain notes

- A *pantun* is a traditional Malay quatrain.
- **Pembayang** (opening lines): imagery or a hint that sets up the verse. Usually the first two lines.
- **Maksud** (closing lines): the meaning the verse conveys. Usually the last two lines.
- Rhyme is typically a-b-a-b.
- Search should match on meaning (including *maksud*), not only on surface words in the *pembayang* imagery.

## Repository layout and team ownership

| Folder | Owner | Responsibility |
|---|---|---|
| `database/` | Muhaimin (Data Engineer & System Architect) | Schema, DB access layer, login and roles |
| `ml_engine/` | Aidil Haqkim (Lead AI & ML Engineer) | Sentence-BERT embeddings, LightGBM ranking, SHAP explanations, `search_pantun()` |
| `ui/` | Muhammad Nabil (Full-Stack Developer & UI/UX) | Streamlit UI components, theme, shared widgets |
| `pages/` | Muhammad Nabil (Full-Stack Developer & UI/UX) | Streamlit multipage views (Utama, Carian Pantun, Simpanan, Tentang, Admin) |
| `data/` | Muhaimin (data) | Dataset files. Full datasets are git-ignored. |
| Root (`app.py`, `INTERFACE_CONTRACT.md`, `README.md`, `requirements.txt`) | Iqra Izz (Project Manager & Lead Systems Analyst) | Entry point, contracts, project docs |

Iqra Izz: project management and lead systems analysis.

### Boundaries

- Work inside your own module folder. Changes to another member's folder go through that member, or through a PR they review.
- Cross-module interfaces are defined in `INTERFACE_CONTRACT.md`. Treat it as the source of truth. Change it only through a PR that everyone affected reviews.
- Do not commit secrets. `.env` is git-ignored. Only `.env.example` is tracked.

## Interface summary

Full details are in `INTERFACE_CONTRACT.md`.

- **Database** (`database/db.py`): SQLite by default, PostgreSQL when `PIRS_DB_URL` is set. Tables `pantun`, `search_log`, `feedback`, `users`, `audit_log`.
- **Search** (`ml_engine/pipeline.py`): `PantunEngine.search(query, k, tema, era) -> dict`, called through `ui/state.py`.
- **Reader accounts** (`database/auth.py`, `pages/login.py`, `register.py`, `account.py`): public users with a username and password. Their saved pantun live in the `reader_saved` table. Guests save in the session only. Logout clears the session.
- **Roles** (`database/auth.py`): `admin` (the `.env` owner), `kurator`, `pemuat_naik`. Permission checks run server-side in `pages/admin.py`.

## Working conventions

- Branch from `main`. Use `feature/<module>-<short-description>` branch names.
- Never commit directly to `main`. Open a PR and get at least one review. (Branch protection for `main` is set in GitHub Settings, not in code.)
- Run the app with `python -m streamlit run app.py` from the repository root.
- Run the tests with `python -m pytest -q` (install `requirements-dev.txt` first). `PIRS_USE_DENSE=0` skips the large embedding model. GitHub Actions runs the same tests on every PR.
- Keep dependencies pinned in `requirements.txt`. Add to it in the same PR that needs the package.
- Environment variables are read from `.env` (see `.env.example`). Python 3.11 or newer.
- The app uses the light cream and green theme (`.streamlit/config.toml`) regardless of the viewer's dark mode.
- `data/Dataset/` is tracked. `data/pirs.db` (the live database) and `data/cache/` are git-ignored.
- Hosting online: see `docs/DEPLOY.md`. Settings come from `.env` locally and from the host's Secrets panel online (`database/config.py` copies secrets into the environment). Database addresses may be written `postgres://` or `postgresql://`; `normalise_db_url` adds the psycopg2 driver. `python -m database.check_setup` checks a setup.
- The home page hero (`pages/home.py`, `ui/hero.py`) is a landscape drawn in SVG and CSS, with no image files. The visitor picks a mood (suasana) and the scene, the pantun shown (taken from the database through the search engine), and the colours all change. Home-only CSS is injected by that page and goes away when the visitor leaves it. Restart the app after editing `ui/hero.py`, because Streamlit keeps imported modules in memory.
- Every public page except Admin starts with `shell.page(title, subtitle, eyebrow)` from `ui/shell.py`: a dark glass version of the home page look, the landscape fixed behind the page (it follows the mood chosen on the home page), a banner, and hover and entrance animations. The shared CSS is injected by that call, so a page that does not call it (Admin, for now) keeps the cream look. Verse text is drawn with `components.verse_block` (dimmed pembayang, bright maksud, highlighted rhymes) and match scores with `components.ring_html`. Restart the app after editing `ui/shell.py` or `ui/hero.py`.
- Tests switch the language model off (`tests/conftest.py`), so they are fast and do not need the model installed.
- Search quality is measured with `python -m ml_engine.run_eval --dense` against `data/relevance_labels.csv`. See `docs/SEARCH_QUALITY.md` before changing the ranker. Training on the current labels makes results worse.
- The Admin page (`pages/admin.py`, `ui/admin_dash.py`) is a light bento dashboard: greeting header, a pill menu (`st.pills`, key `admin_section`) that shows one section at a time, and an overview with a work queue, an animated insight card, a 7-day usage chart, recent activity and recent searches. It uses `--ad-*` CSS variables and never calls `shell.page`. The menu only lists sections the role may use, and the page ignores any other section name, so permissions are still enforced on the server. Restart the app after editing `ui/admin_dash.py`.
- The sidebar is a floating glass panel (CSS in `ui/theme.py`, profile card from `theme.sidebar_profile` called by `app.py`). It sits over the full-screen background: the landscape on public pages, a plum and ember gradient behind Admin. Restart the app after editing `ui/theme.py`.
