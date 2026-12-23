from pathlib import Path

import streamlit as st


def header():
    st.html("<style>" + (Path(__file__).parent.parent / "styles" / "theme.css").read_text(encoding="utf8") + "</style>")
    brand, actions = st.columns([4, 1])
    brand.html("""<div class="brand"><svg viewBox="0 0 36 36" fill="none" stroke="currentColor"
    stroke-width="2.5"><path d="M3 12V4h8m14 0h8v8m0 12v8h-8m-14 0H3v-8"/>
    <circle cx="18" cy="18" r="9"/><path d="M1 18h34"/></svg>VeriLens
    <small>GÖRÜNTÜ ANALİZİ</small></div>""")
    return actions
