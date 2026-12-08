from html import escape

import streamlit as st

from ui import shell
from ui.state import get_engine

shell.page("Tentang PIRS", "Pantun Information Retrieval System: cari pantun Melayu mengikut perasaan, bukan hanya perkataan.", "Tentang")

st.markdown(
    '<div class="panel"><p>PIRS (Pantun Information Retrieval System) membantu pelajar, pensyarah dan penyelidik menemui pantun Melayu '
    "berdasarkan ayat yang menerangkan perasaan, pengalaman atau maksud mereka, dan menerangkan kenapa setiap pantun dipilih.</p></div>",
    unsafe_allow_html=True,
)

STEPS = [
    ("Bersihkan ayat", "Ayat anda dibersihkan, dinormalkan dan dipecahkan kepada akar perkataan."),
    ("Banding makna", "Setiap pantun dibandingkan dari segi makna (maksud pantun diberi berat lebih), ejaan, tema dan liputan kata kunci."),
    ("Semak rima", "Kualiti rima (a-b-a-b) dan struktur suku kata turut dikira."),
    ("Susun dan beri peratus", "Model penyusun (LightGBM apabila data latihan mencukupi, jika tidak model linear) menyusun pantun dan memberi peratusan padanan."),
    ("Terangkan", "SHAP menunjukkan faktor yang menambah atau mengurangkan padanan setiap pantun."),
]
st.markdown('<div class="sect">Cara ia berfungsi</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="steps">' + "".join(
        f'<div class="step"><b class="n">{i}</b><h4>{escape(title)}</h4><p>{escape(text)}</p></div>'
        for i, (title, text) in enumerate(STEPS, 1)) + "</div>",
    unsafe_allow_html=True,
)

m = get_engine().mode()
st.markdown('<div class="sect">Status sistem</div>', unsafe_allow_html=True)
tiles = [("Padanan makna", m["semantic"]), ("Penyusun dan penjelasan", m["ranker"]), ("Bilangan pantun", f'{m["corpus"]:,}')]
st.markdown(
    '<div class="tiles">' + "".join(f'<div class="tile"><small>{escape(k)}</small><strong>{escape(str(v))}</strong></div>' for k, v in tiles) + "</div>",
    unsafe_allow_html=True,
)

LIMITS = [
    "Peratusan padanan ialah anggaran model, bukan ketepatan atau penilaian sastera.",
    "Penjelasan SHAP menerangkan tingkah laku model, bukan makna budaya pantun.",
    "Koleksi dan label relevansi dalam prototaip ini ialah data contoh. Gantikan dengan koleksi berlesen yang disahkan pakar bahasa.",
    "Carian tidak memerlukan akaun. Hanya ayat carian, masa dan skor padanan dicatat untuk mengukur prestasi sistem, tanpa nama pengguna.",
    "Jika anda mendaftar akaun untuk menyimpan pantun, kami menyimpan nama pengguna, kata laluan dalam bentuk cincangan (bukan teks asal) dan senarai pantun yang anda simpan. "
    "Tiada e-mel atau nama sebenar diminta. Anda boleh memadam akaun dan semua simpanan anda pada bila-bila masa di halaman Akaun.",
]
st.markdown('<div class="sect">Had yang perlu diketahui</div>', unsafe_allow_html=True)
st.markdown('<div class="limits">' + "".join(f'<div class="limit"><span>{escape(t)}</span></div>' for t in LIMITS) + "</div>", unsafe_allow_html=True)
