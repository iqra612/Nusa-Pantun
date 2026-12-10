"""The home page hero: a drawn kampung landscape whose mood the visitor chooses, and a pantun to match.

Everything is drawn in code (SVG and CSS), so there are no image files and nothing is loaded from the internet.
"""
import re
from html import escape

# Each mood changes the whole scene through CSS variables. `fireflies` and `rain` switch the effects.
MOODS = {
    "rindu": {
        "label": "Rindu", "tagline": "Senja di tebing sungai. Lampu rumah masih menyala.",
        "query": "saya rindu pada kekasih yang jauh", "fireflies": True, "rain": False,
        "vars": {"sky-top": "#2b2233", "sky-mid": "#8a5a56", "sky-low": "#e9a46a", "sun": "#ffd9a0",
                 "m1": "#b9786a", "m2": "#6a4650", "m3": "#221a22", "mist": "rgba(255,206,170,.34)",
                 "water-top": "#7a5058", "water-bottom": "#1f1720", "lamp": "#ffcf7a"},
    },
    "semangat": {
        "label": "Semangat", "tagline": "Subuh yang memberi harapan baharu.",
        "query": "semangat untuk bangkit selepas kegagalan", "fireflies": False, "rain": False,
        "vars": {"sky-top": "#3f5c7a", "sky-mid": "#e8b27a", "sky-low": "#ffe3a8", "sun": "#fff2c2",
                 "m1": "#a3adba", "m2": "#667b8b", "m3": "#263a4b", "mist": "rgba(255,240,210,.46)",
                 "water-top": "#e0bd8a", "water-bottom": "#2b4650", "lamp": "#ffe9a8"},
    },
    "syukur": {
        "label": "Syukur", "tagline": "Pagi yang tenang di tepi sawah.",
        "query": "bersyukur kepada Tuhan atas nikmat yang diberi", "fireflies": True, "rain": False,
        "vars": {"sky-top": "#18363a", "sky-mid": "#4f8a77", "sky-low": "#cfe3b0", "sun": "#f4f8d0",
                 "m1": "#7fae98", "m2": "#3f6e68", "m3": "#12302f", "mist": "rgba(220,245,225,.40)",
                 "water-top": "#86b9a0", "water-bottom": "#10302f", "lamp": "#f7e9a0"},
    },
    "sedih": {
        "label": "Sedih", "tagline": "Hujan turun. Hati pun berat.",
        "query": "saya berasa sedih dan kecewa", "fireflies": False, "rain": True,
        "vars": {"sky-top": "#1c2634", "sky-mid": "#3d5066", "sky-low": "#7f93a6", "sun": "#b9c8d6",
                 "m1": "#7a8da0", "m2": "#4b6076", "m3": "#141d29", "mist": "rgba(190,205,220,.52)",
                 "water-top": "#5f748a", "water-bottom": "#121b28", "lamp": "#ffc978"},
    },
    "cinta": {
        "label": "Cinta", "tagline": "Senja merah jambu. Hati berdebar.",
        "query": "cinta pandang pertama membuat hati berdebar", "fireflies": True, "rain": False,
        "vars": {"sky-top": "#3a2140", "sky-mid": "#b25a72", "sky-low": "#ffb48a", "sun": "#ffe0c2",
                 "m1": "#c06f80", "m2": "#7a4560", "m3": "#251630", "mist": "rgba(255,190,200,.36)",
                 "water-top": "#a85570", "water-bottom": "#241428", "lamp": "#ffd08a"},
    },
    "budi": {
        "label": "Budi", "tagline": "Petang keemasan. Jasa yang dikenang.",
        "query": "menghargai jasa dan budi seorang sahabat", "fireflies": True, "rain": False,
        "vars": {"sky-top": "#263b2c", "sky-mid": "#86803d", "sky-low": "#f1d98a", "sun": "#fff1b8",
                 "m1": "#a4a455", "m2": "#5d7a45", "m3": "#15291c", "mist": "rgba(250,236,170,.36)",
                 "water-top": "#b0a152", "water-bottom": "#18291f", "lamp": "#ffe08a"},
    },
}
DEFAULT_MOOD = "rindu"


def mood_or_default(value) -> str:
    return value if value in MOODS else DEFAULT_MOOD


def mood_vars_css(mood: str) -> str:
    """The CSS variables for a mood, as a style string."""
    return ";".join(f"--{k}:{v}" for k, v in MOODS[mood_or_default(mood)]["vars"].items())


def _fireflies(count: int = 16) -> str:
    """Little lights drifting over the water. Positions are fixed (not random) so the page is stable."""
    dots = []
    for i in range(count):
        x = (i * 37 + 11) % 100
        y = 52 + (i * 23) % 40
        delay = (i * 0.7) % 6
        size = 3 + (i % 3)
        dots.append(f'<i style="--x:{x}%;--y:{y}%;--d:{delay:.1f}s;--s:{size}px"></i>')
    return '<div class="flies">' + "".join(dots) + "</div>"


_SVG = """
<svg class="land" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" style="stop-color:var(--sky-top)"/><stop offset=".5" style="stop-color:var(--sky-mid)"/>
      <stop offset=".74" style="stop-color:var(--sky-low)"/>
    </linearGradient>
    <linearGradient id="water" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" style="stop-color:var(--water-top)"/><stop offset="1" style="stop-color:var(--water-bottom)"/>
    </linearGradient>
    <radialGradient id="glow"><stop offset="0" style="stop-color:var(--sun);stop-opacity:.95"/>
      <stop offset=".45" style="stop-color:var(--sun);stop-opacity:.28"/>
      <stop offset="1" style="stop-color:var(--sun);stop-opacity:0"/></radialGradient>
    <radialGradient id="lampglow"><stop offset="0" style="stop-color:var(--lamp);stop-opacity:.95"/>
      <stop offset="1" style="stop-color:var(--lamp);stop-opacity:0"/></radialGradient>
    <filter id="soft" x="-20%" y="-80%" width="140%" height="260%"><feGaussianBlur stdDeviation="22"/></filter>
  </defs>
  <rect width="1600" height="900" fill="url(#sky)"/>
  <circle class="sunglow" cx="980" cy="410" r="330" fill="url(#glow)"/>
  <circle cx="980" cy="410" r="54" style="fill:var(--sun)"/>
  <!-- far, hazy ranges -->
  <path style="fill:var(--m1);opacity:.78" d="M0 600 L90 540 L170 575 L260 500 L350 560 L450 480 L560 555 L650 505 L760 580 L860 520 L960 575 L1070 500 L1180 570 L1290 515 L1400 575 L1500 520 L1600 560 L1600 660 L0 660Z"/>
  <ellipse class="mist m-a" cx="800" cy="585" rx="950" ry="40" filter="url(#soft)" style="fill:var(--mist)"/>
  <path style="fill:var(--m2);opacity:.9" d="M180 650 L330 585 L470 625 L610 560 L760 630 L900 585 L1040 640 L1180 600 L1300 650 L1300 670 L180 670Z"/>
  <!-- right cliff, with a thin rim of light on its edge -->
  <path style="fill:var(--m2)" d="M1600 0 L1340 0 L1296 140 L1362 262 L1290 380 L1214 498 L1164 640 L1196 700 L1600 700Z"/>
  <path d="M1340 0 L1296 140 L1362 262 L1290 380 L1214 498 L1164 640" fill="none" style="stroke:var(--sun)" stroke-opacity=".26" stroke-width="2.4" stroke-linejoin="round"/>
  <!-- left cliff, darkest: it also sits behind the headline so the words stay readable -->
  <path style="fill:var(--m3)" d="M0 0 L318 0 L384 150 L346 296 L440 430 L512 568 L574 706 L0 744Z"/>
  <path d="M318 0 L384 150 L346 296 L440 430 L512 568 L574 706" fill="none" style="stroke:var(--sun)" stroke-opacity=".2" stroke-width="2.2" stroke-linejoin="round"/>
  <ellipse class="mist m-b" cx="720" cy="660" rx="1020" ry="52" filter="url(#soft)" style="fill:var(--mist)"/>
  <!-- the far shore and the kampung, on the right below the card -->
  <path style="fill:var(--m3)" d="M1010 705 Q1120 668 1230 690 Q1360 650 1480 676 Q1560 662 1600 672 L1600 760 L1010 760Z"/>
  <g style="fill:var(--m3);stroke:var(--m3)">
    <path d="M1252 700 Q1240 628 1262 556" fill="none" stroke-width="7" stroke-linecap="round"/>
    <path d="M1262 556 Q1228 534 1184 556 M1262 556 Q1304 528 1350 558 M1262 556 Q1240 518 1206 498 M1262 556 Q1290 514 1326 500 M1262 556 Q1262 524 1270 490" fill="none" stroke-width="5" stroke-linecap="round"/>
    <path d="M1330 640 Q1350 626 1412 580 Q1476 626 1500 640 L1490 650 L1340 650Z"/>
    <rect x="1348" y="650" width="132" height="44"/>
    <rect x="1354" y="694" width="6" height="34" stroke="none"/><rect x="1384" y="694" width="6" height="34" stroke="none"/>
    <rect x="1414" y="694" width="6" height="34" stroke="none"/><rect x="1444" y="694" width="6" height="34" stroke="none"/>
    <rect x="1472" y="694" width="6" height="34" stroke="none"/>
    <path d="M1350 694 L1322 730 L1334 730 L1362 694Z" stroke="none"/>
    <path d="M1180 706 Q1186 690 1196 706 M1150 712 Q1156 698 1166 712" fill="none" stroke-width="3"/>
  </g>
  <circle class="lamp" cx="1408" cy="668" r="44" fill="url(#lampglow)"/>
  <rect x="1398" y="658" width="21" height="24" rx="2" style="fill:var(--lamp)"/>
  <!-- the river -->
  <rect y="700" width="1600" height="200" fill="url(#water)"/>
  <ellipse class="reflect" cx="980" cy="790" rx="52" ry="130" fill="url(#glow)" opacity=".6"/>
  <ellipse cx="1408" cy="738" rx="14" ry="40" fill="url(#lampglow)" opacity=".5"/>
  <g class="ripples" style="stroke:var(--sun)" stroke-width="1.5" fill="none" stroke-linecap="round" opacity=".38">
    <path d="M610 760 h130 M880 786 h180 M1120 752 h96 M740 820 h220 M1030 842 h160 M480 850 h120 M1240 800 h110"/>
  </g>
  <g class="boat">
    <path style="fill:var(--m3)" d="M700 800 Q770 830 860 800 L842 818 Q780 840 718 818Z"/>
    <rect x="778" y="764" width="3" height="38" style="fill:var(--m3)"/>
    <circle cx="779" cy="762" r="26" fill="url(#lampglow)"/><circle cx="779" cy="762" r="4" style="fill:var(--lamp)"/>
  </g>
  <ellipse class="mist m-c" cx="900" cy="716" rx="1100" ry="32" filter="url(#soft)" style="fill:var(--mist)"/>
  <!-- reeds in the foreground -->
  <g style="stroke:var(--m3)" stroke-width="3" fill="none" stroke-linecap="round" opacity=".95">
    <path d="M1380 900 Q1372 820 1356 770 M1400 900 Q1402 810 1426 752 M1424 900 Q1430 830 1462 790 M1450 900 Q1440 840 1420 806 M1478 900 Q1490 830 1520 776 M1510 900 Q1508 846 1540 814 M1550 900 Q1548 840 1580 790"/>
  </g>
</svg>
"""


def scene_html(mood: str) -> str:
    """The background: landscape, mist, lights and rain. It sits behind everything else in the hero."""
    m = MOODS[mood_or_default(mood)]
    effects = (_fireflies() if m["fireflies"] else "") + ('<div class="rain"></div><div class="rain r2"></div>' if m["rain"] else "")
    return f'<div class="scene" style="{mood_vars_css(mood)}">{_SVG}{effects}<div class="vignette"></div></div>'


def last_word_span(line: str, css_class: str) -> str:
    """The line with its last word wrapped, so the rhyme can be coloured."""
    match = re.search(r"([A-Za-zÀ-ɏ'-]+)([^A-Za-zÀ-ɏ]*)$", line)
    if not match:
        return escape(line)
    head = escape(line[:match.start()])
    return f'{head}<span class="{css_class}">{escape(match.group(1))}</span>{escape(match.group(2))}'


def verse_html(lines: list[str], rhyme_label: str = "", mood_label: str = "") -> str:
    """A pantun as a card: pembayang dimmed, maksud bright, rhyming end words picked out.

    Verses that do not have four lines are shown plainly.
    """
    lines = [l.strip() for l in lines if l and l.strip()]
    rhymes = len(lines) == 4 and rhyme_label and rhyme_label != "Tiada rima"
    classes = ["pb", "pb", "mk", "mk"]
    spans = ["ra", "rb", "ra", "rb"]
    rows = []
    for i, line in enumerate(lines):
        kind = classes[i] if len(lines) == 4 else ("pb" if i < len(lines) // 2 else "mk")
        text = last_word_span(line, spans[i]) if rhymes else escape(line)
        rows.append(f'<div class="vl {kind}" style="--i:{i}">{text}</div>')
        if len(lines) == 4 and i == 1:
            rows.append('<div class="vsep"><span>maksud</span></div>')
    tag = f"Pantun untuk suasana {escape(mood_label.lower())}" if mood_label else "Pantun pilihan"
    return f'<div class="verse"><div class="vtag">{tag}</div>{"".join(rows)}</div>'


def pick(results: list[dict], roll: int) -> dict | None:
    """One verse from the search results. A different `roll` gives a different verse."""
    results = [r for r in results if r.get("lines")]
    return results[roll % len(results)] if results else None


SCENE_CSS = """
<style>
/* ---- the scene ---- */
.scene{position:absolute;inset:0;overflow:hidden;background:#15110f;transition:background .6s}
.scene .land{position:absolute;inset:0;width:100%;height:100%;animation:breathe 28s ease-in-out infinite alternate}
.scene .land *{transition:fill .9s,stop-color .9s}
@keyframes breathe{from{transform:scale(1.02) translateX(0)}to{transform:scale(1.08) translateX(-1.4%)}}
.mist{animation:drift 42s ease-in-out infinite alternate}
.m-b{animation-duration:58s;animation-direction:alternate-reverse}
.m-c{animation-duration:74s}
@keyframes drift{from{transform:translateX(-90px)}to{transform:translateX(120px)}}
.sunglow{transform-box:fill-box;transform-origin:center;animation:pulse 9s ease-in-out infinite alternate}
@keyframes pulse{from{opacity:.75;transform:scale(.96)}to{opacity:1;transform:scale(1.05)}}
.lamp{animation:flicker 6s ease-in-out infinite}
@keyframes flicker{0%,100%{opacity:.95}18%{opacity:.7}22%{opacity:1}60%{opacity:.82}}
.boat{animation:bob 7s ease-in-out infinite alternate}
@keyframes bob{from{transform:translate(0,0)}to{transform:translate(22px,5px)}}
.ripples{animation:ripple 14s linear infinite}
@keyframes ripple{from{transform:translateX(-30px)}to{transform:translateX(30px)}}
.reflect{animation:pulse 9s ease-in-out infinite alternate}
.vignette{position:absolute;inset:0;pointer-events:none;
  background:linear-gradient(90deg,rgba(9,6,5,.70) 0%,rgba(9,6,5,.38) 42%,rgba(9,6,5,0) 72%),
             linear-gradient(0deg,rgba(9,6,5,.5),rgba(9,6,5,0) 36%)}
.flies{position:absolute;inset:0;pointer-events:none}
.flies i{position:absolute;left:var(--x);top:var(--y);width:var(--s);height:var(--s);border-radius:50%;
  background:#f6f0a0;box-shadow:0 0 10px 3px rgba(246,240,160,.65);opacity:0;animation:fly 10s ease-in-out var(--d) infinite}
@keyframes fly{0%{opacity:0;transform:translate(0,0)}15%{opacity:.95}50%{opacity:.25;transform:translate(26px,-34px)}
  80%{opacity:.9}100%{opacity:0;transform:translate(-18px,-62px)}}
.rain{position:absolute;inset:0;pointer-events:none;opacity:.55;background-size:260px 260px;
  background-image:repeating-linear-gradient(104deg,transparent 0 22px,rgba(210,225,240,.40) 22px 23px);animation:rain .7s linear infinite}
.rain.r2{background-size:180px 180px;animation-duration:.5s;opacity:.34}
@keyframes rain{to{background-position:-60px 260px}}
@media (prefers-reduced-motion:reduce){.scene *{animation:none!important}}
</style>
"""

HERO_CSS = """
<style>
:root{--cta:#dfee74;--cta-ink:#1d2306;}
.block-container{max-width:none!important;padding:0!important}
.stMainBlockContainer [data-testid="stElementContainer"]:has(style){display:none}
/* Streamlit's invisible top bar would otherwise cover the menu pill and swallow its clicks */
header[data-testid="stHeader"],.stAppToolbar{pointer-events:none}
header[data-testid="stHeader"] button,header[data-testid="stHeader"] a,header[data-testid="stHeader"] [role="button"]{pointer-events:auto}
.st-key-hero{position:relative;overflow:hidden;isolation:isolate;min-height:min(94vh,820px);
  padding:16px clamp(18px,5vw,88px) 44px;gap:1.1rem;color:#fff}
.st-key-hero > [data-testid="stElementContainer"]:has(.scene){position:absolute;inset:0;z-index:-1;width:100%!important;height:100%}
.st-key-hero [data-testid="stHorizontalBlock"]:has(.hero-copy){align-items:flex-start}
.st-key-hero [data-testid="stHorizontalBlock"]:has(.hero-copy) > [data-testid="stColumn"]:last-child{padding-top:clamp(.5rem,6vh,4.2rem)}

/* ---- floating menu pill ---- */
.st-key-hero-nav{background:rgba(248,245,238,.95);backdrop-filter:blur(10px);border-radius:999px;
  padding:8px 10px 8px 16px;max-width:1040px;width:100%;margin:6px auto 0;gap:.2rem;align-items:center;
  box-shadow:0 8px 30px rgba(0,0,0,.28)}
.st-key-hero-nav a,.st-key-hero-nav a p{color:#3a342b!important;font-size:.92rem;font-weight:500;white-space:nowrap}
.st-key-hero-nav a:hover{color:#1d2306!important}
.st-key-hero-nav [data-testid="stElementContainer"]{display:flex;align-items:center}
.st-key-hero-nav [data-testid="stElementContainer"]:has(.brand){margin-right:auto}
.st-key-hero-nav p{margin:0}
.st-key-hero-nav [data-testid="stElementContainer"]:last-child a{background:var(--cta);border-radius:999px;padding:.45rem 1rem}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:1.05rem;color:#201a14;letter-spacing:.01em}
.brand b{display:grid;place-items:center;width:34px;height:34px;border-radius:10px;background:#2a2118;color:var(--cta);font-family:var(--serif);font-size:1.15rem}

/* ---- copy ---- */
.hero-copy{padding-top:clamp(.6rem,5vh,3.4rem)}
.hero-copy .eyebrow{display:inline-flex;gap:9px;align-items:center;font:600 .72rem/1 ui-monospace,Menlo,Consolas,monospace;
  letter-spacing:.14em;text-transform:uppercase;color:#e7f28e;border:1px solid rgba(255,255,255,.26);border-radius:999px;
  padding:8px 14px;background:rgba(0,0,0,.26)}
.hero-copy .eyebrow:before{content:"";width:7px;height:7px;border-radius:50%;background:#e7f28e;box-shadow:0 0 8px #e7f28e}
.hero-copy h1{font-family:var(--serif);font-weight:500;color:#fff!important;font-size:clamp(2.6rem,6.4vw,5.1rem);line-height:.98;
  letter-spacing:-.025em;margin:1rem 0 .9rem}
.hero-copy h1 em{font-style:italic;color:#f0e6b8}
.hero-copy p.lead{color:rgba(255,255,255,.84);max-width:33rem;font-size:1.08rem;line-height:1.58;margin:0}
.tagline{color:rgba(255,255,255,.72);font-size:.95rem;margin:.2rem 0 0;font-style:italic;font-family:var(--serif)}
.trust{display:flex;gap:10px 22px;flex-wrap:wrap;color:rgba(255,255,255,.72);font-size:.88rem;margin-top:.4rem}
.trust span+span:before{content:"|";margin-right:22px;opacity:.4}

/* ---- controls on the picture ---- */
.st-key-hero button{border-radius:999px!important;font-weight:600}
.st-key-hero button[kind="primary"],.st-key-hero button[kind="primaryFormSubmit"]{background:var(--cta)!important;color:var(--cta-ink)!important;border:0!important}
.st-key-hero button[kind="primary"]:hover{background:#eef88e!important;color:#10140a!important}
.st-key-hero button[kind="secondary"]{background:rgba(255,255,255,.10)!important;color:#fff!important;border:1px solid rgba(255,255,255,.38)!important;backdrop-filter:blur(6px)}
.st-key-hero button[kind="secondary"]:hover{background:rgba(255,255,255,.2)!important}
.st-key-hero button p{color:inherit!important}
.st-key-home_q [data-testid="stTextAreaRootElement"],.st-key-home_q [data-baseweb="textarea"],.st-key-home_q [data-baseweb="base-input"]{background:transparent!important;border:0!important;box-shadow:none!important}
.st-key-home_q textarea{background:rgba(14,10,8,.52)!important;color:#fff!important;border:1px solid rgba(255,255,255,.32)!important;
  border-radius:18px!important;backdrop-filter:blur(8px)}
.st-key-home_q textarea::placeholder{color:rgba(255,255,255,.62)!important}
.st-key-home_q [data-testid="InputInstructions"],.st-key-home_q small{color:rgba(255,255,255,.55)!important}
.st-key-mood label,.st-key-mood p{color:#fff!important}
.st-key-mood [data-testid="stButtonGroup"] button{background:rgba(255,255,255,.12)!important;color:#fff!important;
  border:1px solid rgba(255,255,255,.34)!important;backdrop-filter:blur(6px)}
.st-key-mood [data-testid="stButtonGroup"] button[aria-checked="true"],.st-key-mood [data-testid="stButtonGroup"] button[kind="pillsActive"]{
  background:var(--cta)!important;color:var(--cta-ink)!important;border-color:var(--cta)!important}
.st-key-mood [data-testid="stButtonGroup"]>div{flex-wrap:wrap;row-gap:.45rem}
.mood-note{color:rgba(255,255,255,.72)!important;font:600 .72rem/1 ui-monospace,Menlo,Consolas,monospace!important;letter-spacing:.14em;text-transform:uppercase;margin:1.4rem 0 .5rem!important}

/* ---- the pantun card ---- */
.st-key-hero-card{background:rgba(16,12,10,.50);backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,.2);
  border-radius:26px;padding:22px 26px 18px;box-shadow:0 18px 50px rgba(0,0,0,.35);gap:.7rem}
.verse .vtag{font:600 .72rem/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.14em;text-transform:uppercase;color:#e7f28e;margin-bottom:14px}
.vl{font-family:var(--serif);font-size:clamp(1.12rem,1.9vw,1.42rem);line-height:1.55;opacity:0;transform:translateY(8px);
  animation:rise .9s ease forwards;animation-delay:calc(var(--i)*.38s + .15s)}
@keyframes rise{to{opacity:1;transform:none}}
.vl.pb{font-style:italic;color:rgba(255,255,255,.66)}
.vl.mk{color:#fff}
.vsep{display:flex;align-items:center;gap:10px;margin:8px 0 6px;color:rgba(255,255,255,.5);font:600 .68rem/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.14em;text-transform:uppercase}
.vsep:before,.vsep:after{content:"";flex:1;height:1px;background:rgba(255,255,255,.22)}
.ra{color:#f6d98a;border-bottom:1px solid rgba(246,217,138,.55)}
.rb{color:#a9e6cb;border-bottom:1px solid rgba(169,230,203,.55)}
.vmeta{color:rgba(255,255,255,.62);font-size:.82rem;margin:12px 0 4px}
.st-key-home-body{max-width:1120px;margin:0 auto;padding:2.4rem 1.2rem 5rem}
.sec-eyebrow{display:block;color:var(--cta);font:600 .74rem/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.16em;text-transform:uppercase;margin-bottom:.5rem}
.sec-title{font-family:var(--serif)!important;color:#f6eecd!important;font-weight:500!important;font-size:clamp(1.6rem,3vw,2.2rem)!important;
  letter-spacing:-.01em;margin:0 0 1.1rem!important;padding:0!important;text-shadow:0 2px 14px rgba(0,0,0,.35)}
.st-key-home-body button{border-radius:999px!important;padding:.85rem 1.1rem!important;min-height:3.1rem;font-weight:600;font-size:1.02rem!important;
  background:linear-gradient(135deg,rgba(255,255,255,.17),rgba(255,255,255,.07))!important;color:#fff!important;border:1px solid rgba(255,255,255,.34)!important;
  backdrop-filter:blur(10px);box-shadow:0 6px 20px rgba(0,0,0,.22);animation:chipIn .55s ease both;
  transition:transform .22s cubic-bezier(.2,.8,.2,1),background .25s,color .25s,box-shadow .25s,border-color .25s}
.st-key-home-body button p{color:inherit!important;font-size:1.02rem!important;letter-spacing:.01em}
.st-key-home-body button [data-testid="stIconMaterial"]{color:var(--cta)!important;transition:transform .3s,color .25s}
.st-key-home-body button:hover{background:var(--cta)!important;color:var(--cta-ink)!important;border-color:var(--cta)!important;
  transform:translateY(-4px) scale(1.03);box-shadow:0 14px 30px rgba(223,238,116,.32)}
.st-key-home-body button:hover [data-testid="stIconMaterial"]{color:var(--cta-ink)!important;transform:rotate(18deg) scale(1.2)}
.st-key-home-body button:active{transform:translateY(-1px) scale(.98)}
.st-key-home-body button:focus-visible{outline:3px solid var(--cta);outline-offset:3px}
.st-key-home-body [data-testid="stColumn"]:nth-child(2) button{animation-delay:.06s}.st-key-home-body [data-testid="stColumn"]:nth-child(3) button{animation-delay:.12s}
.st-key-home-body [data-testid="stColumn"]:nth-child(4) button{animation-delay:.18s}.st-key-home-body [data-testid="stColumn"]:nth-child(5) button{animation-delay:.24s}
.st-key-home-body [data-testid="stColumn"]:nth-child(6) button{animation-delay:.3s}
@keyframes chipIn{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.scene *,.vl{animation:none!important}.vl{opacity:1;transform:none}}
@media (max-width:900px){
  .st-key-hero{min-height:auto;padding-top:58px}
  .scene{background:linear-gradient(180deg,var(--sky-top),var(--sky-mid) 55%,var(--sky-low))}
  .scene .land{top:auto;bottom:0;height:auto;width:900px;aspect-ratio:16/9;left:50%;margin-left:-450px;-webkit-mask-image:linear-gradient(180deg,transparent 0,#000 26%);mask-image:linear-gradient(180deg,transparent 0,#000 26%)}
  .vignette{background:linear-gradient(0deg,rgba(9,6,5,.55),rgba(9,6,5,.30) 55%,rgba(9,6,5,.55))}
  .st-key-hero-nav{border-radius:999px;padding:6px 8px 6px 12px}
  .st-key-hero-nav [data-testid="stElementContainer"]:not(:has(.brand)):not(:last-child){display:none}
  .st-key-hero-card{padding:18px 18px 14px}
}
</style>
"""
