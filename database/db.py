"""Database access for PIRS. Imports data/Dataset into an empty database."""
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import (Boolean, Column, DateTime, Float, Integer, MetaData,
                        String, Table, Text, UniqueConstraint, create_engine, delete,
                        func, insert, select, update)

VERSION = 'PIRS-db-complete-v6'
ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / 'data' / 'Dataset'
DB_PATH = ROOT / 'data' / 'pirs.db'
SUCCESS_PCT = float(os.getenv('PIRS_SUCCESS_PCT', '50'))
SUPPORTED_FORMATS = {'.csv', '.tsv', '.xlsx', '.xls', '.json', '.jsonl', '.parquet'}
COLUMNS = ['tajuk', 'pembayang', 'maksud', 'makna', 'tema', 'era', 'sumber', 'lesen']
meta = MetaData()
pantun = Table(
    'pantun', meta,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('tajuk', String(200)), Column('pembayang', Text, nullable=False),
    Column('maksud', Text, nullable=False), Column('makna', Text),
    Column('tema', String(200)), Column('era', String(60)),
    Column('sumber', String(300)), Column('lesen', String(200)),
    Column('verified', Boolean, default=False), Column('created_at', DateTime),
)
search_log = Table(
    'search_log', meta,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('ts', DateTime), Column('query', Text), Column('n_results', Integer),
    Column('top_pct', Float), Column('latency_ms', Float),
)
feedback = Table(
    'feedback', meta,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('ts', DateTime), Column('search_id', Integer),
    Column('pantun_id', Integer), Column('helpful', Boolean),
)
users = Table(
    'users', meta,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('username', String(80), unique=True, nullable=False),
    Column('password_hash', String(300), nullable=False),
    Column('role', String(30), nullable=False),
    Column('active', Boolean, default=True), Column('created_at', DateTime),
)
audit_log = Table(
    'audit_log', meta,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('ts', DateTime), Column('username', String(80)), Column('role', String(30)),
    Column('action', String(60)), Column('target', String(200)), Column('detail', Text),
)
readers = Table(
    'readers', meta,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('username', String(40), unique=True, nullable=False),  # stored in lower case
    Column('password_hash', String(300), nullable=False),
    Column('active', Boolean, default=True),
    Column('created_at', DateTime), Column('last_login', DateTime),
)
reader_saved = Table(
    'reader_saved', meta,
    Column('id', Integer, primary_key=True, autoincrement=True),
    Column('reader_id', Integer, nullable=False, index=True),
    Column('pantun_id', Integer, nullable=False),
    Column('saved_at', DateTime),
    UniqueConstraint('reader_id', 'pantun_id', name='uq_reader_saved'),
)
_engine = None


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _clean(value):
    if isinstance(value, (list, tuple, set)):
        return ', '.join(filter(None, (_clean(v) for v in value)))
    if isinstance(value, dict):
        return str(value)
    if value is None or pd.isna(value):
        return ''
    return str(value).strip()


def normalise_db_url(url: str | None) -> str | None:
    """Accept the address formats hosting services hand out.

    They give `postgresql://` or `postgres://`, but this project installs the psycopg2 driver, and
    SQLAlchemy does not pick it by default, so the driver is added. An address that already names a
    driver is left alone. Surrounding spaces and quotes, easy to paste by mistake, are removed.
    """
    if not url:
        return None
    url = url.strip().strip('"\'')
    for plain in ('postgres://', 'postgresql://'):
        if url.startswith(plain):
            url = 'postgresql+psycopg2://' + url[len(plain):]
            break
    return url or None


def get_engine():
    global _engine
    if _engine is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        url = normalise_db_url(os.getenv('PIRS_DB_URL')) or f'sqlite:///{DB_PATH.as_posix()}'
        kwargs = ({'connect_args': {'check_same_thread': False}}
                  if url.startswith('sqlite') else {'pool_pre_ping': True, 'pool_recycle': 300})
        _engine = create_engine(url, **kwargs)
    return _engine


def read_dataset_file(file):
    ext = file.suffix.lower()
    if ext in {'.csv', '.tsv'}:
        sep = '\t' if ext == '.tsv' else ','
        try:
            return pd.read_csv(file, sep=sep, encoding='utf-8-sig', keep_default_na=False)
        except UnicodeDecodeError:
            return pd.read_csv(file, sep=sep, encoding='cp1252', keep_default_na=False)
    if ext in {'.xls', '.xlsx'}:
        return read_excel_records(file)
    if ext in {'.json', '.jsonl'}:
        return pd.read_json(file, lines=(ext == '.jsonl'))
    if ext == '.parquet':
        return pd.read_parquet(file)
    raise ValueError(f'Unsupported file format: {ext}')


def _headers(df):
    df = df.copy()
    df.columns = [re.sub(r'[^\w]+', '_', str(c).strip().lower()).strip('_') for c in df.columns]
    return df


def _key(value):
    text = _clean(value)
    return re.sub(r'\.0$', '', text)


def read_excel_records(file):
    """Prefer explicitly separated verse sheets; join metadata from the main sheet."""
    sheets = pd.read_excel(file, sheet_name=None)
    main_name = next((n for n in sheets if n.strip().lower() == 'pantun'), next(iter(sheets)))
    main = _headers(sheets[main_name])
    # Known headerless workbook from the reported console output.
    if 'pantun' not in main and 'santun seni bicara' in file.stem.lower() and len(main.columns) == 5:
        main = pd.read_excel(file, sheet_name=main_name, header=None)
        main.columns = ['bil', 'pantun', 'kerat_code', 'asal', 'sumber']
    if 'pantun' not in main:
        return main
    if 'sumber' in main:
        sources = list(dict.fromkeys(v for v in main['sumber'].map(_clean) if v))
        fallback = sources[0] if len(sources) == 1 else file.stem
    else:
        fallback = file.stem
    if 'sumber' not in main:
        main['sumber'] = fallback
    else:
        main['sumber'] = main['sumber'].map(_clean).replace('', fallback)
    structured = []
    for name, frame in sheets.items():
        if not re.fullmatch(r'pantun\s*\d+\s*kerat', name.strip(), re.I):
            continue
        frame = _headers(frame)
        cols = sorted((c for c in frame if re.fullmatch(r'baris_?\d+', c)),
                      key=lambda c: int(re.search(r'\d+', c).group()))
        if not cols or len(cols) % 2 or 'bil' not in frame:
            continue
        if [int(re.search(r'\d+', c).group()) for c in cols] != list(range(1, len(cols)+1)):
            continue
        for row in frame.to_dict('records'):
            lines = [_clean(row.get(c)) for c in cols]
            if all(lines):
                middle = len(lines)//2
                structured.append((_key(row['bil']), '\n'.join(lines[:middle]), '\n'.join(lines[middle:]), _clean(row.get('tema'))))
    if not structured:
        return main
    ids = [x[0] for x in structured]
    if len(ids) != len(set(ids)):
        print(f'WARNING: {file.name}: repeated verse-sheet IDs; using main sheet')
        return main
    lookup = {k: (p,m,t) for k,p,m,t in structured}
    if 'bil' in main and main['bil'].map(_key).ne('').all() and main['bil'].map(_key).is_unique:
        main_ids = main['bil'].map(_key).tolist()
    elif set(ids) == {str(i) for i in range(1, len(main)+1)}:
        # Verify positional correspondence by comparing normalized full verses.
        norm = lambda t: re.sub(r'[^\w]+', '', t.casefold())
        matches = sum(norm(_clean(v)) == norm(' '.join(lookup[str(i)][:2]))
                      for i,v in enumerate(main['pantun'], 1))
        if matches / max(1, len(main)) < .90:
            print(f'WARNING: {file.name}: verse sheet alignment uncertain; using main sheet')
            return main
        main_ids = [str(i) for i in range(1, len(main)+1)]
    else:
        print(f'WARNING: {file.name}: no reliable verse-sheet alignment; using main sheet')
        return main
    main['pembayang'] = [lookup.get(k, ('','',''))[0] for k in main_ids]
    main['maksud'] = [lookup.get(k, ('','',''))[1] for k in main_ids]
    # Main sheet retains original theme and source; fill empty themes if possible.
    if 'tema' not in main:
        main['tema'] = ''
    main['tema'] = [_clean(t) or lookup.get(k, ('','',''))[2] for k,t in zip(main_ids, main['tema'])]
    print(f'{file.name}: used structured verse sheets for {sum(k in lookup for k in main_ids)}/{len(main)} rows')
    return main


def split_pantun(value):
    """Split explicit lines or punctuation; leave ambiguous rows for review."""
    def halves(lines):
        if len(lines) >= 2 and len(lines) % 2 == 0:
            m = len(lines)//2
            return '\n'.join(lines[:m]), '\n'.join(lines[m:])
        return '', ''
    if isinstance(value, (list, tuple)):
        return halves([_clean(v) for v in value if _clean(v)])
    text = _clean(value)
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.I)
    text = text.replace('\\r\\n', '\n').replace('\\n', '\n')
    lines = [v.strip() for v in text.splitlines() if v.strip()]
    if len(lines) > 1:
        return halves(lines)
    for sep in (' / ', ' | ', '|', '/'):
        if sep in text:
            parts = [v.strip() for v in text.split(sep) if v.strip()]
            if len(parts) >= 2 and len(parts) % 2 == 0:
                return halves(parts)
    # A single semicolon is the usual pembayang/maksud boundary.
    if text.count(';') == 1:
        p, m = (v.strip() for v in text.split(';', 1))
        if p and m:
            # Only infer comma-based line breaks when both halves agree.
            if p.count(',') == m.count(','):
                p = re.sub(r',\s*', ',\n', p)
                m = re.sub(r',\s*', ',\n', m)
            return p + ';', m
    if ';' not in text:
        # Questions sometimes mark the middle rather than a semicolon.
        q = re.split(r'(?<=[?!])\s+(?=\S)', text)
        if len(q) == 2 and q[0].count(',') == q[1].count(','):
            return tuple(re.sub(r',\s*', ',\n', v) for v in q)
        parts = [v.strip() for v in re.split(r'(?<=,)\s*', text) if v.strip()]
        if len(parts) in (2,4,6,8,10,12):
            return halves(parts)
    return '', ''


def preprocess_dataset(df, filename):
    df = df.copy()
    df.columns = [re.sub(r'[^\w]+', '_', str(c).strip().lower()).strip('_') for c in df.columns]
    if df.columns.duplicated().any():
        raise ValueError(f'{filename}: duplicate column names')
    print(f'{filename}: columns {df.columns.tolist()}')
    aliases = {
        'tajuk': ('title', 'judul', 'nama_pantun'),
        'pembayang': ('sampiran', 'pembayang_pantun'),
        'maksud': ('isi', 'isi_pantun'),
        'makna': ('meaning', 'explanation', 'huraian', 'penjelasan', 'maksud_pantun'),
        'tema': ('theme', 'category', 'kategori', 'jenis', 'tema_pantun'),
        'era': ('period', 'zaman'),
        'sumber': ('source', 'rujukan'),
        'lesen': ('license', 'licence'),
        'pantun': ('teks_pantun', 'pantun_penuh', 'pantun_lengkap', 'teks', 'poem', 'pantun_text', 'full_pantun'),
    }
    for target, alternatives in aliases.items():
        for alias in alternatives:
            if alias not in df.columns:
                continue
            if target not in df.columns:
                df[target] = df[alias]
            else:
                empty = df[target].map(_clean).eq('')
                df.loc[empty, target] = df.loc[empty, alias]
    line_cols = []
    for i in range(1, 5):
        candidates = (f'baris_{i}', f'baris{i}', f'line_{i}', f'line{i}', f'ayat_{i}', f'ayat{i}')
        line_cols.append(next((c for c in candidates if c in df.columns), None))
    has_lines = all(c is not None for c in line_cols)
    if not ({'pembayang', 'maksud'}.issubset(df.columns) or 'pantun' in df.columns or has_lines):
        raise ValueError(f'Unknown pantun layout. Available columns: {df.columns.tolist()}')
    rows, rejected = [], []
    rejected_records = []
    for pos, record in enumerate(df.to_dict('records'), start=2):
        row = {c: _clean(record.get(c)) for c in COLUMNS}
        for c in ('pembayang', 'maksud'):
            if isinstance(record.get(c), (list, tuple)):
                row[c] = '\n'.join(_clean(v) for v in record[c] if _clean(v))
        if not row['pembayang'] or not row['maksud']:
            p, m = split_pantun(record.get('pantun'))
            if not p and has_lines:
                parts = [_clean(record.get(c)) for c in line_cols]
                if all(parts):
                    p, m = split_pantun(parts)
            row['pembayang'] = row['pembayang'] or p
            row['maksud'] = row['maksud'] or m
        if not row['pembayang'] or not row['maksud']:
            rejected.append(pos)
            rejected_records.append({'file': filename, 'row_position': pos, 'pantun': _clean(record.get('pantun'))})
            continue
        for c, default in {'tajuk': 'Pantun', 'era': 'Tidak dinyatakan', 'sumber': Path(filename).stem}.items():
            row[c] = row[c] or default
        rows.append(row)
    if rejected:
        print(f'WARNING: {filename}: {len(rejected)} incomplete or unrecognized rows; first affected row positions: {rejected[:20]}')
    result = pd.DataFrame(rows, columns=COLUMNS)
    result.attrs['rejected'] = rejected_records
    return result


def load_dataset_files() -> pd.DataFrame:
    if not DATASET_DIR.is_dir():
        raise FileNotFoundError(f'Dataset folder not found: {DATASET_DIR}')
    discovered = sorted(p for p in DATASET_DIR.rglob('*') if p.is_file())
    files = [p for p in discovered if p.suffix.lower() in SUPPORTED_FORMATS
             and not p.name.startswith('~$')]
    if not files:
        names = [str(p.relative_to(DATASET_DIR)) for p in discovered]
        raise FileNotFoundError(f'No supported dataset files found in: {DATASET_DIR}\n'
                                f'Files detected: {names}\n'
                                f'Supported extensions: {sorted(SUPPORTED_FORMATS)}')
    datasets = []
    skipped = []
    review = []
    for file in files:
        try:
            df = preprocess_dataset(read_dataset_file(file), file.name)
        except Exception as exc:
            skipped.append((str(file), str(exc)))
            print(f'WARNING: Cannot import {file}: {exc}')
            continue
        review.extend(df.attrs.pop('rejected', []))
        print(f'Loaded {len(df)} valid records from {file.name}')
        if not df.empty:
            datasets.append(df)
        else:
            skipped.append((str(file), "No valid rows"))
    if review:
        report = DB_PATH.parent / 'pantun_import_review.csv'
        report.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(review).to_csv(report, index=False, encoding='utf-8-sig')
        print(f'Review report: {report} ({len(review)} rows)')
    if not datasets:
        raise ValueError(f"No valid pantun records found. File errors: {skipped}")
    for name, reason in skipped:
        print(f"WARNING: File not imported: {name}: {reason}")
    print(f"Files imported: {len(datasets)}/{len(files)}")
    combined = (pd.concat(datasets, ignore_index=True)
                .drop_duplicates(subset=['pembayang', 'maksud'])
                .reset_index(drop=True))
    if combined.empty:
        raise ValueError('No valid pantun records found.')
    print(f'Duplicate records removed: {sum(len(d) for d in datasets) - len(combined)}')
    print(f'Total unique valid records: {len(combined)}')
    return combined


def init_db(seed: bool = True) -> None:
    eng = get_engine()
    meta.create_all(eng)
    with eng.begin() as con:
        empty = con.execute(select(func.count()).select_from(pantun)).scalar() == 0
        if seed and empty:
            df = load_dataset_files()
            df['verified'] = True
            df['created_at'] = _now()
            records = df.to_dict('records')
            for start in range(0, len(records), 1000):
                con.execute(insert(pantun), records[start:start + 1000])
            print(f'Imported {len(records)} pantun into database.')


def load_pantun(verified_only: bool = True) -> pd.DataFrame:
    q = select(pantun)
    if verified_only:
        q = q.where(pantun.c.verified.is_(True))
    with get_engine().connect() as con:
        return pd.read_sql(q.order_by(pantun.c.id), con)


def add_pantun(record: dict, verified: bool = False) -> int:
    row = {c: _clean(record.get(c)) for c in COLUMNS}
    row.update(verified=verified, created_at=_now())
    with get_engine().begin() as con:
        return int(con.execute(insert(pantun).values(**row)).inserted_primary_key[0])


def bulk_add(df: pd.DataFrame, verified: bool = False) -> int:
    rows = [{**{c: _clean(r.get(c)) for c in COLUMNS}, 'verified': verified,
             'created_at': _now()} for r in df.to_dict('records')]
    with get_engine().begin() as con:
        if rows:
            con.execute(insert(pantun), rows)
    return len(rows)


def apply_changes(edited: pd.DataFrame) -> None:
    with get_engine().begin() as con:
        for r in edited.itertuples():
            if r.delete:
                con.execute(delete(reader_saved).where(reader_saved.c.pantun_id == int(r.id)))
                con.execute(delete(pantun).where(pantun.c.id == int(r.id)))
            else:
                con.execute(update(pantun).where(pantun.c.id == int(r.id))
                            .values(verified=bool(r.verified)))


def log_search(query: str, n_results: int, top_pct: float, latency_ms: float) -> int:
    with get_engine().begin() as con:
        res = con.execute(insert(search_log).values(ts=_now(), query=query[:500],
                          n_results=n_results, top_pct=top_pct, latency_ms=latency_ms))
        return int(res.inserted_primary_key[0])


def log_feedback(search_id: int | None, pantun_id: int, helpful: bool) -> None:
    with get_engine().begin() as con:
        con.execute(insert(feedback).values(ts=_now(), search_id=search_id,
                                            pantun_id=pantun_id, helpful=helpful))


def update_tema(updates: dict[int, str]) -> int:
    """Set the tema of pantun. `updates` maps pantun id to a comma-separated tema string."""
    with get_engine().begin() as con:
        for pid, tema in updates.items():
            con.execute(update(pantun).where(pantun.c.id == int(pid)).values(tema=_clean(tema)))
    return len(updates)


def find_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Rows whose pembayang and maksud are the same once case, punctuation and spacing are ignored.

    Returns columns group, id, tajuk, teks (one row per pantun, only for groups of two or more).
    """
    keys = (df['pembayang'].fillna('') + ' ' + df['maksud'].fillna('')).str.casefold() \
        .str.replace(r'[^a-z0-9]+', ' ', regex=True).str.strip()
    out = df.assign(_key=keys)
    out = out[out.duplicated('_key', keep=False) & (out['_key'] != '')].sort_values(['_key', 'id'])
    out['group'] = out.groupby('_key', sort=False).ngroup() + 1
    out['teks'] = (out['pembayang'].fillna('') + ' / ' + out['maksud'].fillna('')).str.replace('\n', ' / ', regex=False)
    return out[['group', 'id', 'tajuk', 'teks']].reset_index(drop=True)


def _merge_values(values, sep: str, limit: int) -> str:
    """Join distinct non-empty values (ignoring case), keeping whole items and staying within `limit` characters."""
    items, seen = [], set()
    for value in values:
        parts = [v.strip() for v in str(value or '').split(sep)] if sep == ',' else [str(value or '').strip()]
        for part in parts:
            if part and part.casefold() not in seen:
                seen.add(part.casefold())
                items.append(part)
    out = ''
    for item in items:
        candidate = item if not out else out + (',' if sep == ',' else sep) + item
        if len(candidate) > limit:
            break
        out = candidate
    return out


def plan_duplicate_merges(df: pd.DataFrame) -> list[dict]:
    """For each group of duplicate pantun: keep the oldest, add the others' themes and sources to it.

    Returns [{"keep": id, "remove": [ids], "tema": merged themes, "sumber": merged sources}].
    """
    dups = find_duplicates(df)
    if dups.empty:
        return []
    full = df.set_index('id')
    plans = []
    for _, grp in dups.groupby('group'):
        ids = sorted(int(i) for i in grp['id'])
        plans.append({
            'keep': ids[0], 'remove': ids[1:],
            'tema': _merge_values([full.loc[i, 'tema'] for i in ids], ',', 200),
            'sumber': _merge_values([full.loc[i, 'sumber'] for i in ids], ' | ', 300),
        })
    return plans


def apply_duplicate_merges(plans: list[dict]) -> int:
    """Carry out plan_duplicate_merges(). Readers' saved lists and feedback move to the kept pantun.

    Returns how many pantun were removed. Back up the database first (backup_database()).
    """
    removed = 0
    meta.create_all(get_engine())  # an older database may not have the reader tables yet
    with get_engine().begin() as con:
        for plan in plans:
            keep = int(plan['keep'])
            con.execute(update(pantun).where(pantun.c.id == keep).values(tema=plan['tema'], sumber=plan['sumber']))
            for other in plan['remove']:
                other = int(other)
                for row in con.execute(select(reader_saved.c.id, reader_saved.c.reader_id)
                                       .where(reader_saved.c.pantun_id == other)).all():
                    has_keep = con.execute(select(reader_saved.c.id).where(
                        (reader_saved.c.reader_id == row.reader_id) & (reader_saved.c.pantun_id == keep))).first()
                    if has_keep:
                        con.execute(delete(reader_saved).where(reader_saved.c.id == row.id))
                    else:
                        con.execute(update(reader_saved).where(reader_saved.c.id == row.id).values(pantun_id=keep))
                con.execute(update(feedback).where(feedback.c.pantun_id == other).values(pantun_id=keep))
                con.execute(delete(pantun).where(pantun.c.id == other))
                removed += 1
    return removed


def backup_database() -> Path | None:
    """Copy the SQLite database to data/backups/ and return the new file. Returns None for PostgreSQL
    (use pg_dump there)."""
    import sqlite3

    eng = get_engine()
    if eng.url.get_backend_name() != 'sqlite' or not eng.url.database:
        return None
    folder = Path(eng.url.database).resolve().parent / 'backups'
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"pirs_{datetime.now():%Y%m%d_%H%M%S}.db"
    source, copy = sqlite3.connect(eng.url.database), sqlite3.connect(target)
    try:
        source.backup(copy)
    finally:
        copy.close()
        source.close()
    return target


def plan_changes(before: pd.DataFrame, edited: pd.DataFrame, can_verify: bool, can_delete: bool):
    """Work out what an admin edit may change, whatever the browser sent.

    `before` and `edited` have columns id and verified; `edited` also has delete.
    Returns (changes, verified_ids, deleted_ids). `changes` is ready for apply_changes().
    A role without permission cannot change verified flags or delete: those edits are dropped.
    """
    was = before.set_index('id')['verified'].astype(bool)
    now = edited.set_index('id')
    ids = [int(i) for i in now.index if int(i) in was.index]
    verified_ids = [i for i in ids if can_verify and bool(now.loc[i, 'verified']) != bool(was.loc[i])]
    deleted_ids = [i for i in ids if can_delete and bool(now.loc[i, 'delete'])]
    changes = pd.DataFrame({
        'id': ids,
        'verified': [bool(now.loc[i, 'verified']) if can_verify else bool(was.loc[i]) for i in ids],
        'delete': [i in set(deleted_ids) for i in ids],
    })
    return changes, verified_ids, deleted_ids


def audit_ids(ids, limit: int = 50) -> str:
    """Format pantun ids for the audit log target column, for example '3,7,12' or '1,2,...(80 total)'."""
    ordered = sorted(int(i) for i in ids)
    text = ','.join(str(i) for i in ordered[:limit])
    return text + f',...({len(ordered)} total)' if len(ordered) > limit else text


def log_audit(username: str, role: str, action: str, target: str = '', detail: str = '') -> None:
    """Record who did what in the admin area. Never pass passwords or hashes in `detail`."""
    with get_engine().begin() as con:
        con.execute(insert(audit_log).values(ts=_now(), username=username[:80], role=role[:30],
                                             action=action[:60], target=str(target)[:200], detail=detail[:2000]))


def recent_audit(limit: int = 200, actor: str | None = None) -> pd.DataFrame:
    """Newest admin actions first. With `actor`, only that person's own actions."""
    q = select(audit_log).order_by(audit_log.c.id.desc()).limit(limit)
    if actor:
        q = q.where(audit_log.c.username == actor)
    with get_engine().connect() as con:
        return pd.read_sql(q, con)


def create_user(username: str, password_hash: str, role: str) -> None:
    with get_engine().begin() as con:
        con.execute(insert(users).values(username=username.strip(), password_hash=password_hash,
                                         role=role, active=True, created_at=_now()))


def get_user(username: str) -> dict | None:
    with get_engine().connect() as con:
        row = con.execute(select(users).where(users.c.username == username.strip())).mappings().first()
    return dict(row) if row else None


def list_users() -> pd.DataFrame:
    with get_engine().connect() as con:
        return pd.read_sql(select(users.c.id, users.c.username, users.c.role, users.c.active,
                                  users.c.created_at).order_by(users.c.id), con)


def set_user_active(username: str, active: bool) -> None:
    with get_engine().begin() as con:
        con.execute(update(users).where(users.c.username == username).values(active=bool(active)))


def create_reader(username: str, password_hash: str) -> int:
    """Add a reader account. The username is stored in lower case. Raises ValueError if it is taken."""
    from sqlalchemy.exc import IntegrityError

    try:
        with get_engine().begin() as con:
            res = con.execute(insert(readers).values(username=username.strip().lower(), password_hash=password_hash,
                                                     active=True, created_at=_now()))
            return int(res.inserted_primary_key[0])
    except IntegrityError as exc:
        raise ValueError('username taken') from exc


def get_reader(username: str) -> dict | None:
    with get_engine().connect() as con:
        row = con.execute(select(readers).where(readers.c.username == username.strip().lower())).mappings().first()
    return dict(row) if row else None


def get_reader_by_id(reader_id: int) -> dict | None:
    with get_engine().connect() as con:
        row = con.execute(select(readers).where(readers.c.id == int(reader_id))).mappings().first()
    return dict(row) if row else None


def touch_reader_login(reader_id: int) -> None:
    with get_engine().begin() as con:
        con.execute(update(readers).where(readers.c.id == int(reader_id)).values(last_login=_now()))


def set_reader_password(reader_id: int, password_hash: str) -> None:
    with get_engine().begin() as con:
        con.execute(update(readers).where(readers.c.id == int(reader_id)).values(password_hash=password_hash))


def set_reader_active(reader_id: int, active: bool) -> None:
    with get_engine().begin() as con:
        con.execute(update(readers).where(readers.c.id == int(reader_id)).values(active=bool(active)))


def delete_reader(reader_id: int) -> None:
    """Delete a reader and everything they saved."""
    with get_engine().begin() as con:
        con.execute(delete(reader_saved).where(reader_saved.c.reader_id == int(reader_id)))
        con.execute(delete(readers).where(readers.c.id == int(reader_id)))


def list_readers() -> pd.DataFrame:
    """Readers for the Admin page. Never includes password hashes."""
    with get_engine().connect() as con:
        counts = (select(reader_saved.c.reader_id, func.count().label('saved'))
                  .group_by(reader_saved.c.reader_id).subquery())
        q = (select(readers.c.id, readers.c.username, readers.c.active, readers.c.created_at,
                    readers.c.last_login, func.coalesce(counts.c.saved, 0).label('saved'))
             .select_from(readers.outerjoin(counts, counts.c.reader_id == readers.c.id)).order_by(readers.c.id))
        return pd.read_sql(q, con)


def reader_saved_ids(reader_id: int) -> list[int]:
    """Pantun ids a reader saved, oldest first. Pantun that no longer exist are left out."""
    with get_engine().connect() as con:
        rows = con.execute(
            select(reader_saved.c.pantun_id)
            .join(pantun, pantun.c.id == reader_saved.c.pantun_id)
            .where(reader_saved.c.reader_id == int(reader_id))
            .order_by(reader_saved.c.id)).all()
    return [int(r[0]) for r in rows]


def reader_add_saved(reader_id: int, pantun_id: int) -> None:
    """Save a pantun for a reader. Saving the same pantun twice does nothing."""
    from sqlalchemy.exc import IntegrityError

    try:
        with get_engine().begin() as con:
            exists = con.execute(select(reader_saved.c.id).where(
                (reader_saved.c.reader_id == int(reader_id)) & (reader_saved.c.pantun_id == int(pantun_id)))).first()
            if not exists:
                con.execute(insert(reader_saved).values(reader_id=int(reader_id), pantun_id=int(pantun_id),
                                                        saved_at=_now()))
    except IntegrityError:
        pass


def reader_remove_saved(reader_id: int, pantun_id: int) -> None:
    with get_engine().begin() as con:
        con.execute(delete(reader_saved).where(
            (reader_saved.c.reader_id == int(reader_id)) & (reader_saved.c.pantun_id == int(pantun_id))))


def _untagged_clause():
    from sqlalchemy import or_

    return or_(pantun.c.tema.is_(None), func.trim(pantun.c.tema) == '')


def admin_overview() -> dict:
    """The headline numbers for the Admin dashboard. Cheap counts only."""
    with get_engine().connect() as con:
        def count(table, *where):
            q = select(func.count()).select_from(table)
            for w in where:
                q = q.where(w)
            return int(con.execute(q).scalar() or 0)

        total = count(pantun)
        verified = count(pantun, pantun.c.verified.is_(True))
        return {'total': total, 'verified': verified, 'unverified': total - verified,
                'untagged': count(pantun, _untagged_clause()), 'readers': count(readers),
                'saved': count(reader_saved), 'staff': count(users)}


def untagged_sample(limit: int = 3) -> list[dict]:
    """Pantun that still need a theme, newest first. Used for the work queue on the dashboard."""
    q = (select(pantun.c.id, pantun.c.tajuk, pantun.c.pembayang, pantun.c.maksud, pantun.c.makna, pantun.c.tema,
                pantun.c.era, pantun.c.sumber, pantun.c.verified)
         .where(_untagged_clause()).order_by(pantun.c.id.desc()).limit(limit))
    with get_engine().connect() as con:
        return [dict(r) for r in con.execute(q).mappings().all()]


def recent_searches(limit: int = 6) -> pd.DataFrame:
    with get_engine().connect() as con:
        return pd.read_sql(select(search_log).order_by(search_log.c.id.desc()).limit(limit), con)


def searches_by_day(days: int = 7) -> list[dict]:
    """One entry per day for the last `days` days, oldest first: {"day", "total", "ok"} (ok = top match at least SUCCESS_PCT)."""
    from datetime import timedelta

    today = _now().date()
    first = today - timedelta(days=days - 1)
    with get_engine().connect() as con:
        logs = pd.read_sql(select(search_log.c.ts, search_log.c.top_pct).where(search_log.c.ts >= datetime(first.year, first.month, first.day)), con)
    out = []
    for i in range(days):
        day = first + timedelta(days=i)
        rows = logs[pd.to_datetime(logs['ts']).dt.date == day] if len(logs) else logs
        out.append({'day': day, 'total': int(len(rows)), 'ok': int((rows['top_pct'].fillna(0) >= SUCCESS_PCT).sum()) if len(rows) else 0})
    return out


def usage_stats() -> dict:
    with get_engine().connect() as con:
        logs = pd.read_sql(select(search_log), con)
        fb = pd.read_sql(select(feedback), con)
    out = {'searches': len(logs), 'successful': 0, 'avg_latency_ms': 0.0,
           'p95_latency_ms': 0.0, 'feedback': len(fb), 'helpful_rate': None,
           'per_day': pd.DataFrame(columns=['day', 'searches']), 'log': logs}
    if len(logs):
        out['successful'] = int((logs['top_pct'].fillna(0) >= SUCCESS_PCT).sum())
        out['avg_latency_ms'] = float(logs['latency_ms'].mean())
        out['p95_latency_ms'] = float(logs['latency_ms'].quantile(0.95))
        out['per_day'] = (logs.assign(day=pd.to_datetime(logs['ts']).dt.date)
                          .groupby('day').size().reset_index(name='searches'))
    if len(fb):
        out['helpful_rate'] = float(fb['helpful'].mean())
    return out


def database_info() -> dict:
    eng = get_engine()
    with eng.connect() as con:
        total = int(con.execute(select(func.count()).select_from(pantun)).scalar() or 0)
        verified = int(con.execute(select(func.count()).select_from(pantun)
                       .where(pantun.c.verified.is_(True))).scalar() or 0)
    return {'database_path': str(eng.url.database) if eng.url.get_backend_name() == 'sqlite'
            else eng.url.get_backend_name(), 'dataset_directory': str(DATASET_DIR),
            'total_pantun': total, 'verified_pantun': verified,
            'unverified_pantun': total - verified}


if __name__ == '__main__':
    print(f'Running database module: {Path(__file__).resolve()}')
    print(f'Dataset folder: {DATASET_DIR}')
    init_db()
    print(database_info())
    print(load_pantun().head())
