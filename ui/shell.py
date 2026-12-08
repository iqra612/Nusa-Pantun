"""The look shared by every public page: the home page's dusk landscape, glass cards, and small animations.

A page opts in by calling `page(...)` first. The Admin page does not, so it keeps the plain cream look until
it is redesigned. All of this CSS lives only while a page that called `page()` is on screen.
"""
from html import escape

import streamlit as st

from . import hero as H

_STAGGER = "".join(
    f'[data-testid="stLayoutWrapper"]:nth-child({i}) > [class*="st-key-card-"]{{animation-delay:{(i - 1) * 60}ms}}\n'
    for i in range(1, 15)
)

SHELL_CSS = """
<style>
:root{--cta:#dfee74;--cta-ink:#1d2306}
@property --p{syntax:"<number>";initial-value:0;inherits:false}

/* ---- the page: dark, with the landscape fixed behind it ---- */
html,body{background:#120e0c!important}
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stHeader"]{background:transparent!important}
[data-testid="stMain"]{--bg:#120e0c;--surface:rgba(255,255,255,.075);--soft:rgba(255,255,255,.11);--ink:#f4efe4;
  --muted:rgba(244,239,228,.70);--line:rgba(255,255,255,.17);--green:#f2e9c4;--green-soft:rgba(223,238,116,.17);
  --gold:#f6d98a;--neg:rgba(255,255,255,.42);color:var(--ink)}
[data-testid="stElementContainer"]:has(.page-scene){position:fixed;inset:0;z-index:-1;width:100vw!important;height:100vh!important;margin:0}
.page-scene{position:absolute;inset:0}
.page-scene .vignette{background:linear-gradient(180deg,rgba(9,6,5,.26),rgba(9,6,5,.55) 55%,rgba(9,6,5,.74))}
[data-testid="stToolbar"] *,[data-testid="stHeader"] button{color:rgba(255,255,255,.78)!important}
.stMainBlockContainer{animation:pgFade .55s ease both}
@keyframes pgFade{from{opacity:0}to{opacity:1}}
@keyframes pgRise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}

/* ---- text ---- */
[data-testid="stMain"] [data-testid="stMarkdownContainer"] :where(p,li,td,th){color:var(--ink)}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p.note,[data-testid="stMain"] .note{color:var(--muted)!important}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3,[data-testid="stMain"] h4{color:var(--green)!important;font-family:var(--serif)}
[data-testid="stMain"] [data-testid="stCaptionContainer"],[data-testid="stMain"] [data-testid="stCaptionContainer"] *{color:var(--muted)!important}
[data-testid="stMain"] hr{border-color:var(--line)!important}
[data-testid="stMain"] a{color:#f6e7a6}

[data-testid="stMain"] [data-testid="stCaptionContainer"]{text-shadow:0 1px 8px rgba(0,0,0,.65)}
[data-testid="stMain"] [data-testid="stTooltipIcon"] svg,[data-testid="stMain"] [data-testid="stTextInputRootElement"] button svg{color:var(--ink)!important;fill:var(--ink)!important;opacity:.8}
[data-testid="stMain"] [data-testid="stForm"]:not(:has(input[aria-label="Ayat carian"])){max-width:680px}
/* ---- the page banner ---- */
.pg-banner{padding:clamp(.4rem,3vh,1.6rem) 0 1.2rem}
.pg-eyebrow{display:inline-flex;gap:9px;align-items:center;font:600 .72rem/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.14em;
  text-transform:uppercase;color:#e7f28e;border:1px solid rgba(255,255,255,.26);border-radius:999px;padding:8px 14px;background:rgba(0,0,0,.28);
  animation:pgRise .7s ease both}
.pg-eyebrow:before{content:"";width:7px;height:7px;border-radius:50%;background:#e7f28e;box-shadow:0 0 8px #e7f28e}
.pg-banner h1{font-family:var(--serif)!important;font-weight:500!important;color:#fff!important;font-size:clamp(2.2rem,5.2vw,3.7rem)!important;
  line-height:1.02!important;letter-spacing:-.02em!important;margin:.9rem 0 .5rem!important;padding:0!important;animation:pgRise .8s .08s ease both}
.pg-banner p.pg-sub{color:rgba(255,255,255,.80)!important;max-width:42rem;font-size:1.06rem;line-height:1.55;margin:0;animation:pgRise .8s .18s ease both}
.pg-wave{height:10px;width:min(300px,70%);margin-top:1.1rem;opacity:.85;animation:pgRise .8s .28s ease both,wave 4s linear infinite;
  background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='40' height='10'><path d='M0 5 Q10 0 20 5 T40 5' fill='none' stroke='%23dfee74' stroke-opacity='.7' stroke-width='1.5'/></svg>") repeat-x;background-size:40px 10px}
@keyframes wave{to{background-position:40px 0}}

/* ---- buttons ---- */
[data-testid="stMain"] button,[data-testid="stMain"] a[kind]{border-radius:999px!important;font-weight:600;transition:transform .18s ease,background .2s,box-shadow .2s,border-color .2s}
[data-testid="stMain"] button[kind="primary"],[data-testid="stMain"] button[kind="primaryFormSubmit"]{background:var(--cta)!important;color:var(--cta-ink)!important;border:0!important}
[data-testid="stMain"] button[kind="primary"]:hover,[data-testid="stMain"] button[kind="primaryFormSubmit"]:hover{background:#eef88e!important;color:#10140a!important;transform:translateY(-2px);box-shadow:0 8px 22px rgba(223,238,116,.28)}
[data-testid="stMain"] button[kind="secondary"],[data-testid="stMain"] button[kind="secondaryFormSubmit"],[data-testid="stMain"] .stLinkButton a{background:rgba(255,255,255,.10)!important;color:#fff!important;
  border:1px solid rgba(255,255,255,.34)!important;backdrop-filter:blur(6px)}
[data-testid="stMain"] button[kind="secondary"]:hover,[data-testid="stMain"] .stLinkButton a:hover{background:rgba(255,255,255,.2)!important;transform:translateY(-2px);border-color:rgba(223,238,116,.7)!important}
[data-testid="stMain"] button:active{transform:translateY(0) scale(.98)}
[data-testid="stMain"] button p,[data-testid="stMain"] .stLinkButton a p{color:inherit!important}
[data-testid="stMain"] [data-testid="stPageLink"] a{color:#f6e7a6!important;border-radius:999px;border:1px solid rgba(255,255,255,.26);background:rgba(255,255,255,.07);padding:.4rem 1rem;justify-content:center;transition:background .2s,transform .18s,border-color .2s}
[data-testid="stMain"] [data-testid="stPageLink"] a:hover{background:rgba(255,255,255,.16);transform:translateY(-2px);border-color:rgba(223,238,116,.6)}

/* ---- fields ---- */
[data-testid="stMain"] input,[data-testid="stMain"] textarea{color:var(--ink)!important;caret-color:var(--cta)}
[data-testid="stMain"] [data-baseweb="input"],[data-testid="stMain"] [data-baseweb="base-input"],[data-testid="stMain"] [data-testid="stTextAreaRootElement"],
[data-testid="stMain"] [data-testid="stTextInputRootElement"],[data-testid="stMain"] [data-testid="stNumberInputContainer"]{background:rgba(255,255,255,.08)!important;border:1px solid var(--line)!important;border-radius:16px!important;
  transition:border-color .2s,box-shadow .2s,background .2s}
[data-testid="stMain"] [data-baseweb="input"]:hover,[data-testid="stMain"] [data-testid="stTextInputRootElement"]:hover,[data-testid="stMain"] [data-testid="stTextAreaRootElement"]:hover{border-color:rgba(255,255,255,.34)!important}
[data-testid="stMain"] [data-baseweb="input"]:focus-within,[data-testid="stMain"] [data-testid="stTextInputRootElement"]:focus-within,[data-testid="stMain"] [data-testid="stTextAreaRootElement"]:focus-within,
[data-testid="stMain"] [data-testid="stNumberInputContainer"]:focus-within{border-color:var(--cta)!important;box-shadow:0 0 0 3px rgba(223,238,116,.20)!important;background:rgba(255,255,255,.12)!important}
[data-testid="stMain"] input,[data-testid="stMain"] textarea{background:transparent!important;border:0!important}
[data-testid="stMain"] [data-testid="stSelectbox"] div:has(>input),[data-testid="stMain"] [data-testid="stMultiSelect"] div:has(>input){background-color:rgba(255,255,255,.08)!important;border:1px solid var(--line)!important;border-radius:16px!important;transition:border-color .2s,box-shadow .2s}
[data-testid="stMain"] [data-testid="stSelectbox"] div:has(>input):hover{border-color:rgba(255,255,255,.34)!important}
[data-testid="stMain"] [data-testid="stSelectbox"] div:has(>input):focus-within{border-color:var(--cta)!important;box-shadow:0 0 0 3px rgba(223,238,116,.20)!important}
[data-testid="stMain"] [data-testid="stSelectbox"] input{color:var(--ink)!important}
[data-testid="stMain"] [data-testid="stSelectbox"] button,[data-testid="stMain"] [data-testid="stSelectbox"] button svg{color:var(--ink)!important;fill:var(--ink)!important;background:transparent!important;border:0!important}
[data-testid="stMain"] [data-testid="stNumberInputContainer"] button svg{fill:var(--ink)!important}
[data-testid="stMain"] [data-testid="stNumberInputContainer"] button{background:transparent!important;border:0!important}
[data-testid="stMain"] [data-testid="stForm"]{background:rgba(16,12,10,.52);backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,.18)!important;border-radius:26px;
  padding:1.3rem 1.4rem;box-shadow:0 18px 50px rgba(0,0,0,.30);animation:pgRise .7s .1s ease both}
[data-testid="stMain"] [data-testid="stExpander"]{background:rgba(255,255,255,.06);border:1px solid var(--line)!important;border-radius:18px;transition:border-color .2s}
[data-testid="stMain"] [data-testid="stExpander"]:hover{border-color:rgba(223,238,116,.45)!important}
[data-testid="stMain"] [data-testid="stExpander"] summary,[data-testid="stMain"] [data-testid="stExpander"] summary *{color:var(--ink)!important}
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"]{background:rgba(255,255,255,.06);border:1px dashed rgba(255,255,255,.3);border-radius:16px}
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"] *{color:var(--ink)!important}
[data-testid="stMain"] [data-testid="stAlert"],[data-testid="stMain"] [data-testid="stAlertContainer"]{background:rgba(255,255,255,.08)!important;border:1px solid var(--line);border-left:4px solid #9fd0f0;border-radius:16px;backdrop-filter:blur(8px)}
[data-testid="stMain"] [data-testid="stAlert"] *,[data-testid="stMain"] [data-testid="stAlertContainer"] *{color:var(--ink)!important}
[data-testid="stMain"] [data-testid="stAlert"]:has([data-testid="stAlertContentWarning"]),[data-testid="stMain"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]){border-left-color:#f6d98a}
[data-testid="stMain"] [data-testid="stAlert"]:has([data-testid="stAlertContentError"]),[data-testid="stMain"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]){border-left-color:#ff9b8a}
[data-testid="stMain"] [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]),[data-testid="stMain"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]){border-left-color:var(--cta)}

/* ---- pantun cards ---- */
[class*="st-key-card-"]{position:relative;overflow:hidden;background:rgba(16,12,10,.50)!important;backdrop-filter:blur(14px);
  border:1px solid rgba(255,255,255,.16)!important;border-radius:22px!important;padding:.9rem 1.1rem!important;
  transition:transform .26s ease,border-color .26s,box-shadow .26s,background .26s;animation:cardIn .7s cubic-bezier(.2,.8,.2,1) both}
[class*="st-key-card-"]:hover{transform:translateY(-4px);border-color:rgba(223,238,116,.55)!important;background:rgba(24,18,14,.64)!important;
  box-shadow:0 18px 44px rgba(0,0,0,.42),0 0 0 1px rgba(223,238,116,.10)}
[class*="st-key-card-"]:after{content:"";position:absolute;inset:0;pointer-events:none;transform:translateX(-130%);transition:transform .9s ease;
  background:linear-gradient(115deg,transparent 38%,rgba(255,255,255,.07) 50%,transparent 62%)}
[class*="st-key-card-"]:hover:after{transform:translateX(130%)}
[class*="st-key-card-"][class*="-sel"]{border-color:var(--cta)!important;box-shadow:0 0 0 1px rgba(223,238,116,.38),0 14px 40px rgba(0,0,0,.36)}
.st-key-card-detail{animation:none!important}.st-key-card-detail:hover{transform:none}
@keyframes cardIn{from{opacity:0;transform:translateY(18px) scale(.985)}to{opacity:1;transform:none}}
""" + _STAGGER + """
.ptitle{font-family:var(--serif);font-size:1.15rem;font-weight:600;color:#fff!important;margin:0 0 .3rem}
.pbody{font-family:var(--serif);line-height:1.7;margin:.35rem 0 .6rem;font-size:1.04rem}
.pbody .pb{font-style:italic;color:rgba(255,255,255,.66)!important}
.pbody .mk{display:block;margin-top:.4rem;color:#fff}
.ra{color:#f6d98a;border-bottom:1px solid rgba(246,217,138,.55)}
.rb{color:#a9e6cb;border-bottom:1px solid rgba(169,230,203,.55)}
.chip{background:rgba(223,238,116,.14);color:#e9f39a;border:1px solid rgba(223,238,116,.30);transition:transform .18s,background .2s}
.chip:hover{transform:translateY(-2px) scale(1.04);background:rgba(223,238,116,.26)}
.chip.alt{background:rgba(255,255,255,.08);color:rgba(255,255,255,.78);border-color:rgba(255,255,255,.18)}
.rank{background:rgba(246,217,138,.18);color:#f6d98a}
.makna{background:rgba(246,217,138,.10);border:1px solid rgba(246,217,138,.28);color:var(--ink);border-radius:14px}
.empty{position:relative;border:1px dashed rgba(255,255,255,.28);background:rgba(16,12,10,.42);backdrop-filter:blur(10px);border-radius:22px;color:var(--muted);animation:pgRise .7s ease both}
.empty:before{content:"";display:block;width:46px;height:46px;margin:0 auto 1rem;border-radius:50%;border:2px solid rgba(223,238,116,.65);animation:pulseRing 2.6s ease-out infinite}
@keyframes pulseRing{0%{transform:scale(.7);opacity:1}100%{transform:scale(1.5);opacity:0}}
.empty .serif{color:#fff}

/* ---- the match ring ---- */
.ringwrap{display:flex;flex-direction:column;align-items:center;gap:.25rem}
.ring{--p:var(--v);width:62px;height:62px;border-radius:50%;display:grid;place-items:center;position:relative;
  background:conic-gradient(var(--cta) calc(var(--p)*1%),rgba(255,255,255,.14) 0);animation:ringIn 1.2s cubic-bezier(.2,.8,.2,1) both}
.ring:before{content:"";position:absolute;inset:6px;border-radius:50%;background:#171210}
.ring span{position:relative;font-family:var(--serif);font-weight:700;font-size:1.02rem;color:#fff}
.ring span small{font-size:.65rem;font-weight:400;margin-left:1px}
.ringwrap small.lbl{font-size:.7rem;color:var(--muted);letter-spacing:.06em;text-transform:uppercase}
@keyframes ringIn{from{--p:0}}

/* ---- SHAP and keyword bars grow into place ---- */
.shap-row,.kw-row{border-radius:10px;padding:.12rem .35rem;transition:background .2s}
.shap-row:hover,.kw-row:hover{background:rgba(255,255,255,.08)}
.shap-track,.kw-row .kw-track{background:rgba(255,255,255,.12)}
.shap-fill,.kw-fill{transform:scaleX(0);animation:grow 1s .25s cubic-bezier(.2,.8,.2,1) forwards}
.shap-fill.pos{background:var(--cta);transform-origin:left center}.shap-fill.neg{background:rgba(255,255,255,.45);transform-origin:right center}
.kw-fill{background:var(--gold);transform-origin:left center}
@keyframes grow{to{transform:scaleX(1)}}

/* ---- the About page ---- */
.panel{background:rgba(16,12,10,.50);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.16);border-radius:22px;padding:1.2rem 1.4rem;
  animation:pgRise .7s ease both;transition:transform .26s,border-color .26s,box-shadow .26s}
.panel:hover{border-color:rgba(223,238,116,.45);box-shadow:0 14px 36px rgba(0,0,0,.35)}
.panel p{margin:0;line-height:1.6;color:var(--ink)}
.sect{font-family:var(--serif);font-size:1.5rem;font-weight:600;color:#f2e9c4;margin:2.2rem 0 .9rem}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}
.step{position:relative;background:rgba(16,12,10,.50);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.16);border-radius:22px;
  padding:1.1rem 1.15rem 1.2rem;animation:cardIn .7s cubic-bezier(.2,.8,.2,1) both;transition:transform .26s,border-color .26s,box-shadow .26s,background .26s}
.step:nth-child(2){animation-delay:.07s}.step:nth-child(3){animation-delay:.14s}.step:nth-child(4){animation-delay:.21s}.step:nth-child(5){animation-delay:.28s}
.step:hover{transform:translateY(-6px);border-color:rgba(223,238,116,.55);background:rgba(24,18,14,.66);box-shadow:0 18px 44px rgba(0,0,0,.42)}
.step b.n{display:grid;place-items:center;width:34px;height:34px;border-radius:50%;margin-bottom:.7rem;font-family:var(--serif);
  background:rgba(223,238,116,.16);color:#e9f39a;border:1px solid rgba(223,238,116,.4);transition:background .25s,color .25s,transform .35s}
.step:hover b.n{background:var(--cta);color:var(--cta-ink);transform:rotate(-8deg) scale(1.08)}
.step h4{font-family:var(--serif);font-size:1.08rem;margin:0 0 .35rem;color:#fff!important}
.step p{margin:0;font-size:.93rem;line-height:1.55;color:rgba(255,255,255,.76)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}
.tile{background:rgba(16,12,10,.50);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.16);border-radius:22px;padding:1.1rem 1.2rem;
  animation:cardIn .7s cubic-bezier(.2,.8,.2,1) both;transition:transform .26s,border-color .26s}
.tile:hover{transform:translateY(-4px);border-color:rgba(223,238,116,.5)}
.tile small{display:block;font:600 .7rem/1 ui-monospace,Menlo,Consolas,monospace;letter-spacing:.14em;text-transform:uppercase;color:#e7f28e;margin-bottom:.6rem}
.tile strong{font-family:var(--serif);font-size:1.35rem;font-weight:600;color:#fff}
.limits{display:grid;gap:10px}
.limit{display:flex;gap:12px;align-items:flex-start;background:rgba(16,12,10,.46);border:1px solid rgba(255,255,255,.14);border-radius:18px;padding:.85rem 1.1rem;
  line-height:1.55;animation:pgRise .7s ease both;transition:transform .22s,border-color .22s,background .22s}
.limit:hover{transform:translateX(6px);border-color:rgba(223,238,116,.45);background:rgba(24,18,14,.6)}
.limit:before{content:"";flex:0 0 8px;height:8px;margin-top:.55rem;border-radius:50%;background:var(--cta);box-shadow:0 0 8px rgba(223,238,116,.7)}

@media (prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important}.shap-fill,.kw-fill{transform:none}}
@media (max-width:760px){.pg-banner h1{font-size:2.2rem!important}}
</style>
"""


def page(title: str, subtitle: str = "", eyebrow: str = "PIRS", mood: str | None = None) -> None:
    """Start a public page: apply the shared look, draw the landscape behind it, and show the banner.

    The landscape follows the mood the visitor chose on the home page.
    """
    chosen = H.mood_or_default(mood or st.session_state.get("mood"))
    st.markdown(H.SCENE_CSS + SHELL_CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="page-scene">{H.scene_html(chosen)}</div>', unsafe_allow_html=True)
    sub = f'<p class="pg-sub">{escape(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f'<div class="pg-banner"><span class="pg-eyebrow">{escape(eyebrow)}</span><h1>{escape(title)}</h1>{sub}'
        '<div class="pg-wave"></div></div>',
        unsafe_allow_html=True,
    )
