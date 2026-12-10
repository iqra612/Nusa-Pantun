"""Look and helpers for the Admin dashboard (pages/admin.py).

A light bento dashboard: rounded white cards on a soft cream and lilac workspace, dark green pills,
lime accents. It uses its own `--ad-*` variables, so it never mixes with the dark public pages
(`ui/shell.py`). All pictures are CSS and inline SVG; nothing is loaded from outside.
"""
from __future__ import annotations

from datetime import date, datetime
from html import escape

from database import auth

SECTIONS = [  # key, label, permissions of which any one is enough ("" = everyone)
    ("ringkasan", "Ringkasan", ()),
    ("add", "Tambah pantun", ("add", "import")),
    ("manage", "Urus data", ("verify", "delete")),
    ("tag", "Cadangan tema", ("tag",)),
    ("perf", "Prestasi", ("evaluate",)),
    ("use", "Penggunaan", ("usage",)),
    ("users", "Pengguna", ("users",)),
    ("audit", "Log audit", ("audit",)),
]
LABELS = {k: label for k, label, _ in SECTIONS}
_DAYS = ["Isnin", "Selasa", "Rabu", "Khamis", "Jumaat", "Sabtu", "Ahad"]
_DAY_SHORT = ["Isn", "Sel", "Rab", "Kha", "Jum", "Sab", "Ahd"]
_MONTHS = ["Jan", "Feb", "Mac", "Apr", "Mei", "Jun", "Jul", "Ogos", "Sep", "Okt", "Nov", "Dis"]


def sections_for(role: str) -> list[str]:
    """Section keys this role may open, in menu order. Ringkasan is for everyone."""
    return [k for k, _, perms in SECTIONS if not perms or any(auth.can(role, p) for p in perms)]


def greeting(now: datetime | None = None) -> str:
    h = (now or datetime.now()).hour
    if h < 5:
        return "Selamat malam"
    if h < 12:
        return "Selamat pagi"
    if h < 15:
        return "Selamat tengah hari"
    if h < 19:
        return "Selamat petang"
    return "Selamat malam"


def short_date(d: date | None = None) -> str:
    d = d or date.today()
    return f"{_DAYS[d.weekday()]}, {d.day} {_MONTHS[d.month - 1]} {d.year}"


def initials(name: str) -> str:
    parts = [p for p in str(name).replace("_", " ").replace(".", " ").split() if p]
    if not parts:
        return "?"
    return (parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper()


def _num(n: int, cls: str = "") -> str:
    """A number that counts up when the card appears (CSS only)."""
    n = max(int(n), 0)
    return f'<span class="ad-cnt {cls}" style="--v:{n}"><i>{n}</i></span>'


def header_html(actor: str, role: str) -> str:
    return (
        '<div class="ad-head">'
        f'<div><h1>{greeting()}, {escape(actor)}</h1>'
        '<p>Ini ringkasan khazanah pantun hari ini. Pilih bahagian di atas untuk bekerja.</p></div>'
        '<div class="ad-chips">'
        f'<span class="ad-chip">{escape(short_date())}</span>'
        f'<span class="ad-chip ad-user"><b>{escape(initials(actor))}</b>{escape(actor)}'
        f'<em>{escape(auth.ROLES[role]["label"])}</em></span></div></div>'
    )


def blob_html() -> str:
    """An abstract shape that slowly morphs. Pure CSS."""
    return '<div class="ad-blob"><i></i><i></i><i></i></div>'


def queue_html(items: list[dict], untagged: int) -> str:
    """Fanned stack of the pantun that still need a theme. Hover to spread them out."""
    cards = []
    for i, r in enumerate(items[:3]):
        title = escape(str(r.get("tajuk") or "Tanpa tajuk"))
        verse = escape(" / ".join(x for x in [str(r.get("pembayang") or ""), str(r.get("maksud") or "")] if x))
        if len(verse) > 90:
            verse = verse[:87] + "..."
        flag = "Disahkan" if r.get("verified") else "Belum disahkan"
        cards.append(f'<div class="ad-q" style="--i:{i}"><b>{title}</b><span>{verse}</span>'
                     f'<u>#{int(r["id"])}</u><em>{flag}</em></div>')
    body = "".join(reversed(cards)) or '<div class="ad-q ad-empty" style="--i:0"><b>Semua pantun sudah bertema</b></div>'
    return (f'<div class="ad-kicker">Baris kerja</div><div class="ad-big">{_num(untagged)}'
            '<small>pantun belum bertema</small></div>'
            f'<div class="ad-stack">{body}</div>')


def insight_html(untagged: int, total: int) -> str:
    share = 0 if not total else round(100 * (total - untagged) / total)
    return (f'<div class="ad-kicker">Cadangan pintar</div>{blob_html()}'
            f'<p class="ad-lead">{share}% pantun sudah ada tema. Model bahasa mencadangkan tema untuk selebihnya; '
            'anda yang mengesahkan.</p>')


def chart_html(days: list[dict]) -> str:
    """Seven striped bars. The solid part is searches that found a good match. Hover for numbers."""
    top = max([d["total"] for d in days] + [1])
    bars = []
    for d in days:
        h = round(100 * d["total"] / top)
        ok = 0 if not d["total"] else round(100 * d["ok"] / d["total"])
        label = _DAY_SHORT[d["day"].weekday()]
        bars.append(
            f'<div class="ad-bar"><div class="ad-col" style="--h:{h}%"><div class="ad-ok" style="--ok:{ok}%"></div>'
            f'<div class="ad-tip"><b>{label} {d["day"].day} {_MONTHS[d["day"].month - 1]}</b>'
            f'{d["total"]} carian<br>{d["ok"]} berjaya</div></div><span>{label}</span></div>')
    return f'<div class="ad-chart">{"".join(bars)}</div>'


def usage_html(days: list[dict], stats: dict) -> str:
    week = sum(d["total"] for d in days)
    ok = sum(d["ok"] for d in days)
    return (f'<div class="ad-kicker">Laporan penggunaan</div>'
            f'<div class="ad-two"><div>{_num(week, "ad-n")}<small>carian 7 hari</small></div>'
            f'<div>{_num(ok, "ad-n")}<small>berjaya</small></div></div>'
            f'{chart_html(days)}')


def kpi_html(items: list[tuple[str, int]]) -> str:
    cells = "".join(f'<div class="ad-kpi"><span>{escape(k)}</span>{_num(v)}</div>' for k, v in items)
    return f'<div class="ad-kpis">{cells}</div>'


_ACTIONS = {
    "login": "Log masuk", "logout": "Log keluar", "add_pantun": "Menambah pantun", "import_csv": "Import CSV",
    "verify": "Mengesahkan pantun", "delete": "Memadam pantun", "tag": "Memberi tema", "rebuild_index": "Bina semula indeks",
    "merge_duplicates": "Gabung pantun berulang", "create_user": "Mencipta pengguna", "deactivate_user": "Nyahaktif pengguna",
    "activate_user": "Aktifkan pengguna", "reset_reader_password": "Tetap semula kata laluan pembaca",
    "deactivate_reader": "Nyahaktif pembaca", "activate_reader": "Aktifkan pembaca", "delete_reader": "Padam pembaca",
}


def activity_html(log, own: bool) -> str:
    rows = []
    for r in log.head(6).itertuples():
        when = str(r.ts)[5:16].replace("T", " ")
        who = "" if own else f' <em>{escape(str(r.username))}</em>'
        what = _ACTIONS.get(str(r.action), str(r.action).replace("_", " ").capitalize())
        rows.append(f'<li><i></i><div><b>{escape(what)}</b>{who}<span>{escape(when)}</span></div></li>')
    body = "".join(rows) or '<li class="ad-none">Belum ada aktiviti.</li>'
    title = "Aktiviti anda" if own else "Aktiviti terkini"
    return f'<div class="ad-kicker">{title}</div><ul class="ad-line">{body}</ul>'


def searches_html(log, success_pct: float) -> str:
    rows = []
    for r in log.itertuples():
        top = float(r.top_pct or 0)
        good = top >= success_pct
        q = escape(str(r.query)[:60])
        rows.append(f'<tr><td>{q}</td><td>{int(r.n_results or 0)}</td><td>{top:.0f}%</td>'
                    f'<td><span class="ad-pill {"ok" if good else "weak"}">{"Berjaya" if good else "Lemah"}</span></td></tr>')
    body = "".join(rows) or '<tr><td colspan="4" class="ad-none">Belum ada carian.</td></tr>'
    return ('<div class="ad-kicker">Carian terkini</div><table class="ad-table"><thead><tr><th>Ayat carian</th>'
            f'<th>Hasil</th><th>Teratas</th><th>Status</th></tr></thead><tbody>{body}</tbody></table>')


def login_html() -> str:
    return (f'<div class="ad-login-art">{blob_html()}</div><h2>Portal Pentadbir</h2>'
            '<p>Log masuk untuk menambah, menyemak dan menyusun khazanah pantun.</p>')


CSS = """
<style>
@property --n { syntax: '<integer>'; initial-value: 0; inherits: false; }
:root { --ad-ink:#1c2a22; --ad-mute:#6b7a70; --ad-green:#1f3d2e; --ad-green2:#2f5d46; --ad-lime:#d3ec7a;
  --ad-lilac:#ddd5f6; --ad-mint:#cfe9dc; --ad-card:#ffffff; --ad-line:#e7e2d4; }
[data-testid="stMain"] { background: radial-gradient(1100px 600px at 85% -10%, #e6def9 0%, transparent 60%),
  radial-gradient(900px 500px at -10% 10%, #dcefd9 0%, transparent 55%), #f6f2e9; color: var(--ad-ink); }
[data-testid="stMain"] .block-container { max-width: 1240px; padding-top: 2.2rem; padding-bottom: 4rem; }
[data-testid="stHeader"] { pointer-events: none; background: transparent; }
[data-testid="stHeader"] button, [data-testid="stHeader"] a { pointer-events: auto; }
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 { color: var(--ad-ink); letter-spacing: -.01em; }
[data-testid="stMain"] p, [data-testid="stMain"] label, [data-testid="stMain"] li { color: var(--ad-ink); }
[data-testid="stCaptionContainer"] { color: var(--ad-mute) !important; }

/* header */
.ad-head { display:flex; justify-content:space-between; align-items:flex-end; gap:1rem; flex-wrap:wrap; margin:.2rem 0 1rem;
  animation: ad-rise .6s both; }
.ad-head h1 { font-size: clamp(1.6rem, 3.2vw, 2.4rem); margin:0; padding:0; font-weight:700; }
.ad-head p { margin:.25rem 0 0; color: var(--ad-mute); }
.ad-chips { display:flex; gap:.5rem; flex-wrap:wrap; align-items:center; }
.ad-chip { background:#fff; border:1px solid var(--ad-line); border-radius:999px; padding:.45rem .9rem; font-size:.85rem;
  box-shadow:0 2px 8px rgba(31,61,46,.05); }
.ad-user { display:inline-flex; gap:.5rem; align-items:center; padding:.3rem .9rem .3rem .3rem; }
.ad-user b { width:28px; height:28px; border-radius:50%; background:var(--ad-green); color:var(--ad-lime); display:grid;
  place-items:center; font-size:.75rem; }
.ad-user em { font-style:normal; color:var(--ad-mute); font-size:.75rem; border-left:1px solid var(--ad-line); padding-left:.5rem; }

/* nav pills and buttons */
[data-testid="stButtonGroup"] { background:rgba(255,255,255,.75); border:1px solid var(--ad-line); border-radius:999px;
  padding:.3rem; width:fit-content; max-width:100%; flex-wrap:wrap; backdrop-filter: blur(8px); }
[data-testid="stButtonGroup"] button { border-radius:999px !important; border:0 !important; background:transparent !important;
  color:var(--ad-ink) !important; transition: background .2s, transform .2s; }
[data-testid="stButtonGroup"] button:hover { background:#efeadb !important; transform:translateY(-1px); }
[data-testid="stButtonGroup"] button[aria-checked="true"] { background:var(--ad-green) !important; color:#fff !important; }
[data-testid="stButtonGroup"] button[aria-checked="true"] * { color:#fff !important; }
[data-testid="stMain"] button p { color:inherit !important; }
[data-testid="stMain"] button[data-testid="stBaseButton-primary"] *, [data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"] * { color:#fff !important; }
[data-testid="stMain"] .stButton button, [data-testid="stMain"] [data-testid="stFormSubmitButton"] button,
[data-testid="stMain"] [data-testid="stDownloadButton"] button { border-radius:999px; border:1px solid var(--ad-line);
  background:#fff; color:var(--ad-ink); font-weight:600; transition: transform .2s, box-shadow .2s, background .2s; }
[data-testid="stMain"] .stButton button:hover, [data-testid="stMain"] [data-testid="stFormSubmitButton"] button:hover,
[data-testid="stMain"] [data-testid="stDownloadButton"] button:hover { transform:translateY(-2px); box-shadow:0 8px 18px rgba(31,61,46,.15); }
[data-testid="stMain"] button[data-testid="stBaseButton-primary"], [data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"] {
  background:var(--ad-green); color:#fff; border-color:var(--ad-green); }
[data-testid="stMain"] button[data-testid="stBaseButton-primary"]:hover, [data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background:var(--ad-green2); }

/* cards */
[class*="st-key-adc_"], [class*="st-key-adp_"] { background:var(--ad-card); border:1px solid var(--ad-line); border-radius:28px;
  padding:1.3rem 1.4rem; box-shadow:0 10px 30px rgba(31,61,46,.07); animation: ad-rise .6s both;
  transition: transform .25s, box-shadow .25s; position:relative; overflow:hidden; }
.st-key-adc_queue, .st-key-adc_insight, .st-key-adc_usage { min-height:410px; }
[class*="st-key-adc_"]:hover { transform:translateY(-4px); box-shadow:0 18px 40px rgba(31,61,46,.13); }
.st-key-adc_queue { animation-delay:.05s } .st-key-adc_insight { animation-delay:.12s; background:linear-gradient(160deg,#fff 0%,#f1ecfc 100%) }
.st-key-adc_usage { animation-delay:.19s } .st-key-adc_act { animation-delay:.26s } .st-key-adc_search { animation-delay:.33s }
[class*="st-key-adp_"] { padding:1.6rem 1.8rem; margin-top:1rem; }
.ad-kicker { font-size:.8rem; text-transform:uppercase; letter-spacing:.09em; color:var(--ad-mute); font-weight:700; margin-bottom:.4rem; }
.ad-big { display:flex; align-items:baseline; gap:.6rem; flex-wrap:wrap; }
.ad-big small, .ad-two small, .ad-kpi span { color:var(--ad-mute); font-size:.85rem; }
.ad-lead { color:var(--ad-ink); font-size:.95rem; margin:.4rem 0 .8rem; }
.ad-cnt { counter-reset: n var(--n); animation: ad-count 1.2s .2s cubic-bezier(.2,.7,.2,1) both; font-size:2.6rem; font-weight:700;
  line-height:1.1; color:var(--ad-green); }
.ad-cnt i { font-style:normal; display:none; } .ad-cnt::after { content: counter(n); }
@keyframes ad-count { from { --n:0 } to { --n:var(--v) } }
.ad-cnt.ad-n { font-size:2.2rem }
.ad-two { display:flex; gap:2rem; margin:.2rem 0 .6rem; } .ad-two small { display:block }
.ad-kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:.8rem; margin:1rem 0; }
.ad-kpi { background:#fff; border:1px solid var(--ad-line); border-radius:20px; padding:.9rem 1.1rem; transition:transform .2s; }
.ad-kpi:hover { transform:translateY(-3px); background:#f4f9e4; } .ad-kpi .ad-cnt { font-size:1.9rem; display:block; }
@keyframes ad-rise { from { opacity:0; transform:translateY(14px) } to { opacity:1; transform:none } }

/* stacked cards */
.ad-stack { position:relative; height:150px; margin:.9rem 0 1.4rem; }
.ad-q { position:absolute; left:0; right:0; bottom:0; background:#f6f2e9; border:1px solid var(--ad-line); border-radius:18px;
  padding:.7rem .9rem; display:grid; gap:.15rem; transform: translateY(calc(var(--i) * -14px)) scale(calc(1 - var(--i) * .04));
  transform-origin:bottom; transition: transform .35s cubic-bezier(.2,.8,.2,1), background .25s; font-size:.85rem; }
.ad-q:nth-child(1) { background:#fff } .ad-q span { color:var(--ad-mute); font-size:.78rem; }
.ad-q u { text-decoration:none; position:absolute; right:.8rem; top:.6rem; color:var(--ad-mute); font-size:.75rem; }
.ad-q em { font-style:normal; width:fit-content; background:var(--ad-lime); border-radius:999px; padding:.05rem .6rem; font-size:.7rem; }
.ad-stack:hover .ad-q { transform: translateY(calc(var(--i) * -44px)) scale(1); }
.ad-stack { transition:height .35s; }

/* blob */
.ad-blob { position:relative; height:150px; margin:.2rem 0; }
.ad-blob i { position:absolute; width:120px; height:120px; left:50%; top:50%; margin:-60px 0 0 -60px; filter:blur(.5px);
  animation: ad-morph 9s ease-in-out infinite, ad-orbit 14s linear infinite; opacity:.9; }
.ad-blob i:nth-child(1) { background:radial-gradient(circle at 30% 30%, #fff, var(--ad-lilac) 55%, #b9a9ef); }
.ad-blob i:nth-child(2) { background:radial-gradient(circle at 60% 40%, #fff, var(--ad-mint) 55%, #8fd0b0); animation-delay:-3s,-5s; mix-blend-mode:multiply; }
.ad-blob i:nth-child(3) { background:radial-gradient(circle at 50% 60%, #fff, var(--ad-lime) 60%, #b5d84a); animation-delay:-6s,-9s; mix-blend-mode:multiply; opacity:.7; }
@keyframes ad-morph { 0%,100% { border-radius:60% 40% 55% 45% / 50% 60% 40% 50% } 33% { border-radius:40% 60% 45% 55% / 60% 40% 60% 40% }
  66% { border-radius:55% 45% 60% 40% / 40% 55% 45% 60% } }
@keyframes ad-orbit { from { transform:rotate(0) translateX(14px) rotate(0) } to { transform:rotate(360deg) translateX(14px) rotate(-360deg) } }

/* chart */
.ad-chart { display:flex; gap:.5rem; align-items:flex-end; height:150px; margin-top:.6rem; }
.ad-bar { flex:1; display:flex; flex-direction:column; align-items:center; gap:.3rem; height:100%; justify-content:flex-end; }
.ad-bar > span { font-size:.72rem; color:var(--ad-mute); }
.ad-col { position:relative; width:100%; height:var(--h); min-height:6px; border-radius:12px; overflow:visible;
  background: repeating-linear-gradient(135deg, #d6d1c2 0 4px, #ece8dc 4px 9px); transform-origin:bottom;
  animation: ad-grow .9s cubic-bezier(.2,.8,.2,1) both; transition: filter .2s, transform .2s; }
.ad-bar:hover .ad-col { filter:brightness(.96); transform:scaleX(1.06); }
.ad-ok { position:absolute; left:0; right:0; bottom:0; height:var(--ok); background:var(--ad-green); border-radius:12px; }
.ad-tip { position:absolute; bottom:calc(100% + 8px); left:50%; transform:translate(-50%,6px); background:var(--ad-ink); color:#fff;
  border-radius:12px; padding:.45rem .7rem; font-size:.75rem; white-space:nowrap; opacity:0; pointer-events:none; z-index:5;
  transition: opacity .2s, transform .2s; } .ad-tip b { display:block; color:var(--ad-lime); }
.ad-bar:hover .ad-tip { opacity:1; transform:translate(-50%,0); }
.ad-bar:nth-child(2) .ad-col{animation-delay:.05s} .ad-bar:nth-child(3) .ad-col{animation-delay:.1s} .ad-bar:nth-child(4) .ad-col{animation-delay:.15s}
.ad-bar:nth-child(5) .ad-col{animation-delay:.2s} .ad-bar:nth-child(6) .ad-col{animation-delay:.25s} .ad-bar:nth-child(7) .ad-col{animation-delay:.3s}
@keyframes ad-grow { from { transform:scaleY(0) } to { transform:scaleY(1) } }

/* timeline and table */
.ad-line { list-style:none; margin:.4rem 0 0; padding:0; display:grid; gap:.2rem; }
.ad-line li { display:flex; gap:.8rem; align-items:flex-start; padding:.45rem .6rem; border-radius:14px; transition:background .2s, transform .2s; }
.ad-line li:hover { background:#f4f1e8; transform:translateX(4px); }
.ad-line li i { width:10px; height:10px; border-radius:50%; background:var(--ad-green2); margin-top:.35rem; flex:none; box-shadow:0 0 0 4px #dcebe2; }
.ad-line b { font-size:.9rem; } .ad-line em { font-style:normal; color:var(--ad-mute); font-size:.8rem; margin-left:.4rem; }
.ad-line span { display:block; font-size:.75rem; color:var(--ad-mute); }
.ad-none { color:var(--ad-mute); padding:.6rem; }
.ad-table { width:100%; border-collapse:collapse; font-size:.88rem; } .ad-table th { text-align:left; color:var(--ad-mute);
  font-weight:600; font-size:.75rem; padding:.3rem .5rem; } .ad-table td { padding:.55rem .5rem; border-top:1px solid var(--ad-line); }
.ad-table tbody tr { transition:background .2s; } .ad-table tbody tr:hover { background:#f6f3ea; }
.ad-pill { border-radius:999px; padding:.15rem .7rem; font-size:.75rem; font-weight:600; }
.ad-pill.ok { background:#dcefd0; color:#2c5a1f; } .ad-pill.weak { background:#f6e3c8; color:#7a4a10; }

/* panel body widgets */
[data-testid="stMain"] [data-testid="stTextInputRootElement"], [data-testid="stMain"] [data-testid="stTextAreaRootElement"],
[data-testid="stMain"] [data-testid="stSelectbox"] div:has(> input), [data-testid="stMain"] [data-baseweb="select"] > div {
  background:#fbfaf5; border-color:var(--ad-line); border-radius:14px; }
[data-testid="stMain"] [data-testid="stForm"] { padding:1rem; text-align:left; background:#fbfaf5; border:1px solid var(--ad-line); border-radius:22px; }
[data-testid="stMain"] [data-testid="stExpander"] { background:#fbfaf5; border:1px solid var(--ad-line); border-radius:18px; }
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"] { background:#f4f9e4; border:1.5px dashed #a9c46a; border-radius:20px; }
[data-testid="stMain"] [data-testid="stDataFrame"], [data-testid="stMain"] [data-testid="stDataEditor"] { border-radius:16px; overflow:hidden;
  border:1px solid var(--ad-line); }
[data-testid="stMain"] [data-testid="stMetric"] { background:#fbfaf5; border:1px solid var(--ad-line); border-radius:18px; padding:.8rem 1rem; }
[data-testid="stMain"] [data-testid="stAlertContainer"] { border-radius:16px; }

/* login */
.st-key-adc_login { max-width:460px; margin:6vh auto 0; text-align:center; }
.st-key-adc_login h2 { margin:.2rem 0; } .st-key-adc_login p { color:var(--ad-mute); }
.ad-login-art .ad-blob { height:130px; }
@media (max-width:760px) { .ad-two { gap:1rem } [class*="st-key-adc_"] { padding:1.1rem } }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration:.01ms !important; animation-iteration-count:1 !important; } }
</style>
"""
