# Running PIRS on PostgreSQL

By default PIRS uses SQLite (`data/pirs.db`). To use PostgreSQL instead, set `PIRS_DB_URL`. No code changes are needed. The tables are created on first start, and the dataset in `data/Dataset/` is imported when the `pantun` table is empty.

## 1. Start PostgreSQL

With Docker:

```bash
docker compose up -d
docker compose ps        # wait until the db service is "healthy"
```

This starts PostgreSQL 16 with database `pirs`, user `pirs`, and the password `pirs_dev_password`. To use another password, set `PIRS_DB_PASSWORD` in your shell before `docker compose up`.

Without Docker, install PostgreSQL 14 or newer, then create a database and a user:

```sql
CREATE USER pirs WITH PASSWORD 'choose-a-password';
CREATE DATABASE pirs OWNER pirs;
```

## 2. Point the app at it

Add this line to your `.env` (create it from `.env.example` if needed):

```
PIRS_DB_URL=postgresql+psycopg2://pirs:pirs_dev_password@localhost:5432/pirs
```

Use the password you chose. The driver `psycopg2-binary` is already in `requirements.txt`.

## 3. Start the app

```bash
python -m streamlit run app.py
```

On the first start the app creates the tables and imports the dataset. In testing against PostgreSQL 16, importing the 9,764 pantun took a few seconds.

## Moving existing SQLite data

The data in `data/pirs.db` is not copied automatically. Admin changes made in SQLite (verified flags, deletions, added pantun) stay in that file. If you need them in PostgreSQL, export the `pantun` table from SQLite and import it with `psql \copy`, or ask the data owner to write a one-off script.

## Checking the connection

```bash
python -m database.db
```

This prints the database summary, including the number of pantun and the backend in use.

## Stopping and resetting

```bash
docker compose stop      # stop, keep data
docker compose down -v   # stop and delete all data
```

## Notes

- The compose file is for local development only. It uses a simple default password. Do not use it as is on a shared server.
- Never commit your `.env` file.
