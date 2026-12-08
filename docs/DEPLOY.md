# Putting PIRS online

This guide puts the app on the internet so people can use it from a link. The program runs on a hosting service, and all the data (pantun, reader accounts, saved lists, staff accounts, audit log) lives in a separate **PostgreSQL** database. The examples use Streamlit Community Cloud for the program and any hosted PostgreSQL for the data. Other hosts work the same way: they need to run `streamlit run app.py` and accept the settings below.

## What I tested, and what I did not

- **Tested:** the app starting on an empty PostgreSQL 16 database, creating its tables, importing all 9,764 pantun, and taking its settings only from a secrets file. The admin could log in, a reader could register and save a pantun, and everything was stored in PostgreSQL. I also tested the check command (`python -m database.check_setup`).
- **Not tested:** any real hosting company. Their screens change, so use their current instructions for the clicking, and use this guide for what to enter.

## Before you start

You need a GitHub account with this repository (you have it), and an account with a hosting service and with a PostgreSQL provider. Many providers have free plans. Check their current limits yourself.

## Step 1: Create the database

1. At your PostgreSQL provider, create a new, **empty** database.
2. Copy its connection address. It looks like this:

   ```
   postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require
   ```

3. If the password contains special characters, they must be written in percent-encoded form inside the address, for example `@` becomes `%40` and `/` becomes `%2F`. Most providers give you an address that is already correct. If you typed it yourself and it fails, this is the usual reason.
4. Keep `?sslmode=require` at the end if your provider needs it. Most online databases do.

You do not need to create any tables. The app creates them.

## Step 2: Try the settings from your own computer

This catches mistakes before you deploy.

1. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` (that file is ignored by git, so it can never be committed by accident).
2. Put your database address in `PIRS_DB_URL`.
3. Create the admin password lines (see Step 3) and paste them in.
4. Run:

   ```bash
   python -m database.check_setup
   ```

   Each line says OK, PERHATIAN (a warning to read), or MASALAH (a problem to fix). It never prints your password.

5. Optional: run `python -m streamlit run app.py` once. The first start fills the database, so the first online visitor doesn't have to wait for it.

## Step 3: Create the admin password for the host

An online app has no `.env` file, so the admin account goes in the host's Secrets panel. In a terminal:

```bash
python -m database.setup_admin --print
```

Answer the username and password questions. It prints two lines, `PIRS_ADMIN_USER = '...'` and `PIRS_ADMIN_PASSWORD_HASH = '...'`, and writes nothing. The password itself is never shown or stored, only its hash. Keep these two lines for Step 5. To change the admin password later, run it again and replace the two lines in the Secrets panel.

## Step 4: Choose between the language model and word matching

| | Language model (`PIRS_USE_DENSE = "1"`) | Word matching only (`PIRS_USE_DENSE = "0"`) |
|---|---|---|
| Search accuracy (my test, 23 queries) | precision at 5 is 0.87 | 0.75 |
| Memory the app needs (I measured) | about 1.4 GB, plus the web server | about 300 MB |
| Time to start | about 10 s; about 50 s when the search index has to be built again | about 2 s |
| Extra download | about 470 MB model on every fresh start | none |

Streamlit Community Cloud's documentation lists a memory cap of about 2.7 GB per app (a figure dated February 2024; older sources said 1 GB, and the platform says limits can change without notice). It also puts apps to sleep after 12 hours without visitors. The first person to open a sleeping app waits while the model and search index load, which can take about a minute. Check the [current limits](https://docs.streamlit.io/knowledge-base/deploy/resource-limits) before you choose.

- If your host gives 2 GB or more, use the language model.
- If it is smaller, or the app shows "This app has gone over its resource limits", use word matching: set `PIRS_USE_DENSE = "0"`, and make the host install `requirements-lite.txt` (it leaves out the very large PyTorch download). On Streamlit Community Cloud the host installs `requirements.txt` from the repository, so make a branch for deploying:

  ```bash
  git checkout -b deploy-lite
  cp requirements-lite.txt requirements.txt
  git commit -am "Deploy without the language model"
  git push -u origin deploy-lite
  ```

  Then deploy that branch instead of `main`.

## Step 5: Deploy

On Streamlit Community Cloud:

1. Sign in with GitHub and choose **Create app** (or **New app**).
2. Repository: `iqra612/Nusa-Pantun`. Branch: `main` (or `deploy-lite`). Main file: `app.py`.
3. In the advanced settings, choose Python 3.11 or newer, and paste your secrets into the Secrets box:

   ```toml
   PIRS_DB_URL = "postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require"
   PIRS_USE_DENSE = "1"
   PIRS_ADMIN_USER = 'admin'
   PIRS_ADMIN_PASSWORD_HASH = 'pbkdf2$...'
   ```

   Use the two admin lines from Step 3. Keep the single quotes around the hash, because it contains `$` characters. Streamlit's documentation says top-level secrets are also available as environment variables. A forum report says one went missing, so the app also copies them across itself.
4. Deploy and wait. The first start installs the packages, creates the tables, and imports the dataset.

## Step 6: Check it works

1. Open the app address. The sidebar should say "Tetamu. Disimpan: 0 pantun. Versi: ..." and the home page should load.
2. Open **Admin** and log in with the username and password from Step 3.
3. Register a test reader on **Daftar**, save a pantun, log out, and log in again. The saved pantun should still be there.
4. Delete the test reader under Admin → Pengguna → Akaun pembaca.
5. Do your data clean-up in Admin now (merge duplicates, review theme suggestions), on the online database.

## Keeping it running

- **Updating:** push to the branch you deployed. The host normally redeploys on its own. If it does not, use its reboot option.
- **Backups:** the app's automatic backup only works for the laptop database. For PostgreSQL, switch on your provider's backups, and take a copy yourself now and then:

  ```bash
  pg_dump "postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require" > pirs_backup.sql
  ```

  Do this before merging duplicates or bulk changes.
- **Lost reader passwords:** readers have no e-mail, so an administrator resets their password in Admin → Pengguna → Akaun pembaca.
- **Privacy:** the About page says what is stored. Have the library confirm that wording before you publish.
- **Costs and limits:** free plans change. Check how long your provider keeps a database that nobody uses, and how much data it allows.

## If something goes wrong

| What you see | What to try |
|---|---|
| "This app has gone over its resource limits" | Switch to word matching (Step 4). |
| "Tidak dapat bersambung ke pangkalan data" in the check | Check the address, special characters in the password (Step 1), and `?sslmode=require`. |
| Admin page says the admin account is not created | The two admin lines are missing from Secrets, or the host was not rebooted after you added them. |
| The first visit after a quiet period is slow | The app was asleep and is loading the model. Word matching starts faster. |
| Tables or pantun missing | Run `python -m database.check_setup` from your computer with the same address. |
