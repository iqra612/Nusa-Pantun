# PIRS — Khazanah Pantun Melayu

**Pantun Information Retrieval System (PIRS)** is a web-based semantic search repository for traditional Malay *pantun*. Users search with natural-language sentences, moods, emotions, or keywords (up to 500 characters) and receive ranked pantun, each with an explanation of why it matched.

Built by Nusa Digital Solutions Sdn. Bhd. for a university library.

- **Stack:** Python, Streamlit, PostgreSQL, Sentence-BERT, LightGBM, SHAP
- **Context for AI sessions:** see [`CLAUDE.md`](CLAUDE.md)
- **Interfaces between modules:** see [`INTERFACE_CONTRACT.md`](INTERFACE_CONTRACT.md)

---

## Team and module ownership

| Member | Role | Owns |
|---|---|---|
| Iqra Izz | Project Manager & Lead Systems Analyst | Root files (`app.py`, `README.md`, `INTERFACE_CONTRACT.md`, `CLAUDE.md`, `requirements.txt`), project scope, sign-off on contract changes |
| Muhaimin | Data Engineer & System Architect | `database/`, `data/` |
| Aidil Haqkim | Lead AI & Machine Learning Engineer | `ml_engine/` |
| Muhammad Nabil | Full-Stack Developer & UI/UX Specialist | `ui/`, `pages/` |

Work inside your own module. If you need something from another module, check `INTERFACE_CONTRACT.md` first. If it is not covered there, ask the owner or open a PR that changes the contract.

---

## Local setup

### Prerequisites

- Python 3.11 or newer
- Git
- PostgreSQL is optional. The app uses SQLite by default. See [`docs/POSTGRESQL.md`](docs/POSTGRESQL.md) to use PostgreSQL.

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/iqra612/Nusa-Pantun.git
cd Nusa-Pantun

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the app
python -m streamlit run app.py
```

Then open http://localhost:8501. On the first start the app creates its database from the spreadsheets in `data/Dataset/`.

Notes:

- `sentence-transformers` installs PyTorch, which is a large download. The first semantic search also downloads a language model (about 470 MB) and takes about a minute to index the pantun. Later starts are fast. To skip this and use word-based search only, set `PIRS_USE_DENSE=0` in your environment or in `.env`. Semantic search is noticeably better. See [`docs/SEARCH_QUALITY.md`](docs/SEARCH_QUALITY.md).
- `.env` is optional. To change settings, copy `.env.example` to `.env` and edit it. Never commit `.env`.
- The app always uses the light cream and green theme (`.streamlit/config.toml`), even if your computer is in dark mode.
- `data/pirs.db` (the live database) is git-ignored. The dataset in `data/Dataset/` is tracked.

### Admin login

The Admin page needs an administrator account. Create it once, in a terminal in the project folder (with the virtual environment active):

```bash
python -m database.setup_admin
```

It asks for a username (press Enter for `admin`) and a password, and saves them in the `.env` file (the password only as a hash). Restart the app, open **Admin**, and log in. Run the command again any time to change the password.

That owner account is always an administrator. It can create more users in the Admin page, with these roles:

| Role | Can do |
|---|---|
| Pentadbir (admin) | Everything, including users and the audit log |
| Kurator (curator) | Verify pantun, accept theme suggestions, view usage |
| Pemuat naik (uploader) | Add pantun and import CSV files |

Every admin action is recorded in the audit log.

### Reader accounts

Anyone can search without an account. Readers who want to keep a list of favourite pantun can register on the **Daftar** page (a username and a password; no e-mail). Their saved pantun are stored in the database and come back whenever they log in.

- A guest can still save pantun during a visit. They move into the account when the guest registers or logs in.
- Logging out clears everything personal from the browser session, because library computers are shared.
- Passwords are stored only as hashes. Reader accounts are separate from staff accounts, so a reader can never open the Admin page.
- There is no e-mail, so a lost password cannot be recovered by the reader. An administrator resets it in Admin, Pengguna tab, Akaun pembaca.
- A reader can change their password and delete their account and saved list on the **Akaun** page.

### Cleaning up the data (Admin)

- **Urus data → Pantun berulang:** lists pantun that appear twice and merges them (an administrator ticks a box first). The merge keeps the oldest entry and combines the themes and sources.
- **Cadangan tema:** suggests a theme for pantun that have none. About two thirds of the suggestions are right, so a curator ticks the ones to keep. See [`docs/SEARCH_QUALITY.md`](docs/SEARCH_QUALITY.md).
- Before the merge or a theme save, the app copies the database to `data/backups/`. These copies are git-ignored. After a merge the search index rebuilds, which takes about a minute with the language model on.
- With PostgreSQL there is no automatic backup. Run `pg_dump` yourself first.

### Putting it online

[`docs/DEPLOY.md`](docs/DEPLOY.md) is a step-by-step guide: a hosted PostgreSQL database for the data, and a hosting service for the program. Three commands help:

- `python -m database.check_setup` checks your database address, dataset, admin account and language-model setting, and says what to fix.
- `python -m database.setup_admin --print` prints the admin lines to paste into the host's Secrets panel.
- `requirements-lite.txt` leaves out the language model for small hosts (set `PIRS_USE_DENSE = "0"`).

### Running the tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

The same tests run automatically on GitHub for every pull request.

---

## Git workflow

`main` is the protected, always-working branch. Nobody commits directly to it.

### Daily routine

```bash
# Start of day: update main
git checkout main
git pull origin main

# Start a feature branch for your task
git checkout -b feature/<module>-<short-description>
# Examples:
#   feature/database-create-pantuns-table
#   feature/ml-lightgbm-ranker
#   feature/ui-search-results-cards
#   feature/pages-saved-poems-filters

# Work, then commit in small steps
git add <files>
git commit -m "Short imperative summary"

# Push your branch
git push -u origin feature/<module>-<short-description>
```

Then open a Pull Request into `main` on GitHub.

### Do not upload files through the GitHub website

Do not use "Add file → Upload files" on GitHub. It skips review and leaves your local copy out of date. Always change code with `git` as shown above.

### Getting the latest code

If your local copy seems out of date, run:

```bash
git checkout main
git pull origin main
```

Do not download a ZIP of the repository. It is not updated by `git pull`.

### Data files are not in Git

The live database (`data/pirs.db`, `data/pirs_backup.db`) is git-ignored. Each person keeps their own copy. The dataset in `data/Dataset/` is tracked.

**Before pulling:** copy your existing `data/pirs.db` to a safe folder outside the repo if it holds changes you want to keep (admin edits, saved feedback). Git may delete it when it updates the folder. After pulling, copy it back into `data/`.

### Rules

1. **One branch per task.** Name it `feature/<module>-<short-description>`.
2. **Never commit directly to `main`.**
3. **Keep PRs small.** Aim for one logical change per PR, ideally under 400 lines.
4. **Get at least one review.** Reviewers must be from another module when the change touches a shared interface.
5. **Interface changes need everyone affected to approve.** If a change touches `INTERFACE_CONTRACT.md`, tag every owner and consumer listed in it.
6. **Sync often.** Run `git pull origin main` (or rebase onto it) at least once a day to avoid large merge conflicts.
7. **Never commit secrets or data.** Do not commit `.env`, full datasets, or model files. Check `git status` before every commit.
8. **Keep `main` green.** The app must start with `streamlit run app.py` before a PR is merged.
9. **Delete merged branches** after the PR is merged.

### Commit messages

- Use the imperative mood: `Add pantuns table migration`, not `Added` or `Adds`.
- Keep the first line under 72 characters.
- Add a body when the reason for the change is not obvious.

---

## Project layout

```
Nusa-Pantun/
├── app.py                  # Streamlit entry point and navigation
├── CLAUDE.md               # AI session context
├── INTERFACE_CONTRACT.md   # Cross-module interface spec
├── README.md
├── requirements.txt        # Pinned dependencies
├── requirements-dev.txt    # Adds pytest
├── docker-compose.yml      # Optional local PostgreSQL
├── requirements-lite.txt   # Without the language model, for small hosts
├── .env.example
├── .streamlit/config.toml  # Light theme
├── .github/workflows/      # Automated tests
├── database/               # Database access, login and roles (Muhaimin)
├── ml_engine/              # Embeddings, ranking, SHAP, rhyme, theme suggestions (Aidil)
├── ui/                     # Shared Streamlit components and theme (Muhammad Nabil)
├── pages/                  # Streamlit pages (Muhammad Nabil)
├── data/                   # Dataset/, relevance_labels.csv; the live database is git-ignored
├── docs/                   # PostgreSQL guide, search quality report
└── tests/                  # Automated tests
```
