from pathlib import Path

import streamlit as st

from app.components.uploader import uploader

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
SAMPLE_NAMES = {
    "sokak.jpg": "Sokak (4 kişi)",
    "iki_kisi.jpg": "İki kişi (yaş tahmini)",
    "kopyala_tasi.png": "Kopyala-taşı sahteciliği",
    "ai_uretimi.png": "Yapay zekâ üretimi (etiketli)",
    "temiz_foto.jpg": "Temiz fotoğraf",
}

def choose(filename):
    st.session_state.sample = filename


def reset():
    st.session_state.pop("sample", None)
    st.session_state.pop("active_file", None)
    st.session_state.upload_id += 1


def home():
    st.session_state.setdefault("upload_id", 0)
    sample = st.session_state.get("sample")
    if sample:
        return (SAMPLES / sample).read_bytes(), sample
    current = st.session_state.get("active_file")
    if current is not None:
        return current.getvalue(), current.name
    left, right = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with left:
        st.image(str(SAMPLES / "iki_kisi.jpg"), width="stretch")
        st.caption("Örnek fotoğraf   /   İki kişi")
    with right:
        st.title("Görüntü inceleme")
        st.write("Bir fotoğraf yükleyin veya aşağıdaki örneklerden birini seçin.")
        uploader()
    st.divider()
    st.subheader("Örnek arşivi")
    with st.container(key="samples"):
        for col, (file, label) in zip(st.columns(5), SAMPLE_NAMES.items()):
            col.image(str(SAMPLES / file), width="stretch")
            col.button(label.split(" (")[0], on_click=choose, args=(file,), width="stretch")
    st.caption("İlk analizde modellerin yüklenmesi biraz zaman alabilir.")
    st.stop()
