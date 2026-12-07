"""Streamlit arayüzü (sunum katmanı).

Çalıştır:  streamlit run app/main.py
Arayüz modelleri doğrudan çağırmaz; core.loader ve core.registry üzerinden gider.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st  # noqa: E402

from core.loader import SUPPORTED, ImageLoadError, load_image  # noqa: E402
from core.registry import ANALYSES, run  # noqa: E402

st.set_page_config(page_title="Görüntü Doğrulama", layout="wide")
st.title("Görüntü doğrulama ve yaş tahmini")

uploaded = st.file_uploader(
    "Görüntü yükleyin", type=[f.lower() for f in SUPPORTED] + ["jpg", "jpeg", "tif"]
)
if uploaded is None:
    st.info("Desteklenen formatlar: " + ", ".join(sorted(SUPPORTED)))
    st.stop()

try:
    image = load_image(uploaded.getvalue(), uploaded.name)
except ImageLoadError as e:
    st.error(str(e))
    st.stop()

left, right = st.columns([1, 2])
with left:
    st.image(image.pil, caption=f"{image.name} · {image.format} · {image.pil.width}×{image.pil.height}")

with right:
    for module_name, title in ANALYSES:
        with st.expander(title, expanded=True):
            with st.spinner("Analiz ediliyor..."):
                result = run(module_name, title, image)
            st.subheader(result.verdict)
            if result.score is not None:
                st.progress(min(max(result.score, 0.0), 1.0), text=f"Güven: {result.score:.0%}")
            if result.overlay is not None:
                st.image(result.overlay, channels="BGR")
            if result.details:
                st.json(result.details)
