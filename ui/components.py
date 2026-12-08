"""HTML snippets for pantun cards, SHAP bars and chips. All user/corpus text is escaped."""
from html import escape

from .hero import last_word_span


def chips(items, alt=False) -> str:
    cls = "chip alt" if alt else "chip"
    return "".join(f'<span class="{cls}">{escape(str(i))}</span>' for i in items)


def verse_block(lines, rhyme_label: str = "") -> str:
    """A verse with the pembayang dimmed and the maksud bright. Rhyming end words are picked out for four-line verses."""
    lines = [str(l).strip() for l in lines if l and str(l).strip()]
    half = len(lines) // 2
    rhymes = len(lines) == 4 and bool(rhyme_label) and rhyme_label != "Tiada rima"
    kinds = ["ra", "rb", "ra", "rb"]

    def fmt(i: int) -> str:
        return last_word_span(lines[i], kinds[i]) if rhymes else escape(lines[i])

    pb = "<br>".join(fmt(i) for i in range(half))
    mk = "<br>".join(fmt(i) for i in range(half, len(lines)))
    return f'<div class="pbody"><span class="pb">{pb}</span><span class="mk">{mk}</span></div>'


def pantun_body(rec: dict) -> str:
    return verse_block(rec["lines"], rec.get("rhyme_label", ""))


def ring_html(pct: float) -> str:
    """A circular match score that fills up when the page loads."""
    try:
        value = float(pct)
    except (TypeError, ValueError):
        value = 0.0
    value = 0.0 if value != value else max(0.0, min(100.0, value))  # a missing or NaN score shows as 0
    return (f'<div class="ringwrap"><div class="ring" style="--v:{value:.0f}"><span>{value:.0f}<small>%</small></span></div>'
            '<small class="lbl">Padanan</small></div>')


def card_html(rec: dict) -> str:
    meta = chips(rec["tema"]) + chips([rec["era"], rec["rhyme_label"]], alt=True)
    return (f'<div><span class="rank">#{rec["rank"]}</span><span class="ptitle">{escape(rec["tajuk"])}</span></div>'
            f'{meta}{pantun_body(rec)}')


def pct_html(pct: int) -> str:
    return f'<div class="pct">{pct}%<small>Padanan</small></div>'


def collection_card_html(rec: dict) -> str:
    return (f'<div class="ptitle">{escape(rec["tajuk"])}</div>{chips(rec["tema"])}{chips([rec["era"]], alt=True)}'
            f'{pantun_body(rec)}')


def makna_html(text: str) -> str:
    return f'<div class="makna"><b>Maksud</b><br>{escape(text)}</div>' if text else ""


def shap_html(expl: dict, match_pct: int) -> str:
    feats = [f for f in expl["features"] if abs(f["shap_pct"]) >= 0.05]
    top = max([abs(f["shap_pct"]) for f in feats] + [5.0])
    rows = []
    for f in feats:
        w = min(50.0, abs(f["shap_pct"]) / top * 50)
        left, cls = (50, "pos") if f["shap_pct"] >= 0 else (50 - w, "neg")
        rows.append(
            f'<div class="shap-row"><span class="shap-label">{escape(f["label"])}</span>'
            f'<div class="shap-track"><div class="shap-fill {cls}" style="left:{left:.1f}%;width:{w:.1f}%"></div></div>'
            f'<span class="shap-val">{f["shap_pct"]:+.1f}</span></div>'
        )
    head = (f'<p class="note">Purata pantun dalam koleksi: {expl["base_pct"]:.0f}%. '
            f'Faktor di bawah menambah atau mengurangkan padanan pantun ini kepada {match_pct}% '
            f'(mata peratusan, nilai SHAP).</p>')
    return head + "".join(rows)


def keywords_html(expl: dict) -> str:
    kws = expl.get("keywords") or []
    if not kws:
        return '<p class="note">Tiada perkataan dalam carian yang sepadan secara langsung dengan pantun ini.</p>'
    rows = "".join(
        f'<div class="kw-row"><span class="shap-label">{escape(k["word"])}</span>'
        f'<div class="kw-track"><div class="kw-fill" style="width:{k["share"] * 100:.0f}%"></div></div>'
        f'<span class="shap-val">{k["share"] * 100:.0f}%</span></div>' for k in kws
    )
    return rows


def empty_state(title: str, text: str) -> str:
    return f'<div class="empty"><span class="serif">{escape(title)}</span>{escape(text)}</div>'


def share_text(rec: dict) -> str:
    return "\n".join(rec["lines"]) + "\n\n(PIRS, Khazanah Pantun Melayu)"
