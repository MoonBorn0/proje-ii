import streamlit as st

from core.loader import SUPPORTED


def uploader():
    key = f"upload_{st.session_state.upload_id}"
    uploaded = st.file_uploader(
        "Görüntü yükle", type=sorted({f.lower() for f in SUPPORTED} | {"jpg", "jpeg", "tif"}),
        key=key, label_visibility="collapsed")
    st.caption("JPEG, PNG, GIF, BMP, TIFF, WebP  ·  En fazla 50 MB")
    if uploaded is not None:
        st.session_state.active_file = uploaded
        st.rerun()
