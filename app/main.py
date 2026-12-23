"""Streamlit giriş noktası. Proje kökünde streamlit run app/main.py ile başlatın."""
import sys
from pathlib import Path

import streamlit as st

root = str(Path(__file__).resolve().parents[1])
if root not in sys.path:
    sys.path.insert(0, root)

from app.components.details import md
from app.components.header import header
from app.services.analysis_service import analyze
from app.views.home import home, reset
from app.views.results import dashboard
from core.loader import ImageLoadError

SHORT = {
    "core.forgery_classic": "Klasik sahtecilik",
    "core.forgery_ai": "Yapay zekâ ile sahtecilik",
    "core.ai_origin": "AI üretimi (ViT)",
    "core.metadata": "AI etiketi",
    "core.people": "Kişi sayısı",
    "core.age": "Yaş",
}

def main():
    st.set_page_config(page_title="VeriLens · Görüntü Doğrulama", page_icon=":material/image_search:", layout="wide")
    actions = header()
    raw, name = home()
    actions.button("Yeni analiz", icon=":material/add:", on_click=reset, width="stretch")
    progress = st.progress(0.0, text="Analizler başlıyor…")

    def update(index, total, module):
        label = SHORT.get(module, module)
        progress.progress(index / total, text=f"{index+1}/{total} · {label} inceleniyor…")

    try:
        image, results = analyze(raw, name, update)
    except ImageLoadError as exc:
        st.error(md(str(exc)))
        st.stop()
    finally:
        progress.empty()
    dashboard(image, results)


main()
