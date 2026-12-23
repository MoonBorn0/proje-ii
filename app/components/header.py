from base64 import b64encode
from pathlib import Path

import streamlit as st


STYLES = Path(__file__).parent.parent / "styles"


def header():
    st.html("<style>" + (STYLES / "theme.css").read_text(encoding="utf8") + "</style>")
    # st.html satır içi SVG'yi siler; logo bu yüzden img olarak gömülür.
    logo = b64encode((STYLES / "logo.svg").read_bytes()).decode()
    brand, actions = st.columns([4, 1])
    brand.html(f"""<div class="brand"><img src="data:image/svg+xml;base64,{logo}" alt="">VeriLens
    <small>GÖRÜNTÜ ANALİZİ</small></div>""")
    return actions
