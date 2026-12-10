"""Cream and dark-green theme (see .streamlit/config.toml for the base colours)."""
from pathlib import Path

import streamlit as st

LOGO = Path(__file__).parent / "assets" / "logo.svg"

CSS = """
<style>
:root{--bg:#FAF6EE;--surface:#FFFDF8;--soft:#F1EBDD;--ink:#25302A;--muted:#7C7766;--line:#E6DDC9;
--green:#2F5D46;--green-soft:#E6EDE3;--gold:#B8923A;--neg:#A89F8A;
--serif:'Iowan Old Style','Palatino Linotype',Palatino,Georgia,serif;}
html,body,[data-testid="stAppViewContainer"]{background:var(--bg);color:var(--ink);}
[data-testid="stHeader"]{background:transparent;}
.block-container{max-width:1120px;padding-top:2.2rem;padding-bottom:4rem;}
textarea::placeholder,input::placeholder{color:#6B6655!important;opacity:1!important;}
[data-baseweb="select"] *{color:var(--ink)!important;}
[data-testid="stWidgetLabel"],[data-testid="stWidgetLabel"] *,[data-testid="stWidgetLabel"] label{color:var(--ink)!important;opacity:1!important;}
h1,h2,h3,.serif{font-family:var(--serif);color:var(--green);letter-spacing:-.01em;font-weight:600;}
.hero{text-align:center;padding:2.2rem 0 1.2rem;}
.hero h1{font-size:clamp(2.2rem,5vw,3.6rem);line-height:1.08;margin:0 0 .8rem;}
.hero p{color:var(--muted);max-width:34rem;margin:0 auto;font-size:1.05rem;}
.stButton>button,.stFormSubmitButton>button,.stDownloadButton>button,.stLinkButton>a{border-radius:10px;
border:1px solid var(--line);background:var(--surface);color:var(--ink);font-weight:500;}
.stButton>button:hover,.stLinkButton>a:hover{border-color:var(--green);color:var(--green);}
.stButton>button[kind="primary"],.stFormSubmitButton>button[kind="primaryFormSubmit"]{background:var(--green);
border-color:var(--green);color:#FAF6EE;}
.stButton>button[kind="primary"]:hover{background:#264C3A;color:#fff;}
.stButton>button:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid var(--gold);outline-offset:2px;}
textarea,input[type="text"],input[type="password"],[data-baseweb="select"]>div{background:var(--surface)!important;
border-radius:10px!important;}
[class*="st-key-card-"]{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:.4rem .5rem;}
[class*="st-key-card-"][class*="-sel"]{border-color:var(--green);background:#F3F7F0;}
.ptitle{font-family:var(--serif);font-size:1.12rem;font-weight:600;color:var(--green);margin:0 0 .2rem;}
.pbody{font-family:var(--serif);line-height:1.65;margin:.2rem 0 .5rem;}
.pbody .pb{font-style:italic;color:#4B574F;}
.pbody .mk{display:block;margin-top:.35rem;}
.chip{display:inline-block;background:var(--green-soft);color:var(--green);border-radius:99px;padding:.05rem .65rem;
font-size:.78rem;margin:0 .3rem .3rem 0;}
.chip.alt{background:var(--soft);color:#5E594A;}
.pct{text-align:right;font-family:var(--serif);font-size:1.9rem;font-weight:700;color:var(--green);line-height:1;}
.pct small{display:block;font-family:inherit;font-size:.72rem;font-weight:400;color:var(--muted);margin-top:.2rem;}
.rank{display:inline-block;background:#F3E7C4;color:#7A5C14;border-radius:99px;padding:0 .55rem;font-size:.75rem;
margin-right:.5rem;}
.panel-title{font-family:var(--serif);font-size:1.05rem;color:var(--green);margin:.9rem 0 .2rem;font-weight:600;}
.note{color:var(--muted);font-size:.85rem;}
.makna{background:#F8F0E2;border-radius:10px;padding:.6rem .9rem;margin:.4rem 0;}
.shap-row{display:flex;align-items:center;gap:.6rem;margin:.28rem 0;font-size:.88rem;}
.shap-label{flex:0 0 9.5rem;}
.shap-track{position:relative;flex:1;height:10px;background:var(--soft);border-radius:99px;}
.shap-track:after{content:"";position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--neg);}
.shap-fill{position:absolute;top:0;bottom:0;border-radius:99px;}
.shap-fill.pos{background:var(--green);}.shap-fill.neg{background:var(--neg);}
.shap-val{flex:0 0 3.6rem;text-align:right;font-variant-numeric:tabular-nums;}
.kw-row{display:flex;align-items:center;gap:.6rem;margin:.25rem 0;font-size:.88rem;}
.kw-row .kw-track{flex:1;height:8px;background:var(--soft);border-radius:99px;}
.kw-row .kw-fill{height:100%;background:var(--gold);border-radius:99px;}
.empty{border:1px dashed var(--line);border-radius:14px;text-align:center;padding:2.5rem 1rem;color:var(--muted);}
.empty .serif{font-size:1.3rem;display:block;margin-bottom:.3rem;}
@media (max-width:640px){.shap-label{flex-basis:6.5rem;}.pct{font-size:1.5rem;}}

/* ---- sidebar: a floating glass panel over the full-screen background ---- */
html,body,[data-testid="stAppViewContainer"]{background:transparent!important;}
@property --sky-top{syntax:"<color>";inherits:true;initial-value:#2b2233}
@property --sky-mid{syntax:"<color>";inherits:true;initial-value:#8a5a56}
@property --sky-low{syntax:"<color>";inherits:true;initial-value:#e9a46a}
@property --m3{syntax:"<color>";inherits:true;initial-value:#221a22}
:root{transition:--sky-top .9s ease,--sky-mid .9s ease,--sky-low .9s ease,--m3 .9s ease}
.stApp{background:radial-gradient(380px 640px at 0% 12%,color-mix(in srgb,var(--sky-mid) 80%,transparent),transparent 65%),
radial-gradient(380px 700px at 0% 96%,color-mix(in srgb,var(--sky-low) 70%,transparent),transparent 62%),
linear-gradient(180deg,var(--sky-top),var(--m3));background-attachment:fixed;}
[data-testid="stSidebar"]{background:transparent!important;border:0!important;box-shadow:none!important;}
[data-testid="stSidebar"]>div:first-child{background:transparent!important;}
[data-testid="stSidebarContent"]{margin:14px 0 14px 14px;height:calc(100% - 28px)!important;border-radius:28px;display:flex;flex-direction:column;
background:linear-gradient(165deg,color-mix(in srgb,var(--sky-mid) 46%,rgba(255,255,255,.16)),color-mix(in srgb,var(--sky-top) 40%,rgba(255,255,255,.04)) 55%,color-mix(in srgb,var(--sky-low) 42%,rgba(255,255,255,.08)));
backdrop-filter:blur(26px) saturate(1.5);-webkit-backdrop-filter:blur(26px) saturate(1.5);
border:1px solid rgba(255,255,255,.30);box-shadow:0 24px 60px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.35);animation:sbIn .6s ease both;}
@keyframes sbIn{from{opacity:0;transform:translateX(-16px)}to{opacity:1;transform:none}}
[data-testid="stSidebar"] *{color:#f7f1e6!important;}
[data-testid="stSidebarHeader"]{padding:1.3rem 1.3rem .4rem;align-items:center;}
[data-testid="stSidebarHeader"]::before{content:"PIRS";font-size:1.35rem;font-weight:700;letter-spacing:.03em;color:#fff;padding-left:2.7rem;position:relative;flex:1;}
[data-testid="stSidebarHeader"]::after{content:"";position:absolute;left:1.3rem;top:1.35rem;width:2rem;height:2rem;border-radius:11px;
background:conic-gradient(from 200deg,#dfee74,#8fd0b0,#c9a8ff,#dfee74);box-shadow:0 4px 14px rgba(223,238,116,.35);}
[data-testid="stSidebarCollapseButton"] button{border-radius:12px;background:rgba(255,255,255,.12)!important;transition:background .2s;}
[data-testid="stSidebarCollapseButton"] button:hover{background:rgba(255,255,255,.26)!important;}
[data-testid="stSidebarNav"]{padding:.4rem .7rem;}
[data-testid="stNavSectionHeader"]{padding:1rem .8rem .3rem;}
[data-testid="stNavSectionHeader"] *{font-size:.72rem!important;letter-spacing:.1em;text-transform:uppercase;color:rgba(247,241,230,.55)!important;font-weight:600;}
[data-testid="stSidebarNavLink"]{border-radius:14px;padding:.55rem .8rem;margin:2px 0;border:1px solid transparent;transition:background .2s,transform .2s,border-color .2s;}
[data-testid="stSidebarNavLink"]:hover{background:rgba(255,255,255,.14);transform:translateX(4px);}
[data-testid="stSidebarNavLink"] [data-testid="stIconMaterial"]{opacity:.85;transition:transform .2s;}
[data-testid="stSidebarNavLink"]:hover [data-testid="stIconMaterial"]{transform:scale(1.15);}
[data-testid="stSidebarNavLink"][aria-current="page"]{background:rgba(255,255,255,.26);border-color:rgba(255,255,255,.34);box-shadow:0 8px 20px rgba(0,0,0,.18),inset 0 1px 0 rgba(255,255,255,.4);}
[data-testid="stSidebarNavLink"][aria-current="page"] *{color:#fff!important;font-weight:600;}
[data-testid="stSidebarUserContent"]{margin-top:auto;padding:.6rem .9rem 1rem;}
.st-key-sb_profile{background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.22);border-radius:20px;padding:.7rem .8rem;transition:background .2s,transform .2s;}
.st-key-sb_profile:hover{background:rgba(255,255,255,.2);transform:translateY(-2px);}
.sb-me{display:flex;gap:.7rem;align-items:center;}
.sb-av{width:2.4rem;height:2.4rem;border-radius:50%;display:grid;place-items:center;font-weight:700;color:#1d2306!important;background:linear-gradient(135deg,#dfee74,#8fd0b0);flex:none;}
.sb-me b{display:block;font-size:.95rem;color:#fff!important;}.sb-me span{font-size:.75rem;color:rgba(247,241,230,.65)!important;}
.st-key-sb_profile [data-testid="stCaptionContainer"]{margin-top:.4rem;}.st-key-sb_profile [data-testid="stCaptionContainer"] *{font-size:.72rem;color:rgba(247,241,230,.6)!important;}
@media (max-width:768px){[data-testid="stSidebarContent"]{background:color-mix(in srgb,var(--sky-top) 92%,#000);}}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important;}}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def sidebar_brand(info: str = "") -> None:
    if LOGO.exists():
        st.logo(str(LOGO))
    if info:
        st.sidebar.caption(info)


def inject_mood(mood=None) -> None:
    """Colour the page background and sidebar with the mood chosen on the home page."""
    from ui import hero as H

    st.markdown(f"<style>:root{{{H.mood_vars_css(mood)}}}</style>", unsafe_allow_html=True)


def sidebar_profile(name: str, role: str, detail: str) -> None:
    """The card at the bottom of the sidebar: who is signed in, and a small status line."""
    from html import escape

    initial = (name.strip()[:1] or "?").upper()
    with st.sidebar.container(key="sb_profile"):
        st.markdown(f'<div class="sb-me"><div class="sb-av">{escape(initial)}</div>'
                    f'<div><b>{escape(name)}</b><span>{escape(role)}</span></div></div>', unsafe_allow_html=True)
        st.caption(detail)
